from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from .models import RideRequest, Cab, CabGroup
from .serializers import RideRequestSerializer, CabSerializer
from .services import match_ride, calculate_fare

class RideRequestCreateView(generics.CreateAPIView):
    queryset = RideRequest.objects.all()
    serializer_class = RideRequestSerializer

    def perform_create(self, serializer):
        ride = serializer.save()
        
        # Calculate and save fare
        ride.fare = calculate_fare(ride)
        ride.save()
        
        # Trigger matching logic immediately
        # In a real high-throughput system, this would be a background task (Celery)
        match_ride(ride.id)

class RideStatusView(generics.RetrieveAPIView):
    queryset = RideRequest.objects.all()
    serializer_class = RideRequestSerializer

@api_view(['POST', 'GET']) # Allow GET for easier testing, though POST is preferred for actions
def cancel_ride(request, pk):
    try:
        ride = RideRequest.objects.get(pk=pk)
        if ride.status not in ['COMPLETED', 'CANCELLED']:
            ride.status = 'CANCELLED'
            ride.save()
            
            # Remove from any collecting group
            for group in ride.cab_group.all():
                if group.status == 'COLLECTING':
                    group.ride_requests.remove(ride)
        
        # If the request comes from the HTML frontend, redirect back to status page
        if 'application/json' not in request.META.get('HTTP_ACCEPT', ''):
            return redirect(f'/status/?ride_id={ride.id}')
            
        return Response({'status': 'Ride cancelled'})
    except RideRequest.DoesNotExist:
        if 'application/json' not in request.META.get('HTTP_ACCEPT', ''):
             return redirect('/status/')
        return Response(status=status.HTTP_404_NOT_FOUND)

# ... existing code ...
from django.shortcuts import render, redirect

# Frontend Views
def home(request):
    return render(request, 'Ride_Pooling_System/home.html')

def request_ride_page(request):
    errors = None
    if request.method == 'POST':
        data = {
            'source': request.POST.get('source'),
            'destination': request.POST.get('destination'),
            'source_lat': request.POST.get('source_lat') or "0.0",
            'source_lng': request.POST.get('source_lng') or "0.0",
            'dest_lat': request.POST.get('dest_lat') or "0.0",
            'dest_lng': request.POST.get('dest_lng') or "0.0",
            'luggage_count': request.POST.get('luggage_count') or 0,
        }
        serializer = RideRequestSerializer(data=data)
        if serializer.is_valid():
            ride = serializer.save()
            ride.fare = calculate_fare(ride)
            ride.save()
            match_ride(ride.id)
            return redirect(f'/status/?ride_id={ride.id}')
        else:
            errors = serializer.errors
    
    recent_rides = RideRequest.objects.all().order_by('-created_at')[:5]
    return render(request, 'Ride_Pooling_System/request_ride.html', {
        'recent_rides': recent_rides,
        'errors': errors
    })

def ride_status_page(request):
    ride_id = request.GET.get('ride_id')
    ride = None
    error = None
    if ride_id:
        try:
            ride = RideRequest.objects.get(id=ride_id)
        except RideRequest.DoesNotExist:
            error = f"Ride #{ride_id} not found."
    return render(request, 'Ride_Pooling_System/ride_status.html', {'ride': ride, 'error': error})

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required

# ... existing code ...

def admin_login_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_staff:
                login(request, user)
                return redirect('dashboard')
            else:
                error = "Access denied. Only staff members can login here."
        else:
            error = "Invalid username or password."
    return render(request, 'Ride_Pooling_System/admin_login.html', {'error': error})

def logout_view(request):
    logout(request)
    return redirect('home')

@login_required(login_url='admin-login')
def cab_setup_page(request):
    if request.method == 'POST':
        Cab.objects.create(
            driver_name=request.POST.get('driver_name'),
            license_number=request.POST.get('license_number'),
            capacity=request.POST.get('capacity'),
            status='AVAILABLE'
        )
        return redirect('cab-setup-page')
    
    cabs = Cab.objects.all()
    return render(request, 'Ride_Pooling_System/cab_setup.html', {'cabs': cabs})

@login_required(login_url='admin-login')
def dashboard(request):
    groups = CabGroup.objects.exclude(status='COMPLETED').order_by('-created_at')
    return render(request, 'Ride_Pooling_System/dashboard.html', {'groups': groups})

class CabCreateView(generics.CreateAPIView):
    # Helper to add cabs
    queryset = Cab.objects.all()
    serializer_class = CabSerializer
