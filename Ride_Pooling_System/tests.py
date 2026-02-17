from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from .models import Cab, RideRequest, CabGroup

class RidePoolingSystemTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        # Create Cabs
        self.cab1 = Cab.objects.create(driver_name="Driver A", license_number="L1", capacity=2, status='AVAILABLE')
        self.cab2 = Cab.objects.create(driver_name="Driver B", license_number="L2", capacity=2, status='AVAILABLE')

    def test_ride_creation_and_matching(self):
        print("\nRunning test_ride_creation_and_matching...")
        # 1. Create first request
        data1 = {
            "source": "Airport", "destination": "Downtown",
            "source_lat": 12.9716, "source_lng": 77.5946,
            "dest_lat": 13.0000, "dest_lng": 77.6000, # Approx location A
            "luggage_count": 1
        }
        response = self.client.post(reverse('request-ride'), data1)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        ride1_id = response.data['id']
        
        # Verify Ride 1 is matched to a new group
        ride1 = RideRequest.objects.get(id=ride1_id)
        print(f"Ride 1 Status: {ride1.status}, Fare: {ride1.fare}")
        self.assertEqual(ride1.status, 'MATCHED')
        self.assertTrue(ride1.fare > 50)
        self.assertEqual(ride1.cab_group.count(), 1)
        group1 = ride1.cab_group.first()
        self.assertEqual(group1.cab, self.cab1)
        
        # 2. Create second request (Similar destination)
        data2 = {
            "source": "Airport", "destination": "Near Downtown",
            "source_lat": 12.9716, "source_lng": 77.5946,
            "dest_lat": 13.0010, "dest_lng": 77.6010, # Very close to A
            "luggage_count": 1
        }
        response = self.client.post(reverse('request-ride'), data2)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        ride2_id = response.data['id']
        
        # Verify Ride 2 joined Group 1
        ride2 = RideRequest.objects.get(id=ride2_id)
        print(f"Ride 2 Status: {ride2.status}, Joined Group: {ride2.cab_group.first().id}")
        self.assertEqual(ride2.status, 'MATCHED')
        self.assertEqual(ride2.cab_group.first(), group1)
        
        # Verify Group 1 is now full (capacity 2) and status might be traveling if logic sets it
        group1.refresh_from_db()
        self.assertEqual(group1.ride_requests.count(), 2)
        # My logic sets it to TRAVELING if full
        print(f"Group 1 Status: {group1.status}")
        self.assertEqual(group1.status, 'TRAVELING')

        # 3. Create third request (Should go to Cab 2 as Cab 1 is full/traveling)
        data3 = {
            "source": "Airport", "destination": "Suburb",
            "source_lat": 12.9716, "source_lng": 77.5946,
            "dest_lat": 13.1000, "dest_lng": 77.7000, 
            "luggage_count": 1
        }
        response = self.client.post(reverse('request-ride'), data3)
        ride3 = RideRequest.objects.get(id=response.data['id'])
        
        print(f"Ride 3 Status: {ride3.status}, Group Cab: {ride3.cab_group.first().cab.driver_name}")
        self.assertEqual(ride3.status, 'MATCHED')
        group2 = ride3.cab_group.first()
        self.assertNotEqual(group2, group1)
        self.assertEqual(group2.cab, self.cab2)

    def test_cancel_ride(self):
        print("\nRunning test_cancel_ride...")
        # Create a ride
        data = {
            "source": "Airport", "destination": "Downtown",
            "source_lat": 12.0, "source_lng": 77.0,
            "dest_lat": 13.0, "dest_lng": 78.0,
            "luggage_count": 1
        }
        response = self.client.post(reverse('request-ride'), data)
        ride_id = response.data['id']
        
        # Cancel it
        response = self.client.post(reverse('cancel-ride', kwargs={'pk': ride_id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        ride = RideRequest.objects.get(id=ride_id)
        self.assertEqual(ride.status, 'CANCELLED')
        # Check it's removed from group (if logic was implemented)
        # Note: logic loops over ride.cab_group.all() and removes.
        # RideRequest <-> CabGroup is ManyToMany, so we check using ride.cab_group.count() 
        # or actually logic was: group.ride_requests.remove(ride)
        
        # If it was matched, it was in a group.
        # Let's check if it is still in any collecting group (shouldn't be)
        # But wait, if it was the only one, maybe group matches but is empty?
        # My logic removes it from ride_requests.
        for group in CabGroup.objects.all():
            self.assertFalse(group.ride_requests.filter(id=ride_id).exists())
