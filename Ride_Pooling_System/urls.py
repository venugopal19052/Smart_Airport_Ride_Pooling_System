from django.urls import path
from .views import (
    RideRequestCreateView, RideStatusView, cancel_ride, CabCreateView,
    home, request_ride_page, ride_status_page, cab_setup_page, dashboard,
    admin_login_view, logout_view
)

urlpatterns = [
    # Frontend/HTML Routes
    path('', home, name='home'),
    path('request/', request_ride_page, name='request-ride-page'),
    path('status/', ride_status_page, name='ride-status-page'),
    path('cabs/', cab_setup_page, name='cab-setup-page'),
    path('dashboard/', dashboard, name='dashboard'),
    path('admin-login/', admin_login_view, name='admin-login'),
    path('logout/', logout_view, name='logout'),

    # API Routes
    path('api/request-ride/', RideRequestCreateView.as_view(), name='request-ride'),
    path('api/ride-status/<int:pk>/', RideStatusView.as_view(), name='ride-status'),
    path('api/cancel-ride/<int:pk>/', cancel_ride, name='cancel-ride'),
    path('api/setup-cab/', CabCreateView.as_view(), name='setup-cab'),
]
