from rest_framework import serializers
from .models import Ticket, Message, Attachment, Event, CustomerAsset

class MessageSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', default='Former user', read_only=True)
    author_staff = serializers.BooleanField(source='author.is_staff', default=False, read_only=True)
    class Meta:
        model = Message
        fields = ['id','author_name','author_staff','body','internal','created']

class AttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attachment
        fields = ['id','name','size','created']

class EventSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.username', default='System', read_only=True)
    class Meta:
        model = Event
        fields = ['id','actor_name','action','detail','created']

class TicketSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)
    agent_name = serializers.CharField(source='agent.username', read_only=True, default='Unassigned')
    description = serializers.CharField(max_length=10000)
    asset_name = serializers.CharField(source="asset.product", read_only=True, default="")
    def validate_asset(self, value):
        if value and value.customer_id != self.context["request"].user.id:
            raise serializers.ValidationError("Select a product from your registered products.")
        return value
    class Meta:
        model = Ticket
        fields = '__all__'
        read_only_fields = [f.name for f in Ticket._meta.fields if f.name not in ('subject','description','asset')]
    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self.context['request'].user.is_staff:
            for key in ('suggestion','ai_details','evidence','generation_mode'):
                data.pop(key,None)
        return data

class DetailSerializer(TicketSerializer):
    messages = serializers.SerializerMethodField()
    attachments = AttachmentSerializer(many=True, read_only=True)
    events = serializers.SerializerMethodField()
    def get_messages(self,obj):
        q = obj.messages.select_related('author').order_by('created')
        if not self.context['request'].user.is_staff: q=q.filter(internal=False)
        return MessageSerializer(q,many=True).data
    def get_events(self,obj):
        return EventSerializer(obj.events.select_related('actor').order_by('-created'),many=True).data if self.context['request'].user.is_staff else []