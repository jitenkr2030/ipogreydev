from django.urls import path

from apps.subscriptions import views

urlpatterns = [
    path("", views.subscription_tracker, name="subscription-tracker"),
    path("<slug:slug>/", views.subscription_detail, name="subscription-detail"),
]
