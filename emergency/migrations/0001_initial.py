# Generated for the CivicFix Django rebuild
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Incident",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("ticket_id", models.CharField(max_length=20, unique=True)),
                ("category", models.CharField(choices=[("Road", "Road"), ("Water", "Water"), ("Electricity", "Electricity"), ("Sanitation", "Sanitation"), ("Other", "Other")], max_length=20)),
                ("sub_issue", models.CharField(max_length=80)),
                ("description", models.TextField()),
                ("location_address", models.TextField(blank=True)),
                ("latitude", models.FloatField(blank=True, null=True)),
                ("longitude", models.FloatField(blank=True, null=True)),
                ("photo_url", models.URLField(blank=True, max_length=1000)),
                ("video_url", models.URLField(blank=True, max_length=1000)),
                ("completion_photo_url", models.URLField(blank=True, max_length=1000)),
                ("priority", models.CharField(choices=[("Critical", "Critical"), ("High", "High"), ("Medium", "Medium"), ("Low", "Low")], max_length=10)),
                ("estimated_completion", models.DateTimeField(blank=True, null=True)),
                ("status", models.CharField(choices=[("Reported", "Reported"), ("Verified", "Verified"), ("Resources Assigned", "Resources Assigned"), ("Work in Progress", "Work in Progress"), ("Completed", "Completed"), ("False Report", "False Report")], default="Reported", max_length=30)),
                ("citizen_name", models.CharField(blank=True, max_length=80)),
                ("phone", models.CharField(blank=True, max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.CreateModel(
            name="Resource",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120)),
                ("department", models.CharField(max_length=20)),
                ("resource_type", models.CharField(choices=[("Crew", "Crew"), ("Vehicle", "Vehicle")], max_length=20)),
                ("available", models.BooleanField(default=True)),
            ],
        ),
        migrations.CreateModel(
            name="StaffProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("department", models.CharField(blank=True, choices=[("Electricity", "Electricity"), ("Water", "Water"), ("Roads", "Roads"), ("Sanitation", "Sanitation")], max_length=20)),
                ("is_super_admin", models.BooleanField(default=False)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
