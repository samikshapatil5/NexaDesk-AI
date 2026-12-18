from django.urls import path, include
from django.contrib import admin
from rest_framework.routers import DefaultRouter
from support import views, operations

router = DefaultRouter()

router.register('tickets', views.Tickets, basename='tickets')

for name, view in [
    ('assets', operations.Assets),
    ('appointments', operations.Appointments),
    ('tasks', operations.Tasks),
    ('templates', operations.Templates)
]:
    router.register(name, view, basename=name)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),

    # Authentication
    path('api/register/', views.register),
    path('api/login/', views.login),
    path('api/logout/', views.logout),
    path('api/me/', views.me),

    # Agent and customer management
    path('api/agents/', views.agents),
    path('api/agents/<int:pk>/', views.update_agent),
    path('api/customers/', views.customers),

    # Analytics
    path('api/analytics/', views.analytics),
    path('api/report/', views.report),

    # Knowledge management
    path('api/documents/', views.documents),
    path('api/knowledge-search/', views.search_knowledge),

    # AI and ML evaluation
    path('api/evaluation/', views.evaluation),
    path('api/rag-evaluation/', views.rag_evaluation),

    # AI assistant
    path('api/assistant/', views.assistant),
]