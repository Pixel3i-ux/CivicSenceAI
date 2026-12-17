from django.contrib import admin

from .models import Incident, Resource, StaffProfile


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("ticket_id", "category", "priority", "status", "created_at")
    list_filter = ("category", "priority", "status")


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "is_super_admin")


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "resource_type", "available")
