import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Smart_Airport_Ride_Pooling_System.settings')
django.setup()

from Ride_Pooling_System.models import RideRequest, CabGroup
from django.db import connection

def reset_ids():
    with open("reset_log.txt", "w") as f:
        try:
            # Delete records
            cg_count = CabGroup.objects.all().count()
            rr_count = RideRequest.objects.all().count()
            CabGroup.objects.all().delete()
            RideRequest.objects.all().delete()
            f.write(f"Deleted {cg_count} CabGroups and {rr_count} RideRequests.\n")

            # Reset sequences (SQLite specific)
            with connection.cursor() as cursor:
                tables = connection.introspection.table_names()
                ride_table = None
                group_table = None
                
                for t in tables:
                    if 'riderequest' in t.lower():
                        ride_table = t
                    if 'cabgroup' in t.lower():
                        group_table = t
                
                if ride_table:
                    cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{ride_table}'")
                    f.write(f"Reset sequence for {ride_table}\n")
                if group_table:
                    cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{group_table}'")
                    f.write(f"Reset sequence for {group_table}\n")
                    
            f.write("Success: Booking IDs will now start from 1.\n")
        except Exception as e:
            f.write(f"Error resetting IDs: {str(e)}\n")

if __name__ == "__main__":
    reset_ids()
