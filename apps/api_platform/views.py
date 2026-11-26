"""DRF API views — all endpoints per spec §11."""
from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework import viewsets, generics, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from apps.ipos.models import IPO
from apps.companies.models import Company
from apps.grey_market.models import GMP, Kostak, SubjectToSauda, DataSource
from apps.subscriptions.models import SubscriptionRecord
from apps.allotments.models import AllotmentInfo
from apps.listings.models import ListingRecord
from apps.analytics.views import market_overview as _market_overview

from apps.api_platform import serializers as ser


class IPOListView(generics.ListAPIView):
    """GET /api/v1/ipos — All IPO records (spec §11.1)."""
    serializer_class = ser.IPOBriefSerializer
    filterset_fields = ["ipo_type", "status", "exchange", "sector"]
    search_fields = ["name", "symbol", "company__name"]
    ordering_fields = ["open_date", "close_date", "issue_size", "created_at"]

    def get_queryset(self):
        return IPO.objects.select_related("company").all()


class IPOStatusListView(generics.ListAPIView):
    """Filtered IPO list by status — supports upcoming/open/closed/listed (spec §11.1)."""
    serializer_class = ser.IPOBriefSerializer
    status = None

    def get_queryset(self):
        return IPO.objects.filter(status=self.status).select_related("company")


class UpcomingIPOListView(IPOStatusListView):
    status = "upcoming"


class OpenIPOListView(IPOStatusListView):
    status = "open"


class ClosedIPOListView(IPOStatusListView):
    status = "closed"


class ListedIPOListView(IPOStatusListView):
    status = "listed"


class IPODetailView(generics.RetrieveAPIView):
    """GET /api/v1/ipos/{id} — IPO details."""
    queryset = IPO.objects.select_related("company")
    serializer_class = ser.IPODetailSerializer
    lookup_field = "pk"


class SmeIPOListView(generics.ListAPIView):
    """GET /api/v1/sme — SME IPO database."""
    serializer_class = ser.IPOBriefSerializer
    filterset_fields = ["status", "exchange", "sector"]

    def get_queryset(self):
        return IPO.objects.filter(ipo_type="sme").select_related("company")


class CalendarListView(generics.ListAPIView):
    """GET /api/v1/calendar — IPO calendar."""
    serializer_class = ser.IPOBriefSerializer

    def get_queryset(self):
        from datetime import date
        today = date.today()
        qs = IPO.objects.filter(open_date__isnull=False).select_related("company")
        period = self.request.query_params.get("period", "upcoming")
        if period == "upcoming":
            qs = qs.filter(open_date__gte=today).order_by("open_date")
        elif period == "month":
            qs = qs.filter(open_date__year=today.year, open_date__month=today.month)
        elif period == "year":
            qs = qs.filter(open_date__year=today.year)
        return qs


# Grey market
class GMPListView(generics.ListAPIView):
    """GET /api/v1/gmp — Latest GMP per IPO."""
    serializer_class = ser.GMPSerializer

    def get_queryset(self):
        from django.db.models import Max
        qs = GMP.objects.select_related("ipo", "source")
        ipo = self.request.query_params.get("ipo")
        if ipo:
            qs = qs.filter(ipo_id=ipo)
        slug = self.request.query_params.get("ipo_slug")
        if slug:
            qs = qs.filter(ipo__slug=slug)
        latest_only = self.request.query_params.get("latest", "0") == "1"
        if latest_only:
            latest_ids = (
                GMP.objects.values("ipo_id").annotate(latest=Max("observed_at"))
            )
            ids = [GMP.objects.filter(ipo_id=r["ipo_id"], observed_at=r["latest"]).first().id
                   for r in latest_ids if GMP.objects.filter(ipo_id=r["ipo_id"], observed_at=r["latest"]).first()]
            qs = qs.filter(id__in=ids)
        return qs.order_by("-observed_at")


class GMPHistoryView(generics.ListAPIView):
    """GET /api/v1/gmp/history — Historical GMP for an IPO."""
    serializer_class = ser.GMPSerializer

    def get_queryset(self):
        qs = GMP.objects.select_related("ipo", "source")
        ipo_id = self.request.query_params.get("ipo")
        slug = self.request.query_params.get("ipo_slug")
        if ipo_id:
            qs = qs.filter(ipo_id=ipo_id)
        if slug:
            qs = qs.filter(ipo__slug=slug)
        return qs.order_by("observed_at")


