"""API URL routing — all spec §11 endpoints."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.api_platform import views as v

urlpatterns = [
    # IPOs
    path("ipos/", v.IPOListView.as_view(), name="api-ipo-list"),
    path("ipos/upcoming/", v.UpcomingIPOListView.as_view(), name="api-ipo-upcoming"),
    path("ipos/open/", v.OpenIPOListView.as_view(), name="api-ipo-open"),
    path("ipos/closed/", v.ClosedIPOListView.as_view(), name="api-ipo-closed"),
    path("ipos/listed/", v.ListedIPOListView.as_view(), name="api-ipo-listed"),
    path("ipos/<int:pk>/", v.IPODetailView.as_view(), name="api-ipo-detail"),
    path("sme/", v.SmeIPOListView.as_view(), name="api-sme-list"),
    path("calendar/", v.CalendarListView.as_view(), name="api-calendar"),

    # Grey market
    path("gmp/", v.GMPListView.as_view(), name="api-gmp-list"),
    path("gmp/history/", v.GMPHistoryView.as_view(), name="api-gmp-history"),
    path("kostak/", v.KostakListView.as_view(), name="api-kostak-list"),
    path("kostak/history/", v.KostakHistoryView.as_view(), name="api-kostak-history"),
    path("subject-sauda/", v.SubjectSaudaListView.as_view(), name="api-sts-list"),
    path("subject-sauda/history/", v.SubjectSaudaHistoryView.as_view(), name="api-sts-history"),

    # Subscription, allotments, listings
    path("subscription/", v.SubscriptionListView.as_view(), name="api-subscription-list"),
    path("subscription/history/", v.SubscriptionHistoryView.as_view(), name="api-subscription-history"),
    path("allotments/", v.AllotmentListView.as_view(), name="api-allotment-list"),
    path("listings/", v.ListingListView.as_view(), name="api-listing-list"),
    path("listings/performance/", v.ListingPerformanceView.as_view(), name="api-listing-performance"),

    # Companies & analytics
    path("companies/", v.CompanyListView.as_view(), name="api-company-list"),
    path("companies/<int:pk>/", v.CompanyDetailView.as_view(), name="api-company-detail"),
    path("analytics/", v.analytics_view, name="api-analytics"),

    # Account / API key management
    path("account/keys/", v.api_key_manage, name="api-key-list"),
    path("account/keys/<int:pk>/revoke/", v.api_key_revoke, name="api-key-revoke"),
    path("account/keys/<int:pk>/regenerate/", v.api_key_regenerate, name="api-key-regenerate"),

    # Global search
    path("search/", v.global_search, name="api-search"),
]
