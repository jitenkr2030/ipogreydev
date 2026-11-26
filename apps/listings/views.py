"""Listing views (spec §5)."""
from django.shortcuts import render
from django.http import HttpRequest, HttpResponse
from django.db.models import F

from apps.ipos.models import IPO


def listing_performance(request: HttpRequest) -> HttpResponse:
    """Listing performance dashboard — best, worst, sector-wise."""
    listed = IPO.objects.filter(
        status="listed", listing_price__isnull=False,
        price_band_high__gt=0,
    ).select_related("company")

    def gain(ipo):
        return round(
            float((ipo.listing_price - ipo.price_band_high) / ipo.price_band_high * 100),
            2,
        )

    rows = [{"ipo": ipo, "gain": gain(ipo)} for ipo in listed]
    rows.sort(key=lambda r: r["gain"], reverse=True)

    mainboard = [r for r in rows if r["ipo"].ipo_type == "mainboard"]
    sme = [r for r in rows if r["ipo"].ipo_type == "sme"]

    avg_mainboard = sum(r["gain"] for r in mainboard) / len(mainboard) if mainboard else 0
    avg_sme = sum(r["gain"] for r in sme) / len(sme) if sme else 0

    # GMP vs actual listing gain comparison
    gmp_vs_listing = []
    for r in rows[:30]:
        gmp = r["ipo"].latest_gmp
        if gmp:
            ipo = r["ipo"]
            expected = float(ipo.price_band_high) + float(gmp.value)
            actual = float(ipo.listing_price)
            diff = actual - expected
            gmp_vs_listing.append({
                "ipo": ipo,
                "gmp": float(gmp.value),
                "expected": round(expected, 2),
                "actual": round(actual, 2),
                "diff": round(diff, 2),
                "actual_gain": r["gain"],
            })

    return render(request, "listings/performance.html", {
        "rows": rows[:50],
        "mainboard_avg_gain": round(avg_mainboard, 2),
        "sme_avg_gain": round(avg_sme, 2),
        "mainboard_count": len(mainboard),
        "sme_count": len(sme),
        "best": rows[:10],
        "worst": list(reversed(rows[-10:])) if len(rows) >= 10 else list(reversed(rows)),
        "gmp_vs_listing": gmp_vs_listing,
    })
