from django.contrib import admin
from .models import Venue, Shortlist, SearchJob

@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'capacity', 'price_per_day', 'created_at')
    list_filter = ('city',)
    search_fields = ('name', 'city', 'description')
    readonly_fields = ('embedding',)

@admin.register(Shortlist)
class ShortlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'venue', 'created_at')
    list_filter = ('user', 'venue')
    search_fields = ('user__username', 'venue__name')

@admin.register(SearchJob)
class SearchJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'status', 'created_at', 'updated_at')
    list_filter = ('status',)
    search_fields = ('id', 'query')
    readonly_fields = ('id', 'created_at', 'updated_at')
