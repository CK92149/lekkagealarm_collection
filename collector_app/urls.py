from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('', views.dashboard, name='dashboard'),
    path('devices/', views.devices, name='devices'),
    path('pairing-codes/generate/', views.generate_pairing_code, name='generate_pairing_code'),
    path('export/events.csv', views.export_events, name='export_events'),

    path('api/pair', views.PairIntegrationView.as_view(), name='pair_integration'),
    path('api/event', views.EventIngestView.as_view(), name='event_ingest'),
    path('api/heartbeat', views.HeartbeatView.as_view(), name='heartbeat'),
    path('api/devices', views.DevicesListView.as_view(), name='devices_list_api'),
    path('api/events', views.EventsListView.as_view(), name='events_list_api'),
]
