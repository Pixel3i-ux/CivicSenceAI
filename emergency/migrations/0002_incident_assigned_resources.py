from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("emergency", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="incident",
            name="assigned_resources",
            field=models.ManyToManyField(
                blank=True,
                related_name="incidents",
                to="emergency.resource",
            ),
        ),
    ]
