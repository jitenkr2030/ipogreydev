"""DRF serializers for the IPOGrey API platform (spec §11)."""
from rest_framework import serializers

from apps.ipos.models import IPO, IPOEvent
from apps.companies.models import Company, Promoter, FinancialRecord, RiskFactor
from apps.grey_market.models import GMP, Kostak, SubjectToSauda, DataSource
from apps.subscriptions.models import SubscriptionRecord
from apps.allotments.models import AllotmentInfo, Registrar
from apps.listings.models import ListingRecord, PostListingPerformance


# ---------------------------------------------------------------------------
# Companies
# ---------------------------------------------------------------------------

class CompanyBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ("id", "name", "slug", "industry", "sector", "city", "exchange")


class FinancialRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialRecord
        fields = "__all__"


class PromoterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Promoter
        fields = "__all__"


class CompanySerializer(serializers.ModelSerializer):
    financials = FinancialRecordSerializer(many=True, read_only=True)
    promoters = PromoterSerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = "__all__"


# ---------------------------------------------------------------------------
# IPOs
# ---------------------------------------------------------------------------

class IPOBriefSerializer(serializers.ModelSerializer):
    company = CompanyBriefSerializer(read_only=True)
    price_band_display = serializers.CharField(read_only=True)
    issue_size_display = serializers.CharField(read_only=True)
    latest_gmp = serializers.SerializerMethodField()
    latest_subscription = serializers.SerializerMethodField()
    listing_gain_pct = serializers.FloatField(read_only=True)

    class Meta:
        model = IPO
        fields = (
            "id", "name", "slug", "symbol", "ipo_type", "status",
            "company", "price_band_low", "price_band_high",
            "price_band_display", "issue_size", "issue_size_display",
            "lot_size", "minimum_investment", "open_date", "close_date",
            "allotment_date", "listing_date", "exchange",
            "latest_gmp", "latest_subscription", "listing_gain_pct",
        )

    def get_latest_gmp(self, obj):
        gmp = obj.latest_gmp
        if not gmp:
            return None
        return {
            "value": float(gmp.value),
            "gmp_pct": gmp.gmp_pct,
            "observed_at": gmp.observed_at,
            "source": gmp.source_name or (gmp.source.name if gmp.source else None),
        }

    def get_latest_subscription(self, obj):
        s = obj.latest_subscription
        if not s:
            return None
        return {
            "overall": float(s.overall),
            "retail": float(s.retail),
            "qib": float(s.qib),
            "nii": float(s.nii),
            "as_of": s.as_of,
        }


class IPODetailSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    latest_gmp = serializers.SerializerMethodField()
    latest_kostak = serializers.SerializerMethodField()
    latest_subject_sauda = serializers.SerializerMethodField()
    latest_subscription = serializers.SerializerMethodField()
    indicative_listing_price = serializers.FloatField(read_only=True)
    listing_gain_pct = serializers.FloatField(read_only=True)
    price_band_display = serializers.CharField(read_only=True)

    class Meta:
        model = IPO
        fields = "__all__"

    def get_latest_gmp(self, obj):
        gmp = obj.latest_gmp
        return None if not gmp else {
            "value": float(gmp.value), "gmp_pct": gmp.gmp_pct,
            "observed_at": gmp.observed_at,
        }

    def get_latest_kostak(self, obj):
        k = obj.latest_kostak
        return None if not k else {
            "value": float(k.value), "observed_at": k.observed_at,
        }

    def get_latest_subject_sauda(self, obj):
        s = obj.latest_subject_sauda
        return None if not s else {
            "value": float(s.value), "observed_at": s.observed_at,
        }

    def get_latest_subscription(self, obj):
        s = obj.latest_subscription
        return None if not s else {
            "overall": float(s.overall), "retail": float(s.retail),
            "qib": float(s.qib), "nii": float(s.nii),
            "as_of": s.as_of,
        }


# ---------------------------------------------------------------------------
# Grey market
# ---------------------------------------------------------------------------

class GMPSerializer(serializers.ModelSerializer):
    ipo_name = serializers.CharField(source="ipo.name", read_only=True)
    ipo_slug = serializers.CharField(source="ipo.slug", read_only=True)
    gmp_pct = serializers.FloatField(read_only=True)

    class Meta:
        model = GMP
        fields = (
            "id", "ipo", "ipo_name", "ipo_slug", "value", "gmp_pct",
            "source", "source_name", "observed_at", "collected_at",
            "verification_status", "confidence",
        )


class KostakSerializer(serializers.ModelSerializer):
    ipo_name = serializers.CharField(source="ipo.name", read_only=True)
    ipo_slug = serializers.CharField(source="ipo.slug", read_only=True)

    class Meta:
        model = Kostak
        fields = (
            "id", "ipo", "ipo_name", "ipo_slug", "value",
            "source", "source_name", "observed_at",
            "verification_status", "confidence",
        )


class SubjectToSaudaSerializer(serializers.ModelSerializer):
    ipo_name = serializers.CharField(source="ipo.name", read_only=True)
    ipo_slug = serializers.CharField(source="ipo.slug", read_only=True)

    class Meta:
        model = SubjectToSauda
        fields = (
            "id", "ipo", "ipo_name", "ipo_slug", "value",
            "source", "source_name", "observed_at",
            "verification_status", "confidence",
        )


# ---------------------------------------------------------------------------
# Subscriptions, allotments, listings
# ---------------------------------------------------------------------------

class SubscriptionSerializer(serializers.ModelSerializer):
    ipo_name = serializers.CharField(source="ipo.name", read_only=True)
    ipo_slug = serializers.CharField(source="ipo.slug", read_only=True)

    class Meta:
        model = SubscriptionRecord
        fields = "__all__"


class AllotmentSerializer(serializers.ModelSerializer):
    ipo_name = serializers.CharField(source="ipo.name", read_only=True)
    ipo_slug = serializers.CharField(source="ipo.slug", read_only=True)
    registrar_name = serializers.CharField(source="registrar.name", read_only=True)

    class Meta:
        model = AllotmentInfo
        fields = "__all__"


class ListingSerializer(serializers.ModelSerializer):
    ipo_name = serializers.CharField(source="ipo.name", read_only=True)
    ipo_slug = serializers.CharField(source="ipo.slug", read_only=True)
    listing_gain_pct = serializers.SerializerMethodField()

    class Meta:
        model = ListingRecord
        fields = "__all__"

    def get_listing_gain_pct(self, obj):
        ipo = obj.ipo
        if not ipo.price_band_high or not obj.listing_price:
            return None
        return round(
            float((obj.listing_price - ipo.price_band_high) / ipo.price_band_high * 100),
            2,
        )


class DataSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataSource
        fields = "__all__"


# ---------------------------------------------------------------------------
# Developer API
# ---------------------------------------------------------------------------

class APIKeySerializer(serializers.ModelSerializer):
    masked = serializers.CharField(read_only=True)

    class Meta:
        model = __import__("apps.api_platform.models", fromlist=["APIKey"]).APIKey
        fields = ("id", "name", "masked", "is_active", "is_sandbox",
                  "daily_quota", "monthly_quota", "calls_today",
                  "calls_this_month", "total_calls", "last_used_at",
                  "created_at", "ip_whitelist")
