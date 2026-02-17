from django.db import models
from django.contrib.auth.models import User

class Cab(models.Model):
    driver_name = models.CharField(max_length=100)
    license_number = models.CharField(max_length=20, unique=True)
    capacity = models.IntegerField(default=4)
    item_capacity = models.IntegerField(default=4, help_text="Number of luggage items capacity") # Added specific luggage capacity
    status = models.CharField(max_length=20, choices=[('AVAILABLE', 'Available'), ('BUSY', 'Busy')], default='AVAILABLE')

    def __str__(self):
        return f"{self.driver_name} - {self.license_number}"

class RideRequest(models.Model):
    passenger = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True) # Allow null for now for easier testing via API without auth setup
    source = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    luggage_count = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=[('PENDING', 'Pending'), ('WAITING', 'Waiting for Pool'), ('MATCHED', 'Matched'), ('CANCELLED', 'Cancelled'), ('COMPLETED', 'Completed')], default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Coordinates for distance calculation
    source_lat = models.FloatField(default=0.0)
    source_lng = models.FloatField(default=0.0)
    dest_lat = models.FloatField(default=0.0)
    dest_lng = models.FloatField(default=0.0)
    
    fare = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"Request {self.id} - {self.destination}"

class CabGroup(models.Model):
    cab = models.ForeignKey(Cab, on_delete=models.CASCADE, related_name='groups')
    ride_requests = models.ManyToManyField(RideRequest, related_name='cab_group')
    status = models.CharField(max_length=20, choices=[('COLLECTING', 'Collecting'), ('TRAVELING', 'Traveling'), ('COMPLETED', 'Completed')], default='COLLECTING')
    created_at = models.DateTimeField(auto_now_add=True)
    total_deviation = models.FloatField(default=0.0)

    def __str__(self):
        return f"Group {self.id} - {self.cab.driver_name}"

    @property
    def total_luggage(self):
        return sum(req.luggage_count for req in self.ride_requests.all())
