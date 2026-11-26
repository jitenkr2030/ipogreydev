from django.urls import path

from apps.ipos import views, sme_views, historical_views

urlpatterns = [
    path("", views.ipo_list, name="ipo-list"),
    path("compare/", views.ipo_compare, name="ipo-compare"),
    path("<slug:slug>/", views.ipo_detail, name="ipo-detail"),
]
