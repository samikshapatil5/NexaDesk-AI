from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import Ticket,Profile
from django.core.files.uploadedfile import SimpleUploadedFile
import tempfile

class WorkflowTests(APITestCase):
    def setUp(self):
        self.customer=User.objects.create_user('alice',password='Strong!4321')
        self.other=User.objects.create_user('bob',password='Strong!4321')
        self.agent=User.objects.create_user('agent',password='Strong!4321',is_staff=True)
        self.admin=User.objects.create_superuser('admin',password='Strong!4321')
        Profile.objects.create(user=self.agent,department='billing')
        self.ticket=Ticket.objects.create(customer=self.customer,subject='Refund',description='Help please',agent=self.agent,category='billing')

    def auth(self,user):self.client.force_authenticate(user)
    def call(self,action,data):return self.client.post(f'/api/tickets/{self.ticket.id}/{action}/',data,format='json')

    def test_login_and_roles(self):
        r=self.client.post('/api/login/',{'username':'admin','password':'Strong!4321'},format='json')
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()['role'],'admin')
        self.assertEqual(self.client.get('/api/tickets/').status_code,401)

    @patch('support.views.ai',return_value={'category':'billing','priority':'high','sentiment':'negative','details':{}})
    def test_customer_ticket_auto_routes(self,mock):
        self.auth(self.customer)
        r=self.client.post('/api/tickets/',{'subject':'Double charge','description':'Urgent refund','status':'resolved'},format='json')
        self.assertEqual(r.status_code,201,r.data);self.assertEqual(r.data['agent'],self.agent.id);self.assertEqual(r.data['status'],'open')

    def test_isolation(self):
        self.auth(self.other)
        self.assertEqual(self.client.get(f'/api/tickets/{self.ticket.id}/').status_code,404)
        self.assertEqual(self.client.get('/api/tickets/').json(),[])
        self.assertEqual(self.client.get('/api/analytics/').status_code,403)
        self.assertEqual(self.client.get('/api/documents/').status_code,403)

    @patch('support.views.ai',return_value={'answer':'Draft answer','evidence':[{'source':'billing.txt','text':'Policy'}],'mode':'generated'})
    def test_draft_hidden_until_published(self,mock):
        self.auth(self.agent);r=self.call('suggest',{});self.assertEqual(r.status_code,200,r.data)
        self.auth(self.customer);r=self.client.get(f'/api/tickets/{self.ticket.id}/')
        self.assertNotIn('suggestion',r.json());self.assertNotIn('evidence',r.json());self.assertEqual(r.json()['response'],'')
        self.assertEqual(self.call('manage',{'status':'resolved'}).status_code,403)
        self.auth(self.agent);self.assertEqual(self.call('reply',{'body':'Reviewed reply','internal':False}).status_code,200)
        self.auth(self.customer);self.assertEqual(self.client.get(f'/api/tickets/{self.ticket.id}/').json()['response'],'Reviewed reply')

    def test_private_note_and_feedback(self):
        self.auth(self.agent);self.assertEqual(self.call('reply',{'body':'Internal note','internal':True}).status_code,200)
        self.assertEqual(self.call('manage',{'status':'resolved'}).status_code,200)
        self.auth(self.customer);r=self.client.get(f'/api/tickets/{self.ticket.id}/')
        self.assertEqual(r.json()['messages'],[])
        self.assertEqual(self.call('reply',{'body':'Private','internal':True}).status_code,403)
        self.assertEqual(self.call('feedback',{'rating':5,'feedback':'Great'}).status_code,200)
        self.assertEqual(self.call('feedback',{'rating':6}).status_code,400)

    def test_attachment_access(self):
        with tempfile.TemporaryDirectory() as d,override_settings(MEDIA_ROOT=d):
            self.auth(self.customer)
            r=self.client.post(f'/api/tickets/{self.ticket.id}/attach/',{'file':SimpleUploadedFile('log.txt',b'example')},format='multipart')
            self.assertEqual(r.status_code,201,r.data);id=r.json()['attachments'][0]['id']
            self.auth(self.other);self.assertEqual(self.client.get(f'/api/tickets/{self.ticket.id}/files/{id}/').status_code,404)
            self.auth(self.agent);r=self.client.get(f'/api/tickets/{self.ticket.id}/files/{id}/')
            self.assertEqual(r.status_code,200);self.assertEqual(b''.join(r.streaming_content),b'example')

    def test_admin_and_reports(self):
        self.auth(self.agent);self.assertEqual(self.client.post('/api/agents/',{},format='json').status_code,403)
        self.auth(self.admin);r=self.client.post('/api/agents/',{'username':'newagent','password':'Strong!7654','department':'technical'},format='json')
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(self.client.get('/api/customers/').status_code,200)
        self.assertEqual(self.client.get('/api/report/').status_code,200)
        self.assertEqual(self.client.get('/api/analytics/').status_code,200)