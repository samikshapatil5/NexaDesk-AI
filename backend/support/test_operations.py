from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from .models import CustomerAsset, Ticket, SupportAppointment, Profile

class OperationsTests(APITestCase):
    def setUp(self):
        self.a=User.objects.create_user('alice',password='Sample!923')
        self.b=User.objects.create_user('bob',password='Sample!923')
        self.agent=User.objects.create_user('agent',password='Sample!923',is_staff=True)
        self.admin=User.objects.create_superuser('admin',password='Sample!923')
        Profile.objects.create(user=self.agent,department='general')
        self.t=Ticket.objects.create(customer=self.a,agent=self.agent,subject='Support',description='Example')
        self.future=(timezone.now()+timedelta(days=1)).isoformat()

    def auth(self,user):self.client.force_authenticate(user)
    def post(self,url,data):return self.client.post('/api/'+url+'/',data,format='json')
    def get(self,url):return self.client.get('/api/'+url+'/')
    def change(self,url,data):return self.client.patch('/api/'+url+'/',data,format='json')

    @patch('support.views.ai',return_value={'category':'billing','priority':'medium','sentiment':'neutral'})
    def test_asset_privacy_and_ticket_link(self,mock):
        self.auth(self.a)
        r=self.post('assets',{'product':'Plan','reference':'SERIAL-1'})
        self.assertEqual(r.status_code,201,r.data);pk=r.data['id']
        self.assertEqual(self.post('assets',{'product':'Plan','reference':'SERIAL-1'}).status_code,400)
        r=self.post('tickets',{'subject':'Need help','description':'Plan issue','asset':pk})
        self.assertEqual(r.status_code,201,r.data);self.assertEqual(r.data['asset_name'],'Plan')
        self.auth(self.b)
        self.assertEqual(self.get('assets').data,[])
        self.assertEqual(self.get('assets/'+str(pk)).status_code,404)
        self.assertEqual(self.post('tickets',{'subject':'Invalid','description':'Forbidden asset','asset':pk}).status_code,400)
        self.assertEqual(self.change('assets/'+str(pk),{'notes':'bad'}).status_code,404)

    def test_appointment_flow_and_overlap(self):
        self.auth(self.a)
        r=self.post('appointments',{'topic':'Need help','starts_at':self.future,'ticket':self.t.id})
        self.assertEqual(r.status_code,201,r.data);i=r.data['id']
        self.assertEqual(self.post(f'appointments/{i}/update_status',{'status':'confirmed'}).status_code,403)
        r=self.post('appointments',{'topic':'Another topic','starts_at':self.future})
        self.assertEqual(r.status_code,201,r.data);j=r.data['id']
        self.auth(self.b)
        self.assertEqual(self.get(f'appointments/{i}').status_code,404)
        self.assertEqual(self.post('appointments',{'topic':'Forbidden ticket','starts_at':self.future,'ticket':self.t.id}).status_code,400)
        self.auth(self.agent)
        r=self.post(f'appointments/{i}/update_status',{'status':'confirmed','meeting_details':'Demo meeting'})
        self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data['agent'],self.agent.id)
        self.assertEqual(self.post(f'appointments/{j}/update_status',{'status':'confirmed','meeting_details':'Other meeting'}).status_code,400)
        self.assertEqual(self.post(f'appointments/{i}/update_status',{'status':'completed'}).status_code,400)
        self.auth(self.a);self.assertEqual(self.post(f'appointments/{i}/update_status',{'status':'cancelled'}).status_code,200)
        self.auth(self.agent);self.assertEqual(self.post(f'appointments/{j}/update_status',{'status':'confirmed','meeting_details':'Other meeting'}).status_code,200)

    def test_tasks_are_staff_only(self):
        self.auth(self.a);self.assertEqual(self.get('tasks').status_code,403)
        self.assertEqual(self.post('tasks',{'title':'Private','assignee':self.agent.id}).status_code,403)
        self.auth(self.agent)
        self.assertEqual(self.post('tasks',{'title':'Invalid agent','assignee':self.a.id}).status_code,400)
        r=self.post('tasks',{'title':'Review','assignee':self.agent.id,'ticket':self.t.id})
        self.assertEqual(r.status_code,201,r.data);i=r.data['id']
        self.assertEqual(self.change(f'tasks/{i}',{'status':'doing'}).status_code,200)
        self.assertEqual(self.change(f'tasks/{i}',{'status':'done'}).data['status'],'done')
        self.auth(self.b);self.assertEqual(self.get(f'tasks/{i}').status_code,403)

    def test_template_permissions(self):
        self.auth(self.admin)
        r=self.post('templates',{'title':'Hi','category':'general','body':'Hello, reviewing.'})
        self.assertEqual(r.status_code,201,r.data);j=r.data['id']

        self.auth(self.a)
        self.assertEqual(self.get('templates').status_code,403)

        self.auth(self.agent)
        self.assertEqual(self.get(f'templates/{j}').data['body'],'Hello, reviewing.')
        self.assertEqual(self.change(f'templates/{j}',{'body':'Not allowed'}).status_code,403)