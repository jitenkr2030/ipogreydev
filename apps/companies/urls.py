from django.urls import path

from apps.companies import views

urlpatterns = [
    path("", views.company_list, name="company-list"),
    path("<slug:slug>/", views.company_detail, name="company-detail"),
]
