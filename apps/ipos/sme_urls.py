from django.urls import path

from apps.ipos import sme_views

urlpatterns = [
    path("", sme_views.sme_list, name="sme-list"),
    path("<slug:slug>/", sme_views.sme_detail, name="sme-detail"),
]
