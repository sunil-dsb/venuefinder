from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
import uuid

from .models import Venue, Shortlist, SearchJob


def make_venue(**kwargs):
    defaults = dict(
        name="Test Venue",
        city="London",
        capacity=100,
        price_per_day="1000.00",
        description="A test venue.",
        amenities=["wifi", "av"],
    )
    defaults.update(kwargs)
    return Venue.objects.create(**defaults)


def make_user(username="testuser", password="testpass123"):
    return User.objects.create_user(username=username, password=password)


class VenueListFilterTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        make_venue(name="London Large", city="London", capacity=200, price_per_day="2000.00")
        make_venue(name="London Small", city="London", capacity=30, price_per_day="500.00")
        make_venue(name="Manchester Venue", city="Manchester", capacity=80, price_per_day="1200.00")

    def test_list_all_venues(self):
        r = self.client.get("/api/venues/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 3)

    def test_filter_by_city(self):
        r = self.client.get("/api/venues/", {"city": "London"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 2)

    def test_filter_by_city_case_insensitive(self):
        r = self.client.get("/api/venues/", {"city": "london"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 2)

    def test_filter_by_min_capacity(self):
        r = self.client.get("/api/venues/", {"min_capacity": 100})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 1)

    def test_filter_by_max_price(self):
        r = self.client.get("/api/venues/", {"max_price": 1000})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 1)

    def test_combined_filters(self):
        r = self.client.get("/api/venues/", {"city": "London", "max_price": 600})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 1)
        self.assertEqual(r.data["results"][0]["name"], "London Small")


class ShortlistTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_user()
        self.venue = make_venue()

        r = self.client.post("/api/token/", {"username": "testuser", "password": "testpass123"})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    def test_shortlist_venue(self):
        r = self.client.post(f"/api/venues/{self.venue.id}/shortlist/")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Shortlist.objects.filter(user=self.user, venue=self.venue).exists())

    def test_shortlist_idempotent(self):
        self.client.post(f"/api/venues/{self.venue.id}/shortlist/")
        r = self.client.post(f"/api/venues/{self.venue.id}/shortlist/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Shortlist.objects.filter(user=self.user, venue=self.venue).count(), 1)

    def test_remove_shortlist(self):
        Shortlist.objects.create(user=self.user, venue=self.venue)
        r = self.client.delete(f"/api/venues/{self.venue.id}/shortlist/")
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Shortlist.objects.filter(user=self.user, venue=self.venue).exists())

    def test_remove_non_shortlisted_returns_404(self):
        r = self.client.delete(f"/api/venues/{self.venue.id}/shortlist/")
        self.assertEqual(r.status_code, 404)

    def test_shortlist_requires_auth(self):
        self.client.credentials()
        r = self.client.post(f"/api/venues/{self.venue.id}/shortlist/")
        self.assertEqual(r.status_code, 401)

    def test_get_shortlist(self):
        Shortlist.objects.create(user=self.user, venue=self.venue)
        r = self.client.get("/api/shortlist/")
        self.assertEqual(r.status_code, 200)
        items = r.data.get("results", r.data)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["venue"]["id"], self.venue.id)

    def test_shortlist_is_user_scoped(self):
        other = make_user(username="other", password="pass12345")
        Shortlist.objects.create(user=other, venue=self.venue)
        r = self.client.get("/api/shortlist/")
        items = r.data.get("results", r.data)
        self.assertEqual(len(items), 0)


class RegisterTest(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_new_user(self):
        r = self.client.post(
            "/api/register/",
            {"username": "newuser", "password": "secure123", "email": "new@example.com"},
        )
        self.assertEqual(r.status_code, 201)
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_register_duplicate_username(self):
        make_user(username="existing")
        r = self.client.post(
            "/api/register/", {"username": "existing", "password": "secure123"}
        )
        self.assertEqual(r.status_code, 400)

    def test_register_short_password(self):
        r = self.client.post(
            "/api/register/", {"username": "newuser2", "password": "ab"}
        )
        self.assertEqual(r.status_code, 400)


class AISearchTest(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_post_without_query_returns_400(self):
        r = self.client.post("/api/venues/search/", {})
        self.assertEqual(r.status_code, 400)

    @patch("venues.views.run_ai_search")
    def test_post_with_query_creates_job(self, mock_task):
        mock_task.delay = MagicMock()
        r = self.client.post("/api/venues/search/", {"query": "London venue for 50 people"})
        self.assertEqual(r.status_code, 202)
        self.assertIn("job_id", r.data)
        job_id = r.data["job_id"]
        self.assertTrue(SearchJob.objects.filter(id=job_id).exists())

    def test_get_nonexistent_job_returns_404(self):
        r = self.client.get(f"/api/venues/search/{uuid.uuid4()}/")
        self.assertEqual(r.status_code, 404)

    @patch("venues.views.run_ai_search")
    def test_poll_pending_job(self, mock_task):
        mock_task.delay = MagicMock()
        post = self.client.post("/api/venues/search/", {"query": "test"})
        job_id = post.data["job_id"]

        r = self.client.get(f"/api/venues/search/{job_id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["status"], "pending")
