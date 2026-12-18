import csv
from datetime import timedelta
from pathlib import Path
import requests
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework import viewsets, serializers
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from .models import Ticket, Message, Attachment, STATUSES, CATEGORIES, PRIORITIES, DEPARTMENTS
from .serializers import TicketSerializer, DetailSerializer
from .services import ai, audit, notify, deadline, route, profile_for, role_of
from .access import visible_tickets

def create_user(data, staff=False):
    username = serializers.CharField(max_length=150).run_validation(data.get('username',''))
    password = serializers.CharField(min_length=8,max_length=128,trim_whitespace=False).run_validation(data.get('password',''))
    if not all(c.isalnum() or c in '@.+-_' for c in username):
        raise serializers.ValidationError('Invalid username')
    if User.objects.filter(username=username).exists(): raise serializers.ValidationError('Username already exists')
    email = serializers.EmailField(required=False,allow_blank=True).run_validation(data.get('email',''))
    u = User(username=username,email=email,is_staff=staff)
    try: validate_password(password,u)
    except ValidationError as e: raise serializers.ValidationError(e.messages)
    u.set_password(password);u.save()
    return u

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    create_user(request.data)
    return Response({'ok':True},status=201)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    u=authenticate(username=request.data.get('username'),password=request.data.get('password'))
    if not u:return Response({'error':'Invalid credentials'},status=401)
    return Response({'token':Token.objects.get_or_create(user=u)[0].key,'role':role_of(u),'username':u.username,'id':u.id})

@api_view(['POST'])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response({'ok':True})

@api_view(['GET','POST'])
def me(request):
    u=request.user;p=profile_for(u)
    if request.method=='POST':
        u.first_name=serializers.CharField(max_length=150,allow_blank=True).run_validation(request.data.get('first_name',u.first_name))
        u.last_name=serializers.CharField(max_length=150,allow_blank=True).run_validation(request.data.get('last_name',u.last_name))
        u.email=serializers.EmailField(allow_blank=True).run_validation(request.data.get('email',u.email))
        u.save()
        if u.is_staff and 'available' in request.data:
            p.available=serializers.BooleanField().run_validation(request.data['available']);p.save()
    return Response({'id':u.id,'username':u.username,'first_name':u.first_name,'last_name':u.last_name,'email':u.email,'role':role_of(u),'department':p.department,'available':p.available})

