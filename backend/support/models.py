from django.db import models
from django.contrib.auth.models import User

STATUSES = ('open', 'in_progress', 'waiting_customer', 'resolved', 'escalated')
CATEGORIES = ('billing', 'technical', 'account', 'delivery', 'subscription', 'security')
PRIORITIES = ('low', 'medium', 'high')
DEPARTMENTS = ('general', *CATEGORIES)

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    department = models.CharField(max_length=30, choices=[(s,s) for s in DEPARTMENTS], default='general')
    available = models.BooleanField(default=True)

class Ticket(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    agent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned')
    asset = models.ForeignKey('CustomerAsset', null=True, blank=True, on_delete=models.SET_NULL, related_name='tickets')
    subject = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, default='unknown')
    priority = models.CharField(max_length=50, default='unknown')
    sentiment = models.CharField(max_length=50, default='unknown')
    status = models.CharField(max_length=20, choices=[(s,s) for s in STATUSES], default='open')
    suggestion = models.TextField(blank=True)
    response = models.TextField(blank=True)
    ai_details = models.JSONField(default=dict, blank=True)
    evidence = models.JSONField(default=list, blank=True)
    generation_mode = models.CharField(max_length=20, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    due = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True)

class Message(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    body = models.TextField()
    internal = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

class Attachment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='attachments')
    uploader = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    file = models.FileField(upload_to='tickets/%Y/%m/')
    name = models.CharField(max_length=255)
    size = models.PositiveIntegerField()
    created = models.DateTimeField(auto_now_add=True)

class Event(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='events')
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=80)
    detail = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

class CustomerAsset(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assets')
    product = models.CharField(max_length=120)
    reference = models.CharField(max_length=100)
    purchased_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['customer','reference'], name='unique_customer_asset_reference')]

class SupportAppointment(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    agent = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='support_appointments')
    ticket = models.ForeignKey(Ticket, null=True, blank=True, on_delete=models.SET_NULL)
    topic = models.CharField(max_length=180)
    starts_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=[(s,s) for s in ('requested','confirmed','completed','cancelled')], default='requested')
    meeting_details = models.CharField(max_length=500, blank=True)
    created = models.DateTimeField(auto_now_add=True)

class StaffTask(models.Model):
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    ticket = models.ForeignKey(Ticket, null=True, blank=True, on_delete=models.SET_NULL)
    assignee = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='staff_tasks')
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='created_tasks')
    due = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=[(s,s) for s in ('todo','doing','done')], default='todo')
    created = models.DateTimeField(auto_now_add=True)

class ReplyTemplate(models.Model):
    title = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=30, choices=[(s,s) for s in DEPARTMENTS])
    body = models.TextField()
    updated = models.DateTimeField(auto_now=True)