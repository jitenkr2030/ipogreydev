from django.urls import path

from apps.listings import views

urlpatterns = [
    path("", views.listing_performance, name="listing-performance"),
]
