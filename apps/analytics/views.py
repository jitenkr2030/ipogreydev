"""Analytics views — market overview, trends, research indicators (spec §9)."""
from django.shortcuts import render
from django.http import HttpRequest, HttpResponse
from django.db.models import Avg, Count, Sum, F, Q

from apps.ipos.models import IPO
from apps.grey_market.models import GMP


def market_overview(request: HttpRequest) -> HttpResponse:
    """Market overview dashboard (spec §9.1)."""
    all_ipos = IPO.objects.all()
    mainboard = all_ipos.filter(ipo_type="mainboard")
    sme = all_ipos.filter(ipo_type="sme")

    listed = all_ipos.filter(status="listed", listing_price__isnull=False)
    avg_listing_gain_mainboard = 0
    avg_listing_gain_sme = 0
    if listed.filter(ipo_type="mainboard").exists():
        from django.db.models import F, ExpressionWrapper, FloatField
        gain_pct = ExpressionWrapper(
            (F("listing_price") - F("price_band_high")) * 100.0 / F("price_band_high"),
            output_field=FloatField(),
        )
        v = listed.filter(ipo_type="mainboard").aggregate(a=Avg(gain_pct))["a"]
        avg_listing_gain_mainboard = round(v or 0, 2)
        v = listed.filter(ipo_type="sme").aggregate(a=Avg(gain_pct))["a"]
        avg_listing_gain_sme = round(v or 0, 2)

    # Average GMP
    avg_gmp = 0
    if GMP.objects.exists():
        # latest GMP per ipo
        from django.db.models import Max
        latest_ids = GMP.objects.values("ipo_id").annotate(latest=Max("observed_at"))
        # build a list of values
        gmp_values = []
        for row in latest_ids:
            v = GMP.objects.filter(ipo_id=row["ipo_id"], observed_at=row["latest"]).first()
            if v:
                gmp_values.append(float(v.value))
        if gmp_values:
            avg_gmp = round(sum(gmp_values) / len(gmp_values), 2)

    # Average subscription
    from apps.subscriptions.models import SubscriptionRecord
    avg_sub = 0
    if SubscriptionRecord.objects.exists():
        v = SubscriptionRecord.objects.aggregate(a=Avg("overall"))["a"]
        avg_sub = round(v or 0, 2)

    # Total funds raised
    total_funds = all_ipos.aggregate(s=Sum("issue_size"))["s"] or 0
    total_funds_cr = float(total_funds) / 1e7

    return render(request, "analytics/overview.html", {
        "stats": {
            "total_ipos": all_ipos.count(),
            "mainboard": mainboard.count(),
            "sme": sme.count(),
            "upcoming": all_ipos.filter(status="upcoming").count(),
            "open": all_ipos.filter(status="open").count(),
            "listed": listed.count(),
            "avg_listing_gain_mainboard": avg_listing_gain_mainboard,
            "avg_listing_gain_sme": avg_listing_gain_sme,
            "avg_gmp": avg_gmp,
            "avg_subscription": avg_sub,
            "total_funds_cr": round(total_funds_cr, 2),
        }
    })


def trend_analysis(request: HttpRequest) -> HttpResponse:
    """Yearly / monthly IPO fundraising & count (spec §9.2)."""
    from django.db.models.functions import TruncMonth, TruncYear

    yearly = (
        IPO.objects.exclude(issue_size=0)
        .annotate(year=TruncYear("open_date"))
        .values("year")
        .annotate(
            count=Count("id"),
            funds=Sum("issue_size"),
        )
        .order_by("-year")[:6]
    )
    yearly_data = [
        {
            "year": row["year"].year if row["year"] else "Unknown",
            "count": row["count"],
            "funds_cr": round(float(row["funds"] or 0) / 1e7, 2),
        }
        for row in yearly
    ]

    # Sector-wise counts
    sector_wise = (
        IPO.objects.exclude(sector="")
        .values("sector")
        .annotate(count=Count("id"))
        .order_by("-count")[:12]
    )

    # Type-wise
    type_wise = (
        IPO.objects.values("ipo_type")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    return render(request, "analytics/trends.html", {
        "yearly_data": yearly_data,
        "sector_wise": list(sector_wise),
        "type_wise": list(type_wise),
    })


def research_indicators(request: HttpRequest) -> HttpResponse:
    """Research indicators dashboard (spec §9.3) — research only, NOT investment advice."""
    # GMP momentum indicator: latest GMP - avg(last 7 days)
    from django.db.models import Max
    from datetime import timedelta
    from django.utils import timezone

    now = timezone.now()
    week_ago = now - timedelta(days=7)

    indicators = []
    for ipo in IPO.objects.filter(status__in=["upcoming", "open"]).select_related("company"):
        gmp = ipo.latest_gmp
        if not gmp:
            continue
        week_gmps = GMP.objects.filter(ipo=ipo, observed_at__gte=week_ago)
        avg_week = 0
        if week_gmps.exists():
            avg_week = sum(float(g.value) for g in week_gmps) / week_gmps.count()
        momentum = float(gmp.value) - avg_week
        # Volatility = stdev of last 10 GMPs
        last_10 = list(GMP.objects.filter(ipo=ipo).order_by("-observed_at")[:10])
        vals = [float(g.value) for g in last_10]
        if len(vals) > 1:
            mean = sum(vals) / len(vals)
            variance = sum((v - mean) ** 2 for v in vals) / len(vals)
            vol = variance ** 0.5
        else:
            vol = 0
        sub = ipo.latest_subscription
        sub_momentum = float(sub.overall) if sub else 0
        indicators.append({
            "ipo": ipo,
            "latest_gmp": float(gmp.value),
            "momentum": round(momentum, 2),
            "volatility": round(vol, 2),
            "sub_momentum": round(sub_momentum, 2),
            "confidence": float(gmp.confidence),
        })
    indicators.sort(key=lambda x: x["momentum"], reverse=True)

    return render(request, "analytics/indicators.html", {
        "indicators": indicators[:30],
        "disclaimer": True,
    })
