from django.urls import path

from apps.grey_market import views

urlpatterns = [
    path("", views.subject_sauda_tracker, name="subject-sauda-tracker"),
]
