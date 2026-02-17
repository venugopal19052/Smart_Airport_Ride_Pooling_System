import math
from .models import Cab, RideRequest, CabGroup

from django.db import transaction

def match_ride(ride_request_id):
    """
    Matches a ride request to a cab group or creates a new one.
    This is a simplified greedy algorithm.
    """
    try:
        with transaction.atomic():
            # Lock the ride request
            ride = RideRequest.objects.select_for_update().get(id=ride_request_id)
            if ride.status != 'PENDING':
                return "Ride already processed"
            
            # 1. Try to find an existing group that is collecting passengers
            # Lock candidate groups to prevent race conditions on capacity
            groups = CabGroup.objects.select_for_update().filter(status='COLLECTING')
            
            for group in groups:
                # Cleanup: If a group is somehow empty (records deleted), reset cab status if needed
                # or just use it as a fresh start.
                current_requests = group.ride_requests.all()
                if not current_requests.exists():
                    # Check if cab is still assigned properly
                    pass 

                # Check seat capacity
                if current_requests.count() >= group.cab.capacity:
                    continue
                
                # Check luggage capacity
                total_luggage = sum(req.luggage_count for req in current_requests)
                if total_luggage + ride.luggage_count > group.cab.item_capacity:
                    continue
                
                # Check Detour Tolerance (Simplified detour check)
                is_compatible = False
                
                if not current_requests.exists():
                    is_compatible = True
                else:
                    # Check if we have valid coordinates (not default 0.0)
                    has_new_coords = float(ride.dest_lat) != 0.0 or float(ride.dest_lng) != 0.0
                    
                    compatible_with_all = True
                    for req in current_requests:
                        has_req_coords = float(req.dest_lat) != 0.0 or float(req.dest_lng) != 0.0
                        
                        if has_new_coords and has_req_coords:
                            # Use distance-based matching
                            dist_dest = calculate_distance(ride.dest_lat, ride.dest_lng, req.dest_lat, req.dest_lng)
                            if dist_dest > 5.0: # 5km detour tolerance
                                compatible_with_all = False
                                break
                        else:
                            # Fallback to exact string matching for source AND destination
                            if ride.source.lower().strip() != req.source.lower().strip() or \
                               ride.destination.lower().strip() != req.destination.lower().strip():
                                compatible_with_all = False
                                break
                    
                    if compatible_with_all:
                        is_compatible = True
                
                if is_compatible:
                    group.ride_requests.add(ride)
                    
                    # Correct status logic:
                    # If this is the only person, it's WAITING. If there are others, it's MATCHED.
                    new_count = group.ride_requests.count()
                    if new_count > 1:
                        ride.status = 'MATCHED'
                        # Ensure everyone else is also MATCHED
                        group.ride_requests.all().update(status='MATCHED')
                    else:
                        ride.status = 'WAITING'
                    
                    ride.save()
                    
                    # If full (seats or luggage), mark as traveling
                    current_requests = group.ride_requests.all()
                    current_luggage = sum(req.luggage_count for req in current_requests)
                    if current_requests.count() >= group.cab.capacity or current_luggage >= group.cab.item_capacity:
                        group.status = 'TRAVELING'
                        group.save()
                    return "Matched to existing group"
    
            # 2. If no compatible group found, create a new one with an available cab
            # Lock available cabs
            available_cab = Cab.objects.select_for_update().filter(status='AVAILABLE').first()
            if available_cab:
                group = CabGroup.objects.create(cab=available_cab, status='COLLECTING')
                group.ride_requests.add(ride)
                
                available_cab.status = 'BUSY'
                available_cab.save()
                
                ride.status = 'WAITING' # Set to WAITING if they are the first in the cab
                ride.save()
                return "Created new group"
            
            return "No cab available"
            
    except RideRequest.DoesNotExist:
        return "Request not found"

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees) using Haversine formula.
    """
    try:
        lat1, lon1, lat2, lon2 = map(float, [lat1, lon1, lat2, lon2])
    except ValueError:
        return 0.0
        
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) * math.sin(dlat / 2) + math.cos(math.radians(lat1)) * \
        math.cos(math.radians(lat2)) * math.sin(dlon / 2) * math.sin(dlon / 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def get_mock_coords(location_name):
    """Returns (lat, lng) for common locations to support manual entry pricing."""
    if not location_name: return None
    
    loc = location_name.lower().strip()
    # Mock coordinates for common South Indian nodes
    catalog = {
        'airport': (17.2403, 78.4294), # RGIA
        'rgia': (17.2403, 78.4294),
        'hyderabad': (17.3850, 78.4867),
        'banjara': (17.4156, 78.4447),
        'bangalore': (12.9716, 77.5946),
        'kia': (13.1986, 77.7066),
        'chennai': (13.0827, 80.2707),
        'maa': (12.9941, 80.1709),
        'kochi': (9.9312, 76.2673),
        'cok': (10.1556, 76.3911),
        'guntur': (16.3067, 80.4365),
        'vijayawada': (16.5062, 80.6480),
        'secunderabad': (17.4399, 78.4983),
    }
    
    for key, coords in catalog.items():
        if key in loc:
            return coords
    return None

def calculate_fare(ride):
    """
    Calculate dynamic fare based on distance and demand.
    """
    # Base fare starting from 150
    base_fare = 150.0
    
    slat, slng = float(ride.source_lat), float(ride.source_lng)
    dlat, dlng = float(ride.dest_lat), float(ride.dest_lng)
    
    # If coordinates are missing (0.0), try mock geocoding
    if slat == 0.0 or slng == 0.0:
        coords = get_mock_coords(ride.source)
        if coords: slat, slng = coords
            
    if dlat == 0.0 or dlng == 0.0:
        coords = get_mock_coords(ride.destination)
        if coords: dlat, dlng = coords
    
    # Calculate distance with available coords (mock or real)
    distance = calculate_distance(slat, slng, dlat, dlng)
    
    # If still 0 (unknown locations), use a deterministic variation based on string length
    if distance < 0.1:
        # Provide variation between 15km and 60km based on name length
        variation = (len(ride.destination) * 3) % 45
        distance = 15.0 + variation
        
    per_km_rate = 18.0 
    fare = base_fare + (distance * per_km_rate)
    
    # Surge pricing based on demand
    active_requests = RideRequest.objects.filter(status='PENDING').count()
    active_cabs = Cab.objects.filter(status='AVAILABLE').count()
    
    if active_cabs > 0:
        utilization = active_requests / active_cabs
        surge = 1.0 + (utilization * 0.1) if utilization > 1 else 1.0
        surge = min(surge, 3.0)
    else:
        surge = 1.3
        
    total_fare = fare * surge
    return round(total_fare, 2)
