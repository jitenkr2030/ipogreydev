"""Subscription views — tracker & analytics (spec §3)."""
from django.shortcuts import render
from django.http import HttpRequest, HttpResponse

from apps.ipos.models import IPO
from apps.subscriptions.models import SubscriptionRecord


def subscription_tracker(request: HttpRequest) -> HttpResponse:
    """Live IPO subscription tracker (spec §3.1)."""
    from django.db.models import Max
    open_ipos = IPO.objects.filter(status="open").select_related("company")
    rows = []
    for ipo in open_ipos:
        latest = ipo.subscriptions.order_by("-as_of").first()
        if not latest:
            continue
        rows.append({
            "ipo": ipo,
            "latest": latest,
        })
    rows.sort(key=lambda r: float(r["latest"].overall), reverse=True)
    return render(request, "subscriptions/tracker.html", {"rows": rows})


def subscription_detail(request: HttpRequest, slug: str) -> HttpResponse:
    from django.shortcuts import get_object_or_404
    ipo = get_object_or_404(IPO, slug=slug)
    history = ipo.subscriptions.order_by("as_of")
    final = history.filter(is_final=True).first()
    return render(request, "subscriptions/detail.html", {
        "ipo": ipo,
        "history": history,
        "final": final,
    })
