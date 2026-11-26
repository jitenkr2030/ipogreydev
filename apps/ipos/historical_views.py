"""Historical IPO database & research analytics (spec §7)."""
from django.shortcuts import render
from django.http import HttpRequest, HttpResponse
from django.db.models import Avg, Count, F, Q

from apps.ipos.models import IPO


def historical_list(request: HttpRequest) -> HttpResponse:
    """Historical IPOs — closed/listed with full analytics."""
    qs = IPO.objects.filter(status__in=["listed", "closed", "withdrawn"]).select_related("company")
    ipo_type = request.GET.get("ipo_type", "")
    if ipo_type in {"mainboard", "sme"}:
        qs = qs.filter(ipo_type=ipo_type)
    year = request.GET.get("year")
    if year:
        qs = qs.filter(listing_date__year=year)
    sector = request.GET.get("sector")
    if sector:
        qs = qs.filter(sector=sector)
    qs = qs.order_by("-listing_date")
    years = (
        IPO.objects.filter(listing_date__isnull=False)
        .values_list("listing_date__year", flat=True)
        .distinct().order_by("-listing_date__year")
    )
    sectors = IPO.objects.exclude(sector="").values_list("sector", flat=True).distinct().order_by("sector")
    return render(request, "ipos/historical_list.html", {
        "ipos": qs,
        "ipo_type": ipo_type,
        "year": year,
        "sector": sector,
        "years": list(years),
        "sectors": list(sectors),
    })


def performance_comparison(request: HttpRequest) -> HttpResponse:
    """GMP vs listing gain accuracy, sector-wise performance."""
    listed = IPO.objects.filter(
        status="listed",
        listing_price__isnull=False,
        price_band_high__gt=0,
    ).select_related("company")

    mainboard = listed.filter(ipo_type="mainboard")
    sme = listed.filter(ipo_type="sme")

    def _avg(qs, field):
        v = qs.aggregate(a=Avg(field))["a"]
        return round(v, 2) if v else 0

    sector_stats = (
        listed.values("sector")
        .annotate(
            n=Count("id"),
            avg_listing_gain=Avg((F("listing_price") - F("price_band_high")) * 100 / F("price_band_high")),
        )
        .order_by("-avg_listing_gain")
    )

    return render(request, "ipos/performance.html", {
        "mainboard_avg_gain": _avg(mainboard, "listing_price"),
        "sme_avg_gain": _avg(sme, "listing_price"),
        "mainboard_count": mainboard.count(),
        "sme_count": sme.count(),
        "sector_stats": [
            {
                "sector": s["sector"] or "Other",
                "count": s["n"],
                "avg_gain": round(s["avg_listing_gain"] or 0, 2),
            }
            for s in sector_stats if s["sector"]
        ][:15],
        "best": listed.order_by("-listing_price")[:10],
        "worst": listed.order_by("listing_price")[:10],
    })
