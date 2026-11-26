"""Allotment views (spec §4)."""
from django.shortcuts import render
from django.http import HttpRequest, HttpResponse

from apps.allotments.models import AllotmentInfo, Registrar


def allotment_list(request: HttpRequest) -> HttpResponse:
    items = AllotmentInfo.objects.select_related("ipo", "registrar").order_by("-allotment_date")
    return render(request, "allotments/list.html", {"items": items})


def registrar_list(request: HttpRequest) -> HttpResponse:
    registrars = Registrar.objects.all().order_by("name")
    return render(request, "allotments/registrars.html", {"registrars": registrars})
