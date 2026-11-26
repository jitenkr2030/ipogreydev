"""
URL configuration for IPOGrey.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

import apps.core.views
from apps.core.views import home_view, dashboard_view

urlpatterns = [
    path("", home_view, name="home"),

    # Admin & auth
    path("admin/", admin.site.urls),
    path("auth/", include("apps.accounts.urls")),

    # Logged-in area
    path("dashboard/", include("apps.accounts.dashboard_urls")),

    # Public product sections
    path("ipos/", include("apps.ipos.urls")),
    path("sme/", include("apps.ipos.sme_urls")),
    path("gmp/", include("apps.grey_market.urls")),
    path("kostak/", include("apps.grey_market.kostak_urls")),
    path("subject-sauda/", include("apps.grey_market.subject_sauda_urls")),
    path("subscriptions/", include("apps.subscriptions.urls")),
    path("allotments/", include("apps.allotments.urls")),
    path("listings/", include("apps.listings.urls")),
    path("calendar/", include("apps.ipo_calendar.urls")),
    path("historical/", include("apps.ipos.historical_urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("companies/", include("apps.companies.urls")),

    # Platform
    path("watchlist/", include("apps.watchlists.urls")),
    path("notifications/", include("apps.watchlists.notif_urls")),
    path("billing/", include("apps.billing.urls")),
    path("crm/", include("apps.crm.urls")),
    path("data/", include("apps.data_mgmt.urls")),
    path("widgets/", include("apps.api_platform.widget_urls")),
    path("reports/", include("apps.reports.urls")),

    # Developer API (HTML playground + key management)
    path("developers/", include("apps.api_platform.urls")),

    # REST API
    path("api/v1/", include("apps.api_platform.api_urls")),
    path("api/docs/", include("apps.api_platform.docs_urls")),

    # OpenAPI/Swagger (spec §11.4)
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("api/swagger/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-swagger"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="api-schema"), name="api-redoc"),

    # Global search (HTML)
    path("search/", apps.core.views.search_view, name="global-search"),
]

# Custom error handlers
handler404 = "apps.core.views.handler_404"
handler500 = "apps.core.views.handler_500"
handler403 = "apps.core.views.handler_403"

# Static & media in dev
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
