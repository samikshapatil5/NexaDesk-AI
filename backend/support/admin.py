from django.contrib import admin
from .models import Ticket, Profile, Message, Event, Attachment

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display=('id','subject','customer','agent','status','priority','created')
    list_filter=('status','category','priority')
    search_fields=('subject','description','customer__username')

for model in (Profile,Message,Event,Attachment):
    admin.site.register(model)

from .models import CustomerAsset, SupportAppointment, StaffTask, ReplyTemplate
for model in (CustomerAsset, SupportAppointment, StaffTask, ReplyTemplate):
    admin.site.register(model)