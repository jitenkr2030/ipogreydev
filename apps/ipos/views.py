"""
IPO views — Mainboard IPO list, detail, filters.
"""
from django.shortcuts import render, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.db.models import Q

from apps.ipos.models import IPO


def _filter_status(qs, request, default=None):
    status = request.GET.get("status", default)
    if status and status in dict(IPO._meta.get_field("status").choices):
        qs = qs.filter(status=status)
    return qs, status


def ipo_list(request: HttpRequest) -> HttpResponse:
    """Mainboard IPO list (spec §2.1)."""
    qs = IPO.objects.filter(ipo_type="mainboard").select_related("company")
    status = request.GET.get("status")
    if status and status in dict(IPO._meta.get_field("status").choices):
        qs = qs.filter(status=status)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(company__name__icontains=q))
    sector = request.GET.get("sector")
    if sector:
        qs = qs.filter(sector=sector)
    qs = qs.order_by("-open_date")
    sectors = IPO.objects.filter(ipo_type="mainboard").exclude(sector="").values_list("sector", flat=True).distinct().order_by("sector")
    return render(request, "ipos/list.html", {
        "ipos": qs,
        "status": status,
        "q": q,
        "sector": sector,
        "sectors": list(sectors),
        "ipo_type": "mainboard",
    })


def ipo_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """IPO detail page with GMP, subscription, listing info."""
    ipo = get_object_or_404(IPO, slug=slug)
    ipo.views_count = (ipo.views_count or 0) + 1
    ipo.save(update_fields=["views_count"])
    gmp_history = ipo.gmps.order_by("observed_at")
    kostak_history = ipo.kostaks.order_by("observed_at")
    sts_history = ipo.subjecttosaudas.order_by("observed_at")
    subscription_history = ipo.subscriptions.order_by("as_of")
    events = ipo.events.order_by("event_date")
    return render(request, "ipos/detail.html", {
        "ipo": ipo,
        "company": ipo.company,
        "gmp_history": gmp_history,
        "kostak_history": kostak_history,
        "sts_history": sts_history,
        "subscription_history": subscription_history,
        "events": events,
    })


# ---------------------------------------------------------------------------
# IPO vs IPO comparison (spec §7.3)
# ---------------------------------------------------------------------------

def ipo_compare(request: HttpRequest) -> HttpResponse:
    """Compare 2-4 IPOs side-by-side (spec §7.3 — Comparative Analytics)."""
    selected_slugs = request.GET.getlist("ipo")
    if not selected_slugs:
        # Default: pick 3 listed IPOs for demo
        listed = IPO.objects.filter(status="listed").order_by("-open_date")[:3]
        selected_slugs = [ipo.slug for ipo in listed]
    ipos = list(IPO.objects.filter(slug__in=selected_slugs).select_related("company"))
    if not ipos:
        ipos = list(IPO.objects.filter(status="listed").order_by("-open_date")[:3])
    # All IPOs for the picker
    all_ipos = IPO.objects.all().order_by("name")
    # Rows for comparison
    rows = [
        ("Type", "ipo_type", lambda i: i.get_ipo_type_display()),
        ("Status", "status", lambda i: i.get_status_display()),
        ("Sector", "sector", lambda i: i.sector or "—"),
        ("Company", "company", lambda i: i.company.name if i.company else "—"),
        ("Industry", "industry", lambda i: i.industry or i.company.industry.name if i.company and i.company.industry else "—"),
        ("Price Band", "price_band", lambda i: i.price_band_display),
        ("Face Value", "face_value", lambda i: f"₹{i.face_value:g}"),
        ("Issue Size", "issue_size", lambda i: i.issue_size_display),
        ("Lot Size", "lot_size", lambda i: i.lot_size),
        ("Min Investment", "min_inv", lambda i: f"₹{i.minimum_investment:,.0f}"),
        ("Exchange", "exchange", lambda i: i.get_exchange_display()),
        ("Open Date", "open", lambda i: i.open_date.strftime("%d %b %Y") if i.open_date else "—"),
        ("Close Date", "close", lambda i: i.close_date.strftime("%d %b %Y") if i.close_date else "—"),
        ("Allotment Date", "allotment", lambda i: i.allotment_date.strftime("%d %b") if i.allotment_date else "—"),
        ("Listing Date", "listing", lambda i: i.listing_date.strftime("%d %b %Y") if i.listing_date else "—"),
        ("Registrar", "registrar", lambda i: i.registrar or "—"),
        ("Latest GMP", "gmp", lambda i: f"₹{i.latest_gmp.value:,.0f}" if i.latest_gmp else "—"),
        ("GMP %", "gmp_pct", lambda i: f"{i.latest_gmp.gmp_pct}%" if i.latest_gmp else "—"),
        ("Latest Kostak", "kostak", lambda i: f"₹{i.latest_kostak.value:,.0f}" if i.latest_kostak else "—"),
        ("Latest STS", "sts", lambda i: f"₹{i.latest_subject_sauda.value:,.0f}" if i.latest_subject_sauda else "—"),
        ("Latest Subscription", "sub", lambda i: f"{i.latest_subscription.overall:.2f}x" if i.latest_subscription else "—"),
        ("Retail Subscription", "retail_sub", lambda i: f"{i.latest_subscription.retail:.2f}x" if i.latest_subscription else "—"),
        ("QIB Subscription", "qib_sub", lambda i: f"{i.latest_subscription.qib:.2f}x" if i.latest_subscription else "—"),
        ("Listing Price", "listing_price", lambda i: f"₹{i.listing_price:,.0f}" if i.listing_price else "—"),
        ("Listing Gain %", "listing_gain", lambda i: f"{i.listing_gain_pct:+.2f}%" if i.listing_gain_pct is not None else "—"),
        ("Indicative Listing", "indicative", lambda i: f"₹{i.indicative_listing_price:,.0f}" if i.indicative_listing_price else "—"),
    ]
    return render(request, "ipos/compare.html", {
        "selected_ipos": ipos,
        "all_ipos": all_ipos,
        "selected_slugs": [i.slug for i in ipos],
        "rows": [(label, key, [fn(ipo) for ipo in ipos]) for label, key, fn in rows],
    })
