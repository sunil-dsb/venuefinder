from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Venue, Shortlist, SearchJob


class VenueSerializer(serializers.ModelSerializer):
    is_shortlisted = serializers.SerializerMethodField()

    class Meta:
        model = Venue
        fields = [
            "id", "name", "city", "capacity", "price_per_day",
            "description", "amenities", "created_at", "is_shortlisted",
        ]

    def get_is_shortlisted(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.shortlisted_by.filter(user=request.user).exists()
        return False


class ShortlistSerializer(serializers.ModelSerializer):
    venue = VenueSerializer(read_only=True)

    class Meta:
        model = Shortlist
        fields = ["id", "venue", "created_at"]


class SearchJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchJob
        fields = ["id", "status", "results", "error", "created_at", "updated_at"]


class AISearchRequestSerializer(serializers.Serializer):
    """
    Validates the incoming payload for POST /venues/search/.

    Owns all input rules that were previously scattered as manual
    conditional checks inside AISearchView.post():
      - query: required, non-empty, max 500 chars
      - min_capacity / max_capacity: optional positive integers
      - max_price: optional positive number
      - city: optional string, normalised to the "cities" array format
        expected by parse_query_filters / run_ai_search
    """

    query = serializers.CharField(
        max_length=500,
        error_messages={
            "blank": "Search query cannot be empty.",
            "max_length": "Query too long. Maximum 500 characters.",
        },
    )
    min_capacity = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        error_messages={"min_value": "Min capacity must be a positive whole number."},
    )
    max_capacity = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        error_messages={"min_value": "Max capacity must be a positive whole number."},
    )
    max_price = serializers.FloatField(
        required=False,
        allow_null=True,
        min_value=0.01,
        error_messages={"min_value": "Max price must be a positive number."},
    )
    city = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        min_cap = attrs.get("min_capacity")
        max_cap = attrs.get("max_capacity")
        if min_cap is not None and max_cap is not None and min_cap > max_cap:
            raise serializers.ValidationError(
                {"min_capacity": "Min capacity cannot be greater than max capacity."}
            )
        return attrs

    def to_filters(self) -> dict:
        """
        Build the filters dict expected by parse_query_filters / run_ai_search
        from the validated data. Call only after is_valid() has returned True.
        """
        data = self.validated_data
        filters: dict = {}
        for field in ("min_capacity", "max_capacity", "max_price"):
            val = data.get(field)
            if val is not None:
                filters[field] = val
        city = data.get("city", "").strip()
        if city:
            filters["cities"] = [city]
        return filters


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
