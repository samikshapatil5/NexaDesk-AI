"""Fictional V5 service-operations sample records; local demo only."""

from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.models import User
from django.db import transaction

from support.models import (
    CustomerAsset,
    SupportAppointment,
    StaffTask,
    ReplyTemplate,
    Ticket
)


class Command(BaseCommand):
    help = 'Populate NexaDesk support operations after seed_demo.'

    @transaction.atomic
    def handle(self, *args, **kwargs):

        if not settings.DEBUG:
            raise CommandError('Demo records require DEBUG=1')

        try:
            customer = User.objects.get(
                username='demo_customer',
                email='demo_customer@example.test'
            )

            agent = User.objects.get(
                username='demo_agent',
                email='demo_agent@example.test',
                is_staff=True
            )

            billing = User.objects.get(
                username='demo_billing',
                email='demo_billing@example.test',
                is_staff=True
            )

        except User.DoesNotExist:
            raise CommandError('Run seed_demo first.')

        t = Ticket.objects.filter(
            customer=customer
        ).order_by('id').first()

        now = timezone.now()

        # Registered products

        asset, _ = CustomerAsset.objects.get_or_create(
            customer=customer,
            reference='CM-DEMO-1042',
            defaults={
                'product': 'NexaDesk Business subscription',
                'purchased_on': timezone.localdate() - timedelta(days=36),
                'notes': 'Sample subscription for the project demo.'
            }
        )

        CustomerAsset.objects.get_or_create(
            customer=customer,
            reference='CM-DEMO-2091',
            defaults={
                'product': 'NexaDesk reporting add-on',
                'notes': 'Example add-on licence.'
            }
        )

        if t and not t.asset_id:
            t.asset = asset
            t.save(update_fields=['asset'])

        # Support appointments

        for topic, days, status, assigned in [
            ('Review payment issue', 1, 'requested', billing),
            ('Account configuration walkthrough', 0, 'confirmed', agent),
            ('Subscription onboarding', -2, 'completed', billing)
        ]:

            SupportAppointment.objects.get_or_create(
                customer=customer,
                topic=topic,
                defaults={
                    'ticket': t if t and t.agent_id == assigned.id else None,
                    'starts_at': now + timedelta(days=days, hours=2),
                    'status': status,
                    'agent': assigned,
                    'meeting_details': (
                        'Meet at the demo support desk. '
                        'This is a fictional appointment.'
                        if status in ('confirmed', 'completed')
                        else ''
                    )
                }
            )

        # Staff tasks

        for title, description, person, state, days in [

            (
                'Verify payment reference',
                'Review the customer-provided transaction reference; '
                'never request card details.',
                billing,
                'todo',
                1
            ),

            (
                'Follow up on outstanding ticket',
                'Confirm if customer still needs assistance.',
                agent,
                'todo',
                2
            ),

            (
                'Prepare account recovery guide',
                'Draft a clear guide using approved policies.',
                agent,
                'doing',
                1
            ),

            (
                'Review billing knowledge article',
                'Check accuracy of demo refund instructions.',
                billing,
                'done',
                -1
            )

        ]:

            StaffTask.objects.get_or_create(
                title=title,
                created_by=agent,
                defaults={
                    'description': description,
                    'assignee': person,
                    'status': state,
                    'due': now + timedelta(days=days),
                    'ticket': t if t and t.agent_id == person.id else None
                }
            )

        # Reply templates

        for title, cat, body in [

            (
                'Acknowledge request',
                'general',
                'Thank you for contacting support. '
                'I have received your request and will review the details.'
            ),

            (
                'Request order reference',
                'billing',
                'Could you share your order reference so I can investigate? '
                'Please do not send card details or passwords.'
            ),

            (
                'Request safe screenshot',
                'technical',
                'Could you attach a screenshot of the error '
                'after removing any private information?'
            ),

            (
                'Resolution confirmation',
                'general',
                'The support team has reviewed your issue. '
                'Please let us know if you still need assistance.'
            )

        ]:

            ReplyTemplate.objects.get_or_create(
                title=title,
                defaults={
                    'category': cat,
                    'body': body
                }
            )

        self.stdout.write(
            self.style.SUCCESS(
                'NexaDesk AI sample operational records are ready.'
            )
        )