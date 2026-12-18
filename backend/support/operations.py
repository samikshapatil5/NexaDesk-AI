"""Non-AI service desk operations. All endpoints require authentication."""
from datetime import timedelta
from django.contrib.auth.models import User
from django.db import transaction, IntegrityError
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .models import (
    CustomerAsset, SupportAppointment, StaffTask,
    ReplyTemplate, Ticket
)
from .services import audit, route
from .access import visible_tickets

def staff(request):
    if not request.user.is_staff:
        raise PermissionDenied('Staff access required.')

def admin(request):
    if not request.user.is_superuser:
        raise PermissionDenied('Administrator access required.')


class AssetSerializer(serializers.ModelSerializer):
    notes = serializers.CharField(max_length=2000, allow_blank=True, required=False)
    class Meta:
        model = CustomerAsset
        fields = ['id','product','reference','purchased_on','notes','created']
        read_only_fields = ['id','created']
    def validate_purchased_on(self,value):
        if value and value > timezone.localdate():
            raise ValidationError('Purchase date cannot be in the future.')
        return value
    def validate_reference(self,value):
        q = CustomerAsset.objects.filter(customer=self.context['request'].user,reference=value)
        if self.instance:
            q=q.exclude(pk=self.instance.pk)
        if q.exists():
            raise ValidationError('You have already registered this reference.')
        return value

class Assets(viewsets.ModelViewSet):
    def initial(self,request,*args,**kwargs):
        super().initial(request,*args,**kwargs)
        if request.user.is_staff:
            raise PermissionDenied('Customer account required.')
    serializer_class = AssetSerializer
    http_method_names = ['get','post','patch','delete','head','options']
    def get_queryset(self):
        if self.request.user.is_staff:
            return CustomerAsset.objects.none()
        return CustomerAsset.objects.filter(customer=self.request.user).order_by('-created')
    def perform_create(self,serializer):
        if self.request.user.is_staff:raise PermissionDenied('Customer account required.')
        try:
            with transaction.atomic():
                serializer.save(customer=self.request.user)
        except IntegrityError:
            raise ValidationError('This reference is already registered.')

class AppointmentSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)
    agent_name = serializers.CharField(source='agent.username', read_only=True, default='Unassigned')
    class Meta:
        model=SupportAppointment
        fields=['id','customer_name','agent_name','agent','ticket','topic','starts_at','status','meeting_details','created']
        read_only_fields=['agent','status','meeting_details','created']
    def to_representation(self,instance):
        data=super().to_representation(instance)
        u=self.context['request'].user
        if u.is_staff and not u.is_superuser and instance.ticket_id and instance.ticket.agent_id!=u.id:
            data['ticket']=None
        return data
    def validate_starts_at(self,value):
        if value <= timezone.now():
            raise ValidationError('Choose a future date and time.')
        if value > timezone.now()+timedelta(days=90):
            raise ValidationError('Appointments can be requested up to 90 days ahead.')
        return value
    def validate_ticket(self,ticket):
        if ticket and ticket.customer_id!=self.context['request'].user.id:
            raise ValidationError('Select one of your own tickets.')
        return ticket

