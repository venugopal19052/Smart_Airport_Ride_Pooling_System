import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Smart_Airport_Ride_Pooling_System.settings')
django.setup()

from Ride_Pooling_System.models import RideRequest, CabGroup, Cab
from Ride_Pooling_System.services import match_ride

def test_selective_matching():
    # 1. Setup - Clear all and add 2 cabs
    RideRequest.objects.all().delete()
    CabGroup.objects.all().delete()
    Cab.objects.all().delete()
    
    cab1 = Cab.objects.create(driver_name="Driver 1", license_number="V1", status='AVAILABLE', capacity=4, item_capacity=4)
    cab2 = Cab.objects.create(driver_name="Driver 2", license_number="V2", status='AVAILABLE', capacity=4, item_capacity=4)
    
    print("--- Test 1: Different Manual Locations ---")
    r1 = RideRequest.objects.create(source="Airport", destination="City A", luggage_count=1)
    match_ride(r1.id)
    r1.refresh_from_db()
    print(f"Ride 1 (Airport->City A) Status: {r1.status} (Expected: WAITING)")
    
    r2 = RideRequest.objects.create(source="Airport", destination="City B", luggage_count=1)
    res2 = match_ride(r2.id)
    r2.refresh_from_db()
    print(f"Ride 2 (Airport->City B) Match result: {res2}")
    print(f"Ride 2 Status: {r2.status} (Expected: WAITING/PENDING depending on cabs, NOT MATCHED)")
    
    print("\n--- Test 2: Same Manual Locations ---")
    r3 = RideRequest.objects.create(source="Airport", destination="City C", luggage_count=1)
    match_ride(r3.id)
    r3.refresh_from_db()
    print(f"Ride 3 (Airport->City C) Status: {r3.status}")
    
    r4 = RideRequest.objects.create(source="Airport", destination="City C", luggage_count=1)
    res4 = match_ride(r4.id)
    r4.refresh_from_db()
    print(f"Ride 4 (Airport->City C) Match result: {res4}")
    print(f"Ride 4 Status: {r4.status} (Expected: MATCHED)")
    
    r3.refresh_from_db()
    print(f"Ride 3 Status after Ride 4 joined: {r3.status} (Expected: MATCHED)")

    print("\n--- Test 3: Coordinate Proximity (Presets) ---")
    # RGIA coords (17.2403, 78.4294) -> Banjara Hills (17.4156, 78.4447)
    r5 = RideRequest.objects.create(
        source="RGIA", destination="Banjara", 
        source_lat=17.24, source_lng=78.42, 
        dest_lat=17.41, dest_lng=78.44, 
        luggage_count=1
    )
    match_ride(r5.id)
    
    # Jubilee Hills (17.42, 78.40) - Near Banjara Hills (~4km)
    r6 = RideRequest.objects.create(
        source="RGIA", destination="Jubilee", 
        source_lat=17.24, source_lng=78.42, 
        dest_lat=17.42, dest_lng=78.40, 
        luggage_count=1
    )
    res6 = match_ride(r6.id)
    r6.refresh_from_db()
    print(f"Ride 6 (Jubilee) near Ride 5 (Banjara): {res6}")
    print(f"Ride 6 Status: {r6.status} (Expected: MATCHED)")

if __name__ == "__main__":
    test_selective_matching()
