import logging
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from django_filters import rest_framework as filters

from .models import Venue, Shortlist, SearchJob
from .serializers import (
    VenueSerializer,
    ShortlistSerializer,
    SearchJobSerializer,
    UserRegistrationSerializer,
    AISearchRequestSerializer,
)
from .tasks import run_ai_search, send_shortlist_summary

logger = logging.getLogger(__name__)


class VenueFilter(filters.FilterSet):
    city = filters.CharFilter(field_name="city", lookup_expr="iexact")
    min_capacity = filters.NumberFilter(field_name="capacity", lookup_expr="gte")
    max_capacity = filters.NumberFilter(field_name="capacity", lookup_expr="lte")
    max_price = filters.NumberFilter(field_name="price_per_day", lookup_expr="lte")

    class Meta:
        model = Venue
        fields = ["city", "min_capacity", "max_capacity", "max_price"]


class VenueViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Venue.objects.all().order_by("id")
    serializer_class = VenueSerializer
    filterset_class = VenueFilter

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def shortlist(self, request, pk=None):
        """
        Adds a venue to the authenticated user's shortlist.
        Triggers an async shortlist summary task if the user reaches exactly 3 shortlisted venues.
        """
        venue = self.get_object()
        obj, created = Shortlist.objects.get_or_create(user=request.user, venue=venue)

        if not created:
            return Response({"detail": "Already shortlisted."}, status=status.HTTP_200_OK)

        shortlist_count = Shortlist.objects.filter(user=request.user).count()
        if shortlist_count >= 3:
            send_shortlist_summary.delay(request.user.id)

        return Response(ShortlistSerializer(obj).data, status=status.HTTP_201_CREATED)

    @shortlist.mapping.delete
    def remove_shortlist(self, request, pk=None):
        venue = self.get_object()
        deleted, _ = Shortlist.objects.filter(user=request.user, venue=venue).delete()
        if not deleted:
            return Response({"detail": "Not in shortlist."}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ShortlistView(generics.ListAPIView):
    serializer_class = ShortlistSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Shortlist.objects.filter(user=self.request.user)
            .select_related("venue")
            .order_by("-created_at")
        )


class AISearchView(APIView):
    def post(self, request):
        """
        Initiates an async AI venue search job.
        Validates the natural-language query and any strict UI-provided numerical filters.
        Returns a 202 Accepted with a job_id for the client to poll.
        """
        serializer = AISearchRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        query = serializer.validated_data["query"]
        filters = serializer.to_filters()

        job = SearchJob.objects.create(query=query, filters=filters)
        run_ai_search.delay(str(job.id))

        return Response({"job_id": str(job.id)}, status=status.HTTP_202_ACCEPTED)


class AISearchResultView(APIView):
    def get(self, request, job_id):
        job = get_object_or_404(SearchJob, id=job_id)
        return Response(SearchJobSerializer(job).data)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]
