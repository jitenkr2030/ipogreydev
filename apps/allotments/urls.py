from django.urls import path

from apps.allotments import views

urlpatterns = [
    path("", views.allotment_list, name="allotment-list"),
    path("registrars/", views.registrar_list, name="registrar-list"),
]
