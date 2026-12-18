"""Run on a fresh local demo database only. Never run on a public deployment."""
from datetime import timedelta
from django.core.management.base import BaseCommand,CommandError
from django.contrib.auth.models import User
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from support.models import Ticket, Message, Profile, Event
from support.services import deadline
class Command(BaseCommand):
    help='Create fictional demo accounts and tickets (local DEBUG only).'
    @transaction.atomic
    def handle(self,*args,**kwargs):
        if not settings.DEBUG:raise CommandError('Demo accounts only permitted with DEBUG=1')
        password='NexaDesk!2026'
        def user(name,first,staff=False,admin=False,dept='general'):
            u,new=User.objects.get_or_create(username=name,defaults={'first_name':first,'email':f'{name}@example.test','is_staff':staff,'is_superuser':admin})
            if not new and not u.email.endswith('@example.test'):raise CommandError(f'Existing non-demo account: {name}')
            if new:u.set_password(password);u.save()
            Profile.objects.get_or_create(user=u,defaults={'department':dept})
            return u
        admin=user('demo_admin','Riya',True,True)
        agents=[user('demo_agent','Arjun',True,dept='general'),user('demo_billing','Meera',True,dept='billing'),user('demo_tech','Kabir',True,dept='technical')]
        customers=[user('demo_customer','Aditi'),user('demo_nikhil','Nikhil'),user('demo_sana','Sana')]
        rows=[
          ('Payment deducted after failed checkout','I paid for an order but checkout showed an error. Please review the payment.', 'billing','high','negative','open',1),
          ('Cannot reset my password','My password reset link has expired. Please help me regain access.', 'account','medium','neutral','in_progress',0),
          ('Application crashes when opening reports','The mobile application immediately closes when I open reports.', 'technical','high','negative','escalated',2),
          ('Change my subscription plan','I want to move to the annual plan before my next renewal.', 'subscription','low','neutral','waiting_customer',0),
          ('Tracking number not updating','My parcel tracking has not changed in two days.', 'delivery','medium','negative','open',0),
          ('Unrecognized sign-in message','I received a notification from a device I do not recognize.', 'security','high','negative','in_progress',0),
          ('Need a copy of my invoice','Thanks for your help. Please send a copy of the invoice.', 'billing','low','positive','resolved',1),
          ('Update profile email','I have a new email address and need to update my profile.', 'account','low','neutral','resolved',0),
          ('Export report button fails','The button does not respond in the browser.', 'technical','medium','negative','resolved',2),
          ('Package arrived damaged','One item in my shipment is damaged.', 'delivery','high','negative','in_progress',0),
          ('Pause membership','Can I pause my subscription this month?', 'subscription','medium','neutral','resolved',0),
          ('Report suspicious email','I received a suspicious message asking for a password.', 'security','high','negative','resolved',0),
          ('Duplicate invoice charge','My statement shows two charges for the same purchase.', 'billing','high','negative','open',1),
          ('Cannot upload a screenshot','The upload page shows an error.', 'technical','medium','neutral','waiting_customer',2),
          ('Request account closure','Please advise how I can close an old account.', 'account','low','neutral','resolved',0),
          ('Order not delivered','The shipment is marked delivered but I have not received it.', 'delivery','high','negative','open',0),
        ]
        now=timezone.now()
        for i,(subject,description,category,priority,sentiment,status,a) in enumerate(rows):
            t,new=Ticket.objects.get_or_create(customer=customers[i%3],subject=subject,defaults={'description':description,'category':category,'priority':priority,'sentiment':sentiment,'status':status,'agent':agents[a],'due':deadline(priority)})
            if not new:continue
            created=now-timedelta(days=i%12,hours=i*2)
            Ticket.objects.filter(pk=t.pk).update(created=created,updated=created+timedelta(hours=1),due=created+timedelta(hours=4 if priority=='high' else 24 if priority=='medium' else 72))
            Event.objects.create(ticket=t,actor=t.customer,action='Demo ticket created')
            if status=='resolved':
                reply='Thank you for contacting us. Our support team has reviewed this sample ticket and recorded a resolution.'
                Message.objects.create(ticket=t,author=t.agent,body=reply)
                Ticket.objects.filter(pk=t.pk).update(response=reply,resolved_at=created+timedelta(hours=2+i),rating=4+i%2,feedback='Helpful support.')
            elif status in ('in_progress','waiting_customer','escalated'):
                Message.objects.create(ticket=t,author=t.agent,body='Thank you for sharing the details. We are reviewing your request.')
        self.stdout.write(self.style.SUCCESS('Demo data ready. demo_admin / demo_agent / demo_customer — NexaDesk!2026'))
