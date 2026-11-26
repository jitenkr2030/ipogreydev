from django.urls import path

from apps.grey_market import views

urlpatterns = [
    path("", views.gmp_tracker, name="gmp-tracker"),
]
