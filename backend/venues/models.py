import uuid
from django.db import models
from django.contrib.auth.models import User
from pgvector.django import VectorField


class Venue(models.Model):
    name = models.CharField(max_length=255)
    city = models.CharField(max_length=100, db_index=True)
    capacity = models.PositiveIntegerField(db_index=True)
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2, db_index=True)
    description = models.TextField()
    amenities = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    embedding = VectorField(dimensions=1536, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["city", "capacity"]),
            models.Index(fields=["price_per_day"]),
        ]

    def embedding_text(self):
        """Text used for embedding: name + city + amenities + description."""
        amenities_str = ", ".join(self.amenities)
        return (
            f"{self.name}. Located in {self.city}. "
            f"Capacity: {self.capacity}. Price: ${self.price_per_day}/day. "
            f"Amenities: {amenities_str}. {self.description}"
        )

    def __str__(self):
        return f"{self.name} ({self.city})"


class Shortlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="shortlist")
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name="shortlisted_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "venue")
        indexes = [
            models.Index(fields=["user", "created_at"]),
        ]

    def __str__(self):
        return f"{self.user.username} → {self.venue.name}"


class SearchJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETE = "complete", "Complete"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query = models.TextField()
    filters = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    results = models.JSONField(null=True, blank=True)
    error = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"SearchJob {self.id} [{self.status}]"