class Appointments(viewsets.ReadOnlyModelViewSet):
    serializer_class=AppointmentSerializer
    def get_queryset(self):
        q=SupportAppointment.objects.select_related('customer','agent','ticket').order_by('starts_at')
        u=self.request.user
        return q if u.is_superuser else q.filter(agent=u) if u.is_staff else q.filter(customer=u)
    def create(self,request):
        if request.user.is_staff:raise PermissionDenied('Customer account required.')
        s=self.get_serializer(data=request.data);s.is_valid(raise_exception=True)
        ticket=s.validated_data.get('ticket')
        assigned=ticket.agent if ticket and ticket.agent_id and ticket.agent.is_active else route(ticket.category if ticket else 'general')
        obj=s.save(customer=request.user,agent=assigned)
        if obj.ticket_id:audit(obj.ticket,request.user,'Appointment requested',obj.topic)
        return Response(self.get_serializer(obj).data,status=201)
    @action(detail=True,methods=['post'])
    def update_status(self,request,pk=None):
        own=self.get_object()
        status=request.data.get('status')
        with transaction.atomic():
            obj=SupportAppointment.objects.select_for_update().get(pk=own.pk)
            if request.user.is_staff and not request.user.is_superuser and obj.agent_id!=request.user.id:
                raise PermissionDenied('Only the assigned agent can manage this appointment.')
            if not request.user.is_staff:
                if status!='cancelled' or obj.customer_id!=request.user.id:
                    raise PermissionDenied('Customers can only cancel their own appointments.')
            if obj.status in ('completed','cancelled'):
                raise ValidationError('This appointment is already closed.')
            if status=='confirmed':
                staff(request)
                if obj.status!='requested' or obj.starts_at<=timezone.now():
                    raise ValidationError('Only upcoming requested appointments can be confirmed.')
                # Lock the assigned staff record before checking overlapping 30-minute reservations.
                agent=User.objects.select_for_update().get(pk=obj.agent_id or request.user.pk)
                if not agent.is_active or not agent.is_staff:raise ValidationError('Assigned staff account is unavailable.')
                overlap=SupportAppointment.objects.filter(agent=agent,status='confirmed',
                    starts_at__gt=obj.starts_at-timedelta(minutes=30),
                    starts_at__lt=obj.starts_at+timedelta(minutes=30)).exclude(pk=obj.pk)
                if overlap.exists():raise ValidationError('Another confirmed appointment overlaps this slot.')
                details=serializers.CharField(max_length=500,allow_blank=False).run_validation(request.data.get('meeting_details',''))
                obj.agent=agent;obj.meeting_details=details
            elif status=='completed':
                staff(request)
                if obj.status!='confirmed' or obj.starts_at>timezone.now():
                    raise ValidationError('Complete a confirmed appointment after its start.')
                if obj.agent_id!=request.user.id and not request.user.is_superuser:
                    raise PermissionDenied('Only the assigned agent or administrator can complete it.')
            elif status!='cancelled':
                raise ValidationError('Invalid appointment status.')
            obj.status=status;obj.save()
            if obj.ticket_id:audit(obj.ticket,request.user,'Appointment '+status,obj.topic)

        return Response(self.get_serializer(obj).data)

class TaskSerializer(serializers.ModelSerializer):
    assignee_name = serializers.CharField(source='assignee.username',read_only=True,default='Former agent')
    description = serializers.CharField(max_length=3000,allow_blank=True,required=False)
    class Meta:
        model=StaffTask
        fields=['id','title','description','ticket','assignee','assignee_name','due','status','created']
        read_only_fields=['created']
    def to_representation(self,instance):
        data=super().to_representation(instance)
        u=self.context['request'].user
        if not u.is_superuser and instance.ticket_id and instance.ticket.agent_id!=u.id:data['ticket']=None
        return data
    def validate_ticket(self,ticket):
        if ticket and not visible_tickets(self.context['request'].user).filter(pk=ticket.pk).exists():
            raise ValidationError('Select a ticket accessible to your role.')
        return ticket
    def validate_assignee(self,user):
        if not user or not user.is_staff or not user.is_active:
            raise ValidationError('Select an active staff member.')
        if not self.context['request'].user.is_superuser and user.pk!=self.context['request'].user.pk:
            raise ValidationError('Agents can assign tasks only to themselves.')
        return user

class Tasks(viewsets.ModelViewSet):
    def initial(self,request,*args,**kwargs):
        super().initial(request,*args,**kwargs);staff(request)
    serializer_class=TaskSerializer
    http_method_names=['get','post','patch','head','options']
    def get_queryset(self):
        staff(self.request)
        q=StaffTask.objects.select_related('assignee','ticket').order_by('due','-created')
        return q if self.request.user.is_superuser else q.filter(assignee=self.request.user)

    def perform_create(self,serializer):
        staff(self.request)
        assignee=serializer.validated_data.get('assignee')
        if not self.request.user.is_superuser:assignee=self.request.user
        if not assignee:raise ValidationError('Assign this task to a staff member.')
        task=serializer.save(created_by=self.request.user,assignee=assignee)

        if task.ticket_id:audit(task.ticket,self.request.user,'Task created',task.title)

    def perform_update(self, serializer):
        t = serializer.save()

        if t.ticket_id:
            audit(
                t.ticket,
                self.request.user,
                'Task updated',
                f'{t.title}: {t.status}'
            )


class TemplateSerializer(serializers.ModelSerializer):
    body=serializers.CharField(max_length=3000)
    class Meta:
        model=ReplyTemplate
        fields='__all__'
        read_only_fields=['updated']

class AdminManaged(viewsets.ModelViewSet):
    def initial(self,request,*args,**kwargs):
        super().initial(request,*args,**kwargs)
        if request.method not in ('GET','HEAD','OPTIONS'):admin(request)
    http_method_names=['get','post','patch','delete','head','options']
    def perform_create(self,serializer):
        admin(self.request);serializer.save()
    def perform_update(self,serializer):
        admin(self.request);serializer.save()
    def perform_destroy(self,instance):
        admin(self.request);instance.delete()


class Templates(AdminManaged):
    serializer_class=TemplateSerializer
    def get_queryset(self):
        staff(self.request)
        return ReplyTemplate.objects.order_by('category','title')