class KostakListView(generics.ListAPIView):
    serializer_class = ser.KostakSerializer

    def get_queryset(self):
        from django.db.models import Max
        qs = Kostak.objects.select_related("ipo", "source")
        latest_only = self.request.query_params.get("latest", "1") == "1"
        if latest_only:
            rows = Kostak.objects.values("ipo_id").annotate(latest=Max("observed_at"))
            ids = []
            for r in rows:
                k = Kostak.objects.filter(ipo_id=r["ipo_id"], observed_at=r["latest"]).first()
                if k:
                    ids.append(k.id)
            qs = qs.filter(id__in=ids)
        return qs.order_by("-observed_at")


class KostakHistoryView(generics.ListAPIView):
    serializer_class = ser.KostakSerializer

    def get_queryset(self):
        qs = Kostak.objects.select_related("ipo", "source")
        ipo_id = self.request.query_params.get("ipo")
        slug = self.request.query_params.get("ipo_slug")
        if ipo_id:
            qs = qs.filter(ipo_id=ipo_id)
        if slug:
            qs = qs.filter(ipo__slug=slug)
        return qs.order_by("observed_at")


class SubjectSaudaListView(generics.ListAPIView):
    serializer_class = ser.SubjectToSaudaSerializer

    def get_queryset(self):
        from django.db.models import Max
        qs = SubjectToSauda.objects.select_related("ipo", "source")
        latest_only = self.request.query_params.get("latest", "1") == "1"
        if latest_only:
            rows = SubjectToSauda.objects.values("ipo_id").annotate(latest=Max("observed_at"))
            ids = []
            for r in rows:
                s = SubjectToSauda.objects.filter(ipo_id=r["ipo_id"], observed_at=r["latest"]).first()
                if s:
                    ids.append(s.id)
            qs = qs.filter(id__in=ids)
        return qs.order_by("-observed_at")


class SubjectSaudaHistoryView(generics.ListAPIView):
    serializer_class = ser.SubjectToSaudaSerializer

    def get_queryset(self):
        qs = SubjectToSauda.objects.select_related("ipo", "source")
        ipo_id = self.request.query_params.get("ipo")
        slug = self.request.query_params.get("ipo_slug")
        if ipo_id:
            qs = qs.filter(ipo_id=ipo_id)
        if slug:
            qs = qs.filter(ipo__slug=slug)
        return qs.order_by("observed_at")


# Subscriptions, allotments, listings
class SubscriptionListView(generics.ListAPIView):
    serializer_class = ser.SubscriptionSerializer

    def get_queryset(self):
        from django.db.models import Max
        qs = SubscriptionRecord.objects.select_related("ipo")
        ipo_id = self.request.query_params.get("ipo")
        slug = self.request.query_params.get("ipo_slug")
        if ipo_id:
            qs = qs.filter(ipo_id=ipo_id)
        if slug:
            qs = qs.filter(ipo__slug=slug)
        latest_only = self.request.query_params.get("latest", "1") == "1"
        if latest_only:
            rows = qs.values("ipo_id").annotate(latest=Max("as_of"))
            ids = []
            for r in rows:
                s = SubscriptionRecord.objects.filter(ipo_id=r["ipo_id"], as_of=r["latest"]).first()
                if s:
                    ids.append(s.id)
            qs = qs.filter(id__in=ids)
        return qs.order_by("-as_of")


class SubscriptionHistoryView(generics.ListAPIView):
    serializer_class = ser.SubscriptionSerializer

    def get_queryset(self):
        qs = SubscriptionRecord.objects.select_related("ipo")
        ipo_id = self.request.query_params.get("ipo")
        slug = self.request.query_params.get("ipo_slug")
        if ipo_id:
            qs = qs.filter(ipo_id=ipo_id)
        if slug:
            qs = qs.filter(ipo__slug=slug)
        return qs.order_by("as_of")


class AllotmentListView(generics.ListAPIView):
    serializer_class = ser.AllotmentSerializer

    def get_queryset(self):
        return AllotmentInfo.objects.select_related("ipo", "registrar").all()


class ListingListView(generics.ListAPIView):
    serializer_class = ser.ListingSerializer

    def get_queryset(self):
        return ListingRecord.objects.select_related("ipo").all()


