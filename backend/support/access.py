"""Central authorization rules: hiding a frontend menu never grants access."""
from .models import Ticket

def visible_tickets(user, queryset=None):
    queryset=Ticket.objects.all() if queryset is None else queryset
    if user.is_superuser:
        return queryset
    if user.is_staff:
        return queryset.filter(agent=user)
    return queryset.filter(customer=user)
