from django.urls import path

from apps.grey_market import views

urlpatterns = [
    path("", views.kostak_tracker, name="kostak-tracker"),
]
