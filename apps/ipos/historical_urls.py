from django.urls import path

from apps.ipos import historical_views

urlpatterns = [
    path("", historical_views.historical_list, name="historical-list"),
    path("performance/", historical_views.performance_comparison, name="historical-performance"),
]
