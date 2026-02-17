from django.contrib import admin
from .models import Cab, RideRequest, CabGroup

@admin.register(Cab)
class CabAdmin(admin.ModelAdmin):
    list_display = ('driver_name', 'license_number', 'capacity', 'status')
    list_filter = ('status',)

@admin.register(RideRequest)
class RideRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'passenger', 'source', 'destination', 'status', 'fare', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('source', 'destination')

@admin.register(CabGroup)
class CabGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'cab', 'status', 'created_at')
    list_filter = ('status',)
