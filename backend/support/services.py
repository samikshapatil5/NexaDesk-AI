import os
from datetime import timedelta
import requests
from django.contrib.auth.models import User
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count,Q
from django.utils import timezone
from .models import Event, Profile

AI_URL = os.getenv('AI_URL','http://127.0.0.1:8001').rstrip('/')

def ai(path, method='POST', **kwargs):
    r = requests.request(method, AI_URL+path, timeout=90, **kwargs)
    r.raise_for_status()
    return r.json()

def audit(ticket, actor, action, detail=''):
    Event.objects.create(ticket=ticket,actor=actor,action=action,detail=detail)

def notify(user,ticket,text):
    if not user:return
    if settings.EMAIL_NOTIFICATIONS and user.email:
        # Do not send private notes, document contents or customer descriptions by email.
        transaction.on_commit(lambda: send_mail('NexaDesk AI: ticket update',
            f'Your ticket #{ticket.id} has an update. Sign in to NexaDesk AI to view details.',
            settings.DEFAULT_FROM_EMAIL,[user.email],fail_silently=True))

def deadline(priority):
    return timezone.now()+timedelta(hours={'high':4,'medium':24,'low':72}.get(priority,24))

def route(category):
    q=User.objects.filter(is_active=True,is_staff=True,is_superuser=False,profile__available=True)
    matching=q.filter(profile__department=category)
    q=matching if matching.exists() else q.filter(profile__department='general')
    return q.annotate(load=Count('assigned',filter=~Q(assigned__status='resolved'))).order_by('load','id').first()

def profile_for(user):
    return Profile.objects.get_or_create(user=user)[0]

def role_of(user):
    return 'admin' if user.is_superuser else 'agent' if user.is_staff else 'customer'