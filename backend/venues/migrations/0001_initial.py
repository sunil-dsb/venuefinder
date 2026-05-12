import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Venue",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255)),
                ("city", models.CharField(db_index=True, max_length=100)),
                ("capacity", models.PositiveIntegerField(db_index=True)),
                ("price_per_day", models.DecimalField(db_index=True, decimal_places=2, max_digits=10)),
                ("description", models.TextField()),
                ("amenities", models.JSONField(default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["city", "capacity"], name="venues_venu_city_cap_idx"),
                    models.Index(fields=["price_per_day"], name="venues_venu_price_idx"),
                ],
            },
        ),
        migrations.CreateModel(
            name="SearchJob",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("query", models.TextField()),
                ("status", models.CharField(
                    choices=[("pending", "Pending"), ("complete", "Complete"), ("failed", "Failed")],
                    default="pending",
                    max_length=20,
                )),
                ("results", models.JSONField(blank=True, null=True)),
                ("error", models.TextField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="Shortlist",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="shortlist",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "venue",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="shortlisted_by",
                        to="venues.venue",
                    ),
                ),
            ],
            options={
                "unique_together": {("user", "venue")},
                "indexes": [
                    models.Index(fields=["user", "created_at"], name="venues_shor_user_created_idx"),
                ],
            },
        ),
    ]
