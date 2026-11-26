from django.urls import path

from apps.analytics import views

urlpatterns = [
    path("", views.market_overview, name="analytics-overview"),
    path("trends/", views.trend_analysis, name="analytics-trends"),
    path("indicators/", views.research_indicators, name="analytics-indicators"),
]
