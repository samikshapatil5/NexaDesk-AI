"""Exercise authorization on REST endpoints, not just React menu visibility."""
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch
from rest_framework.test import APITestCase
from .models import Ticket, Profile, StaffTask, SupportAppointment

class RoleIsolationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin=User.objects.create_superuser('boss',password='Test!12345')
        cls.agent=User.objects.create_user('firstagent',is_staff=True,password='Test!12345')
        cls.other=User.objects.create_user('secondagent',is_staff=True,password='Test!12345')
        cls.customer=User.objects.create_user('customer1',password='Test!12345')
        cls.customer2=User.objects.create_user('customer2',password='Test!12345')
        Profile.objects.create(user=cls.agent,department='billing')
        Profile.objects.create(user=cls.other,department='technical')
        cls.mine=Ticket.objects.create(customer=cls.customer,agent=cls.agent,subject='mine',description='Example')
        cls.others=Ticket.objects.create(customer=cls.customer2,agent=cls.other,subject='other',description='Example')
        cls.unassigned=Ticket.objects.create(customer=cls.customer2,subject='unassigned',description='Example')
        cls.task=StaffTask.objects.create(title='First follow up',ticket=cls.mine,assignee=cls.agent,created_by=cls.admin)
        cls.other_task=StaffTask.objects.create(title='Second follow up',ticket=cls.others,assignee=cls.other,created_by=cls.admin)
        cls.appointment=SupportAppointment.objects.create(topic='First appointment',customer=cls.customer,agent=cls.agent,ticket=cls.mine,starts_at=timezone.now()+timedelta(days=2))
        cls.other_appointment=SupportAppointment.objects.create(topic='Second appointment',customer=cls.customer2,agent=cls.other,ticket=cls.others,starts_at=timezone.now()+timedelta(days=3))
        cls.unassigned_appointment=SupportAppointment.objects.create(topic='Unassigned appointment',customer=cls.customer,starts_at=timezone.now()+timedelta(days=4))

    def as_user(self,u):self.client.force_authenticate(u)
    def get(self,path):return self.client.get('/api/'+path+'/')
    def post(self,path,data=None):return self.client.post('/api/'+path+'/',data or {},format='json')
    def change(self,path,data):return self.client.patch('/api/'+path+'/',data,format='json')

    def test_admin_company_scope(self):
        self.as_user(self.admin)
        self.assertEqual(len(self.get('tickets').data),3)
        stats=self.get('analytics').data
        self.assertEqual(stats['scope'],'company')
        self.assertEqual(stats['total'],3)
        self.assertEqual(stats['customer_count'],2)
        self.assertEqual(stats['agent_count'],2)
        self.assertEqual(stats['unassigned'],1)
        self.assertEqual(len(stats['agent_workload']),2)
        self.assertEqual(self.get('report').status_code,200)
        self.assertEqual(self.get('agents').status_code,200)
        self.assertEqual(len(self.get('appointments').data),3)
        self.assertEqual(len(self.get('tasks').data),2)

    def test_agent_personal_scope_and_reports(self):
        self.as_user(self.agent)
        self.assertEqual([x['id'] for x in self.get('tickets').data],[self.mine.id])
        self.assertEqual(self.get(f'tickets/{self.others.id}').status_code,404)
        self.assertEqual(self.get(f'tickets/{self.unassigned.id}').status_code,404)
        stats=self.get('analytics').data
        self.assertEqual(stats['scope'],'personal');self.assertEqual(stats['total'],1)
        self.assertNotIn('agent_workload',stats)
        self.assertNotIn('customer_count',stats)
        for path in ['agents','customers','report','evaluation']:
            self.assertEqual(self.get(path).status_code,403,path)
        self.assertEqual(self.post('rag-evaluation').status_code,403)

    def test_agent_cannot_mutate_other_ticket_or_reassign(self):
        self.as_user(self.agent)
        for action,body in [('manage',{'status':'resolved'}),('reply',{'body':'Forbidden'}),('suggest',{})]:
            self.assertEqual(self.post(f'tickets/{self.others.id}/{action}',body).status_code,404)
        self.assertEqual(self.post(f'tickets/{self.mine.id}/manage',{'agent':self.other.id}).status_code,403)
        self.assertEqual(self.post(f'tickets/{self.mine.id}/manage',{'status':'escalated'}).status_code,200)
        self.as_user(self.admin)
        self.assertEqual(self.post(f'tickets/{self.mine.id}/manage',{'agent':self.other.id}).status_code,200)
        self.as_user(self.agent)
        self.assertEqual(self.get(f'tickets/{self.mine.id}').status_code,404)
        self.as_user(self.other);self.assertEqual(self.get(f'tickets/{self.mine.id}').status_code,200)

    def test_agent_tasks_isolated(self):
        self.as_user(self.agent);self.assertEqual([r['id'] for r in self.get('tasks').data],[self.task.id])
        self.assertEqual(self.get(f'tasks/{self.other_task.id}').status_code,404)
        self.assertEqual(self.change(f'tasks/{self.other_task.id}',{'status':'done'}).status_code,404)
        self.assertEqual(self.post('tasks',{'title':'Forbidden','assignee':self.other.id}).status_code,400)
        self.assertEqual(self.post('tasks',{'title':'Forbidden ticket','ticket':self.others.id}).status_code,400)
        self.assertEqual(self.change(f'tasks/{self.task.id}',{'assignee':self.other.id}).status_code,400)
        r=self.post('tasks',{'title':'My new task','ticket':self.mine.id})
        self.assertEqual(r.status_code,201,r.data);self.assertEqual(r.data['assignee'],self.agent.id)

    def test_appointment_scope_and_routing(self):
        self.as_user(self.agent)
        self.assertEqual([r['id'] for r in self.get('appointments').data],[self.appointment.id])
        self.assertEqual(self.get(f'appointments/{self.other_appointment.id}').status_code,404)
        self.assertEqual(self.post(f'appointments/{self.other_appointment.id}/update_status',{'status':'cancelled'}).status_code,404)
        self.assertEqual(self.post(f'appointments/{self.unassigned_appointment.id}/update_status',{'status':'confirmed','meeting_details':'Test'}).status_code,404)
        self.as_user(self.customer)
        r=self.post('appointments',{'topic':'New appointment','ticket':self.mine.id,'starts_at':(timezone.now()+timedelta(days=10)).isoformat()})
        self.assertEqual(r.status_code,201,r.data);self.assertEqual(r.data['agent'],self.agent.id)
        self.as_user(self.admin)
        r=self.post(f'appointments/{self.appointment.id}/update_status',{'status':'confirmed','meeting_details':'At desk'})
        self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data['agent'],self.agent.id)

    @patch('support.views.ai',return_value=[])
    def test_agent_knowledge_read_only(self,mocked):
        self.as_user(self.agent)
        self.assertEqual(self.get('documents').status_code,200)
        self.assertEqual(self.post('documents').status_code,403)
        self.assertEqual(self.client.delete('/api/documents/?source=test.txt').status_code,403)

    def test_customer_no_staff_resources(self):
        self.as_user(self.customer)
        self.assertEqual([r['id'] for r in self.get('tickets').data],[self.mine.id])
        self.assertEqual(self.get('analytics').status_code,403)
        self.assertEqual(self.get('tasks').status_code,403)
        self.assertEqual(self.get('agents').status_code,403)
        self.assertEqual(self.get('documents').status_code,403)