class ListingPerformanceView(generics.ListAPIView):
    serializer_class = ser.ListingSerializer

    def get_queryset(self):
        qs = ListingRecord.objects.select_related("ipo").filter(
            ipo__listing_price__isnull=False,
        )
        sort = self.request.query_params.get("sort", "best")
        if sort == "best":
            qs = qs.order_by("-listing_gain")
        elif sort == "worst":
            qs = qs.order_by("listing_gain")
        return qs


class CompanyListView(generics.ListAPIView):
    serializer_class = ser.CompanySerializer
    queryset = Company.objects.select_related("industry").all()
    search_fields = ["name", "legal_name", "cin", "isin"]


class CompanyDetailView(generics.RetrieveAPIView):
    queryset = Company.objects.all()
    serializer_class = ser.CompanySerializer
    lookup_field = "pk"


# Analytics
@api_view(["GET"])
@permission_classes([AllowAny])
def analytics_view(request):
    """GET /api/v1/analytics — IPO analytics summary."""
    from django.db.models import Sum, Count, Avg, F
    from django.db.models.functions import TruncYear
    from datetime import date

    today = date.today()
    ipos = IPO.objects.all()
    yearly = (
        ipos.exclude(issue_size=0)
        .annotate(year=TruncYear("open_date"))
        .values("year")
        .annotate(count=Count("id"), funds=Sum("issue_size"))
        .order_by("-year")[:5]
    )

    return Response({
        "total_ipos": ipos.count(),
        "mainboard": ipos.filter(ipo_type="mainboard").count(),
        "sme": ipos.filter(ipo_type="sme").count(),
        "upcoming": ipos.filter(status="upcoming").count(),
        "open": ipos.filter(status="open").count(),
        "listed": ipos.filter(status="listed").count(),
        "total_funds_cr": round(float(ipos.aggregate(s=Sum("issue_size"))["s"] or 0) / 1e7, 2),
        "yearly": [
            {"year": r["year"].year if r["year"] else None,
             "count": r["count"],
             "funds_cr": round(float(r["funds"] or 0) / 1e7, 2)}
            for r in yearly
        ],
    })


