"""SME IPO views — competitive advantage module (spec §8)."""
from django.shortcuts import render, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.db.models import Q

from apps.ipos.models import IPO


def sme_list(request: HttpRequest) -> HttpResponse:
    qs = IPO.objects.filter(ipo_type="sme").select_related("company")
    status = request.GET.get("status")
    if status and status in dict(IPO._meta.get_field("status").choices):
        qs = qs.filter(status=status)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(company__name__icontains=q))
    exchange = request.GET.get("exchange")
    if exchange and exchange in {"BSE_SME", "NSE_EMERGE"}:
        qs = qs.filter(exchange=exchange)
    qs = qs.order_by("-open_date")
    return render(request, "ipos/sme_list.html", {
        "ipos": qs,
        "status": status,
        "q": q,
        "exchange": exchange,
        "ipo_type": "sme",
    })


def sme_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """SME IPO detail — shares template with Mainboard but tagged SME."""
    from apps.ipos.views import ipo_detail
    return ipo_detail(request, slug)
