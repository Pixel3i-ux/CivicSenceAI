from django.conf import settings
from django.db import models


class Incident(models.Model):
    class Category(models.TextChoices):
        ROAD = "Road", "Road"
        WATER = "Water", "Water"
        ELECTRICITY = "Electricity", "Electricity"
        SANITATION = "Sanitation", "Sanitation"
        OTHER = "Other", "Other"

    class Priority(models.TextChoices):
        CRITICAL = "Critical", "Critical"
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    class Status(models.TextChoices):
        REPORTED = "Reported", "Reported"
        VERIFIED = "Verified", "Verified"
        RESOURCES_ASSIGNED = "Resources Assigned", "Resources Assigned"
        IN_PROGRESS = "Work in Progress", "Work in Progress"
        COMPLETED = "Completed", "Completed"
        FALSE_REPORT = "False Report", "False Report"

    ticket_id = models.CharField(max_length=20, unique=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    sub_issue = models.CharField(max_length=80)
    description = models.TextField()
    location_address = models.TextField(blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    photo_url = models.URLField(max_length=1000, blank=True)
    video_url = models.URLField(max_length=1000, blank=True)
    completion_photo_url = models.URLField(max_length=1000, blank=True)
    assigned_resources = models.ManyToManyField("Resource", blank=True, related_name="incidents")
    priority = models.CharField(max_length=10, choices=Priority.choices)
    estimated_completion = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.REPORTED)
    citizen_name = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.ticket_id


class StaffProfile(models.Model):
    class Department(models.TextChoices):
        ELECTRICITY = "Electricity", "Electricity"
        WATER = "Water", "Water"
        ROADS = "Roads", "Roads"
        SANITATION = "Sanitation", "Sanitation"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    department = models.CharField(
        max_length=20,
        choices=Department.choices,
        blank=True,
    )
    is_super_admin = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("department",),
                condition=~models.Q(department="") & models.Q(is_super_admin=False),
                name="unique_staff_department",
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.department}"


class Resource(models.Model):
    class ResourceType(models.TextChoices):
        CREW = "Crew", "Crew"
        VEHICLE = "Vehicle", "Vehicle"

    name = models.CharField(max_length=120)
    department = models.CharField(max_length=20)
    resource_type = models.CharField(max_length=20, choices=ResourceType.choices)
    available = models.BooleanField(default=True)

    def __str__(self):
        return self.name
