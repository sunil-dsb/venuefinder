from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    VenueViewSet,
    ShortlistView,
    AISearchView,
    AISearchResultView,
    RegisterView,
)

router = DefaultRouter()
router.register(r"venues", VenueViewSet, basename="venue")

urlpatterns = [
    path("venues/search/", AISearchView.as_view(), name="ai-search"),
    path("venues/search/<uuid:job_id>/", AISearchResultView.as_view(), name="ai-search-result"),
    path("", include(router.urls)),
    path("shortlist/", ShortlistView.as_view(), name="shortlist"),
    path("register/", RegisterView.as_view(), name="register"),
]