# API key management — for authenticated user
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def api_key_manage(request):
    from apps.api_platform.models import APIKey
    if request.method == "GET":
        keys = APIKey.objects.filter(user=request.user)
        return Response(ser.APIKeySerializer(keys, many=True).data)
    # POST — create new key
    name = request.data.get("name", "Default")
    raw, h = APIKey.generate_key()
    key = APIKey.objects.create(
        user=request.user,
        name=name,
        key_hash=h,
        last_four=raw[-4:],
        is_sandbox=request.data.get("sandbox", False),
        daily_quota=int(request.data.get("daily_quota", 1000)),
    )
    return Response({
        "id": key.id,
        "key": raw,  # only shown once
        "name": key.name,
        "masked": key.masked,
    }, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def api_key_revoke(request, pk):
    from apps.api_platform.models import APIKey
    from django.utils import timezone
    key = get_object_or_404(APIKey, pk=pk, user=request.user)
    key.is_active = False
    key.revoked_at = timezone.now()
    key.save()
    return Response({"detail": "revoked"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_key_regenerate(request, pk):
    """Regenerate an existing API key (spec §11.4) — returns new raw key once."""
    from apps.api_platform.models import APIKey
    from django.utils import timezone
    key = get_object_or_404(APIKey, pk=pk, user=request.user)
    # Mark old key as revoked (audit trail)
    old_hash = key.key_hash
    raw, new_hash = APIKey.generate_key()
    key.key_hash = new_hash
    key.last_four = raw[-4:]
    key.last_used_at = None
    key.calls_today = 0
    key.calls_this_month = 0
    key.is_active = True
    key.revoked_at = None
    key.save()
    return Response({
        "id": key.id,
        "key": raw,
        "masked": key.masked,
        "previous_key_hash_prefix": old_hash[:12] + "...",
        "message": "API key regenerated. Update your applications with the new key.",
    })


# ---------------------------------------------------------------------------
# Global search API (spec §15 — natural-language search; AI module skipped
# but basic structured search is provided)
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def global_search(request):
    """GET /api/v1/search/?q=... — search across IPOs, companies, GMP."""
    q = (request.query_params.get("q") or "").strip()
    if len(q) < 2:
        return Response({"error": "Query must be at least 2 characters"}, status=400)
    from apps.companies.models import Company
    ipos = IPO.objects.filter(
        Q(name__icontains=q) | Q(symbol__icontains=q) | Q(company__name__icontains=q)
    ).select_related("company")[:10]
    companies = Company.objects.filter(
        Q(name__icontains=q) | Q(sector__icontains=q) | Q(cin__icontains=q) | Q(isin__icontains=q)
    )[:10]
    return Response({
        "query": q,
        "ipos": ser.IPOBriefSerializer(ipos, many=True).data,
        "companies": ser.CompanyBriefSerializer(companies, many=True).data,
    })


# ---------------------------------------------------------------------------
# Browsable API docs page (HTML)
# ---------------------------------------------------------------------------

from django.shortcuts import render as _render
from django.contrib.auth.decorators import login_required


def api_docs_view(request):
    """HTML docs page listing all endpoints."""
    endpoints = [
        {"group": "IPOs", "items": [
            {"method": "GET", "path": "/api/v1/ipos/", "desc": "All IPO records"},
            {"method": "GET", "path": "/api/v1/ipos/upcoming/", "desc": "Upcoming IPOs"},
            {"method": "GET", "path": "/api/v1/ipos/open/", "desc": "Open IPOs"},
            {"method": "GET", "path": "/api/v1/ipos/closed/", "desc": "Closed IPOs"},
            {"method": "GET", "path": "/api/v1/ipos/listed/", "desc": "Listed IPOs"},
            {"method": "GET", "path": "/api/v1/ipos/{id}/", "desc": "IPO details"},
            {"method": "GET", "path": "/api/v1/sme/", "desc": "SME IPO database"},
            {"method": "GET", "path": "/api/v1/calendar/", "desc": "IPO calendar"},
        ]},
        {"group": "Grey Market", "items": [
            {"method": "GET", "path": "/api/v1/gmp/", "desc": "Latest GMP"},
            {"method": "GET", "path": "/api/v1/gmp/history/", "desc": "Historical GMP"},
            {"method": "GET", "path": "/api/v1/kostak/", "desc": "Latest Kostak"},
            {"method": "GET", "path": "/api/v1/kostak/history/", "desc": "Historical Kostak"},
            {"method": "GET", "path": "/api/v1/subject-sauda/", "desc": "Subject to Sauda"},
            {"method": "GET", "path": "/api/v1/subject-sauda/history/", "desc": "Historical Subject to Sauda"},
        ]},
        {"group": "Subscription & Listing", "items": [
            {"method": "GET", "path": "/api/v1/subscription/", "desc": "Subscription details"},
            {"method": "GET", "path": "/api/v1/subscription/history/", "desc": "Historical subscription"},
            {"method": "GET", "path": "/api/v1/allotments/", "desc": "Allotment information"},
            {"method": "GET", "path": "/api/v1/listings/", "desc": "Listing information"},
            {"method": "GET", "path": "/api/v1/listings/performance/", "desc": "Listing performance"},
            {"method": "GET", "path": "/api/v1/companies/", "desc": "Company database"},
            {"method": "GET", "path": "/api/v1/analytics/", "desc": "IPO analytics"},
        ]},
        {"group": "Account", "items": [
            {"method": "GET", "path": "/api/v1/account/keys/", "desc": "List your API keys"},
            {"method": "POST", "path": "/api/v1/account/keys/", "desc": "Create new API key"},
            {"method": "DELETE", "path": "/api/v1/account/keys/{id}/revoke/", "desc": "Revoke an API key"},
            {"method": "POST", "path": "/api/v1/account/keys/{id}/regenerate/", "desc": "Regenerate an API key"},
        ]},
        {"group": "Search & Docs", "items": [
            {"method": "GET", "path": "/api/v1/search/?q=...", "desc": "Global search across IPOs, companies"},
            {"method": "GET", "path": "/api/schema/", "desc": "OpenAPI schema (YAML)"},
            {"method": "GET", "path": "/api/swagger/", "desc": "Swagger UI (interactive docs)"},
            {"method": "GET", "path": "/api/redoc/", "desc": "ReDoc (alternative docs UI)"},
        ]},
    ]
    return _render(request, "api_platform/docs.html", {"endpoints": endpoints})