class Tickets(viewsets.ModelViewSet):
    serializer_class=TicketSerializer
    http_method_names=['get','post','head','options']
    def get_queryset(self):
        q=Ticket.objects.select_related('agent','customer').order_by('-updated')
        return visible_tickets(self.request.user,q)
    def get_serializer_class(self):
        return DetailSerializer if self.action=='retrieve' else TicketSerializer
    def perform_create(self,serializer):
        if self.request.user.is_staff: raise serializers.ValidationError('Use a customer account to open a customer ticket.')
        t=serializer.save(customer=self.request.user)
        try:
            p=ai('/predict',json={'text':t.subject+' '+t.description})
            for k in ('category','priority','sentiment'):setattr(t,k,p.get(k,'unknown'))
            t.ai_details=p.get('details',{})
        except (requests.RequestException,ValueError): pass
        t.due=deadline(t.priority)
        t.agent=route(t.category)
        t.save()
        audit(t,self.request.user,'Ticket created')
        if t.agent:
            audit(t,None,'Auto-routed',t.agent.username)
            notify(t.agent,t,f'New ticket #{t.id}: {t.subject}')
    @action(detail=True,methods=['post'])
    def manage(self,request,pk=None):
        if not request.user.is_staff:return Response(status=403)
        t=self.get_object()
        s=request.data.get('status',t.status)
        if s not in STATUSES:return Response({'error':'Invalid status'},status=400)
        old={k:getattr(t,k) for k in ('category','priority','sentiment','status')}
        old_agent=t.agent_id
        if 'agent' in request.data:
            if not request.user.is_superuser:
                return Response({'error':'Only administrators can change ticket assignment.'},status=403)
            agent=request.data['agent']
            if agent in (None,''): t.agent=None
            else:
                try:t.agent=User.objects.get(pk=agent,is_staff=True,is_active=True)
                except (User.DoesNotExist,ValueError,TypeError):return Response({'error':'Invalid agent'},status=400)
        for k,valid in [('category',CATEGORIES),('priority',PRIORITIES),('sentiment',('positive','neutral','negative'))]:
            if k in request.data:
                value=request.data[k]
                if value not in valid and value!=getattr(t,k):return Response({'error':f'Invalid {k}'},status=400)
                setattr(t,k,value)
        if old['priority']!=t.priority:t.due=deadline(t.priority)
        t.status=s
        if s=='resolved' and not t.resolved_at:t.resolved_at=timezone.now()
        elif s!='resolved':t.resolved_at=None
        with transaction.atomic():
            t.save()
            changes=[f'{k}: {v} → {getattr(t,k)}' for k,v in old.items() if v!=getattr(t,k)]
            if old_agent!=t.agent_id:changes.append(f"Assignment: {old_agent or 'unassigned'} → {t.agent_id or 'unassigned'}")
            audit(t,request.user,'Ticket updated','; '.join(changes) or 'Details saved')
            if old['status']!=s:notify(t.customer,t,f'Ticket #{t.id} is now {s.replace("_"," ")}')
            if t.agent_id and t.agent_id!=request.user.id:notify(t.agent,t,f'Ticket #{t.id} assigned or updated')
        return Response(DetailSerializer(t,context=self.get_serializer_context()).data)
    @action(detail=True,methods=['post'])
    def suggest(self,request,pk=None):
        if not request.user.is_staff:return Response(status=403)
        t=self.get_object()
        try:
            recent=list(t.messages.filter(internal=False).order_by('-created').values_list('body',flat=True)[:5])
            result=ai('/answer',json={'text':(t.subject+'\n'+t.description+'\n'+'\n'.join(reversed(recent)))[:20000]})
            t.suggestion=result['answer'];t.evidence=result.get('evidence',[]);t.generation_mode=result.get('mode','unknown');t.save()
            audit(t,request.user,'AI draft generated',t.generation_mode)
        except (requests.RequestException,ValueError,KeyError):return Response({'error':'AI service unavailable. You can still write a manual reply.'},status=503)
        return Response(DetailSerializer(t,context=self.get_serializer_context()).data)
    @action(detail=True,methods=['post'],url_path='reply')
    def reply(self,request,pk=None):
        t=self.get_object()
        body=serializers.CharField(max_length=10000).run_validation(request.data.get('body',''))
        internal=serializers.BooleanField().run_validation(request.data.get('internal',False))
        if internal and not request.user.is_staff:return Response(status=403)
        with transaction.atomic():
            Message.objects.create(ticket=t,author=request.user,body=body,internal=internal)
            if not internal:
                if request.user.is_staff:
                    t.response=body
                    notify(t.customer,t,f'New reply on ticket #{t.id}')
                else:
                    if t.status in ('resolved','waiting_customer'):
                        t.status='open';t.resolved_at=None;t.rating=None;t.feedback='';t.due=deadline(t.priority)
                    notify(t.agent,t,f'Customer replied on ticket #{t.id}')
            t.save()
            audit(t,request.user,'Internal note' if internal else 'Reply published')
        return Response(DetailSerializer(t,context=self.get_serializer_context()).data)
    @action(detail=True,methods=['post'])
    def feedback(self,request,pk=None):
        t=self.get_object()
        if request.user.id!=t.customer_id or t.status!='resolved':return Response({'error':'Only the customer can rate a resolved ticket'},status=403)
        t.rating=serializers.IntegerField(min_value=1,max_value=5).run_validation(request.data.get('rating'))
        t.feedback=serializers.CharField(max_length=1000,allow_blank=True).run_validation(request.data.get('feedback',''))
        t.save();audit(t,request.user,'Feedback submitted')
        return Response(DetailSerializer(t,context=self.get_serializer_context()).data)
    @action(detail=True,methods=['post'])
    def attach(self,request,pk=None):
        t=self.get_object();f=request.FILES.get('file')
        if not f or f.size>5*1024*1024 or Path(f.name).suffix.lower() not in ('.png','.jpg','.jpeg','.pdf','.txt','.log'):
            return Response({'error':'Use PNG, JPG, PDF, TXT or LOG up to 5 MB'},status=400)
        Attachment.objects.create(ticket=t,uploader=request.user,file=f,name=f.name,size=f.size)
        audit(t,request.user,'Attachment added',f.name);t.save()
        notify(t.customer if request.user.is_staff else t.agent,t,f'Attachment added to ticket #{t.id}')
        return Response(DetailSerializer(t,context=self.get_serializer_context()).data,status=201)
    @action(detail=True,methods=['get'],url_path=r'files/(?P<attachment_id>[0-9]+)')
    def download(self,request,pk=None,attachment_id=None):
        t=self.get_object()
        try:a=t.attachments.get(pk=attachment_id)
        except Attachment.DoesNotExist:return Response(status=404)
        try:return FileResponse(a.file.open('rb'),as_attachment=True,filename=a.name,content_type='application/octet-stream')
        except FileNotFoundError:return Response(status=404)
    @action(detail=True,methods=['get'])
    def similar(self,request,pk=None):
        if not request.user.is_staff:return Response(status=403)
        t=self.get_object()
        candidates=list(self.get_queryset().exclude(pk=t.pk).values('id','subject','description')[:100])
        try:return Response(ai('/similar',json={'text':t.subject+' '+t.description,'candidates':candidates}))
        except requests.RequestException:return Response({'error':'Similarity service unavailable'},status=503)

