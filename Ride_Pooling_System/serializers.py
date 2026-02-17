from rest_framework import serializers
from .models import Cab, RideRequest, CabGroup

class CabSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cab
        fields = '__all__'

class RideRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = RideRequest
        fields = '__all__'
        read_only_fields = ('status', 'fare', 'created_at')

class CabGroupSerializer(serializers.ModelSerializer):
    cab = CabSerializer()
    ride_requests = RideRequestSerializer(many=True)
    
    class Meta:
        model = CabGroup
        fields = '__all__'
