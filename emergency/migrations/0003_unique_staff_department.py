from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("emergency", "0002_incident_assigned_resources"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="staffprofile",
            constraint=models.UniqueConstraint(
                fields=("department",),
                condition=~models.Q(department="") & models.Q(is_super_admin=False),
                name="unique_staff_department",
            ),
        ),
    ]