@api_view(['GET','POST'])
def agents(request):
    if not request.user.is_superuser:return Response(status=403)
    if request.method=='POST':
        department=request.data.get('department','general')
        if department not in DEPARTMENTS:return Response({'error':'Invalid department'},status=400)
        with transaction.atomic():
            u=create_user(request.data,staff=True);p=profile_for(u);p.department=department;p.save()
    q=User.objects.filter(is_staff=True).annotate(active_tickets=Count('assigned',filter=~Q(assigned__status='resolved')))
    return Response([{'id':u.id,'username':u.username,'email':u.email,'role':role_of(u),'department':profile_for(u).department,'available':profile_for(u).available,'active_tickets':u.active_tickets} for u in q])

@api_view(['POST'])
def update_agent(request,pk):
    if not request.user.is_superuser:return Response(status=403)
    try:u=User.objects.get(pk=pk,is_staff=True,is_superuser=False)
    except User.DoesNotExist:return Response(status=404)
    p=profile_for(u);d=request.data.get('department',p.department)
    if d not in DEPARTMENTS:return Response({'error':'Invalid department'},status=400)
    p.department=d;p.available=serializers.BooleanField().run_validation(request.data.get('available',p.available));p.save()
    return Response({'ok':True})

@api_view(['GET'])
def customers(request):
    if not request.user.is_superuser:return Response(status=403)
    return Response(list(User.objects.filter(is_staff=False).annotate(ticket_count=Count('tickets')).values('id','username','email','date_joined','ticket_count')))


