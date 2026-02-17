import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Smart_Airport_Ride_Pooling_System.settings')
django.setup()

from Ride_Pooling_System.models import RideRequest, CabGroup, Cab
from Ride_Pooling_System.services import match_ride

def verify_matching():
    with open("verify_matching_log.txt", "w") as f:
        try:
            # Clear state
            CabGroup.objects.all().delete()
            RideRequest.objects.all().delete()
            Cab.objects.all().update(status='AVAILABLE')
            f.write("System Cleared.\n")

            # 1. DIFFERENT Locations (Manual entry, 0.0 coords)
            r1 = RideRequest.objects.create(source='Airport', destination='City A', luggage_count=1)
            r2 = RideRequest.objects.create(source='Airport', destination='City B', luggage_count=1)
            
            match_ride(r1.id)
            res = match_ride(r2.id)
            f.write(f"Match result for DIFFERENT locations: {res}\n")
            
            # 2. SAME Locations (Manual entry, 0.0 coords)
            r3 = RideRequest.objects.create(source='Airport', destination='City C', luggage_count=1)
            r4 = RideRequest.objects.create(source='Airport', destination='City C', luggage_count=1)
            
            match_ride(r3.id)
            res2 = match_ride(r4.id)
            f.write(f"Match result for SAME locations: {res2}\n")
            
            f.write("Verification Complete.\n")
        except Exception as e:
            f.write(f"Error: {e}\n")

if __name__ == "__main__":
    verify_matching()