@api_view(['GET'])
def analytics(request):
    if not request.user.is_staff:return Response(status=403)
    q=visible_tickets(request.user);now=timezone.now()
    durations=[(t.resolved_at-t.created).total_seconds()/3600 for t in q.filter(resolved_at__isnull=False)]
    ratings=list(q.filter(rating__isnull=False).values_list('rating',flat=True))
    groups={k:list(q.values(k).annotate(count=Count('id'))) for k in ('status','category','priority','sentiment')}
    today=timezone.localdate()
    groups.update({'total':q.count(),'overdue':q.filter(due__lt=now).exclude(status='resolved').count(),'resolution_hours':round(sum(durations)/len(durations),1) if durations else None,'csat':round(sum(ratings)/len(ratings),1) if ratings else None,'rated':len(ratings),'trend':[{'date':str(today-timedelta(days=i)),'created':q.filter(created__date=today-timedelta(days=i)).count(),'resolved':q.filter(resolved_at__date=today-timedelta(days=i)).count()} for i in range(13,-1,-1)]})
    groups['scope']='company' if request.user.is_superuser else 'personal'
    if request.user.is_superuser:
        roster=User.objects.filter(is_staff=True,is_superuser=False,is_active=True)
        groups.update({
            'customer_count':User.objects.filter(is_staff=False,is_active=True).count(),
            'agent_count':roster.count(),
            'available_agents':roster.filter(profile__available=True).count(),
            'unassigned':q.filter(agent__isnull=True).exclude(status='resolved').count(),
            'agent_workload':[{'id':a.id,'username':a.username,'department':profile_for(a).department,
                'assigned':a.assigned.count(),'active':a.assigned.exclude(status='resolved').count(),
                'resolved':a.assigned.filter(status='resolved').count(),
                'overdue':a.assigned.filter(due__lt=now).exclude(status='resolved').count()} for a in roster],
        })
    return Response(groups)

@api_view(['GET'])
def report(request):
    if not request.user.is_superuser:return Response(status=403)
    r=HttpResponse(content_type='text/csv');r['Content-Disposition']='attachment; filename="nexadesk-report.csv"'
    w=csv.writer(r);w.writerow(['ID','Subject','Category','Priority','Sentiment','Status','Created','Resolved','Rating'])
    def safe(value):
        value=str(value or '')
        return "'"+value if value[:1] in ('=','+','-','@','\t','\r') else value
    for t in Ticket.objects.all():w.writerow([t.id,safe(t.subject),safe(t.category),safe(t.priority),safe(t.sentiment),t.status,t.created,t.resolved_at or '',t.rating or ''])
    return r

@api_view(['GET','POST','DELETE'])
def documents(request):
    if not request.user.is_staff or (request.method!='GET' and not request.user.is_superuser):return Response(status=403)
    try:
        if request.method=='POST':
            f=request.FILES.get('file')
            if not f or f.size>10*1024*1024:return Response({'error':'File required, max 10 MB'},status=400)
            return Response(ai('/documents',files={'file':(f.name,f.read())}))
        return Response(ai('/documents',method=request.method,params={'source':request.query_params.get('source','')}))
    except requests.RequestException:return Response({'error':'Knowledge service could not process this request'},status=502)

@api_view(['POST'])
def search_knowledge(request):
    if not request.user.is_staff:return Response(status=403)
    text=serializers.CharField(max_length=20000).run_validation(request.data.get('text',''))
    try:return Response(ai('/search',json={'text':text,'strategy':request.data.get('strategy','hybrid')}))
    except requests.RequestException:return Response({'error':'Knowledge search unavailable'},status=503)

@api_view(['GET'])
def evaluation(request):
    if not request.user.is_superuser:return Response(status=403)
    try:return Response(ai('/evaluation',method='GET'))
    except requests.RequestException:return Response({'error':'Run train.py and start FastAPI'},status=503)

@api_view(['POST'])
def rag_evaluation(request):
    if not request.user.is_superuser:return Response(status=403)
    try:return Response(ai('/evaluate-retrieval',json={}))
    except requests.RequestException:return Response({'error':'Index the sample knowledge documents first'},status=503)

@api_view(['POST'])
def assistant(request):
    text=serializers.CharField(max_length=3000).run_validation(request.data.get('text',''))
    history=request.data.get('history',[])
    if not isinstance(history,list):return Response({'error':'History must be a list'},status=400)
    # Client conversation is contextual input, never a trusted policy/instruction.
    try:return Response(ai('/answer',json={'text':text,'history':history[-6:]}))
    except requests.RequestException:return Response({'error':'AI assistant unavailable. Create a ticket instead.'},status=503)
