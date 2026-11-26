"""Grey market views — GMP, Kostak, Subject to Sauda trackers."""
from django.shortcuts import render, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.db.models import Q, Max

from apps.ipos.models import IPO
from apps.grey_market.models import GMP, Kostak, SubjectToSauda, DataSource


def _latest_per_ipo(model):
    """Return list of (ipo_id, max observed_at) pairs — used to filter latest."""
    qs = model.objects.values("ipo_id").annotate(latest=Max("observed_at"))
    return {row["ipo_id"]: row["latest"] for row in qs}


def gmp_tracker(request: HttpRequest) -> HttpResponse:
    """GMP tracker dashboard (spec §1.1, §1.4)."""
    q = request.GET.get("q", "").strip()
    ipo_type = request.GET.get("ipo_type", "")
    ipos = IPO.objects.select_related("company")
    if q:
        ipos = ipos.filter(Q(name__icontains=q) | Q(company__name__icontains=q))
    if ipo_type in {"mainboard", "sme"}:
        ipos = ipos.filter(ipo_type=ipo_type)

    latest = _latest_per_ipo(GMP)
    rows = []
    for ipo in ipos:
        gmp = GMP.objects.filter(ipo=ipo).order_by("-observed_at").first()
        if not gmp:
            continue
        first = GMP.objects.filter(ipo=ipo).order_by("observed_at").first()
        opening = first.value if first else None
        highest = max(g.value for g in GMP.objects.filter(ipo=ipo)) or gmp.value
        lowest = min(g.value for g in GMP.objects.filter(ipo=ipo)) if GMP.objects.filter(ipo=ipo).exists() else gmp.value
        change = float(gmp.value) - float(gmp.previous_value) if gmp.previous_value else 0
        rows.append({
            "ipo": ipo,
            "gmp": gmp,
            "opening": opening,
            "highest": highest,
            "lowest": lowest,
            "change": round(change, 2),
            "indicative_price": ipo.indicative_listing_price,
            "gmp_pct": gmp.gmp_pct,
        })

    # Sort by GMP value descending
    rows.sort(key=lambda r: float(r["gmp"].value), reverse=True)

    return render(request, "grey_market/gmp.html", {
        "rows": rows,
        "q": q,
        "ipo_type": ipo_type,
        "disclaimer": True,
    })


def kostak_tracker(request: HttpRequest) -> HttpResponse:
    q = request.GET.get("q", "").strip()
    ipos = IPO.objects.select_related("company")
    if q:
        ipos = ipos.filter(Q(name__icontains=q) | Q(company__name__icontains=q))
    rows = []
    for ipo in ipos:
        k = Kostak.objects.filter(ipo=ipo).order_by("-observed_at").first()
        if not k:
            continue
        rows.append({
            "ipo": ipo,
            "kostak": k,
            "previous": k.previous_value,
            "change": float(k.value) - float(k.previous_value) if k.previous_value else 0,
        })
    rows.sort(key=lambda r: float(r["kostak"].value), reverse=True)
    return render(request, "grey_market/kostak.html", {
        "rows": rows,
        "q": q,
        "disclaimer": True,
    })


def subject_sauda_tracker(request: HttpRequest) -> HttpResponse:
    q = request.GET.get("q", "").strip()
    ipos = IPO.objects.select_related("company")
    if q:
        ipos = ipos.filter(Q(name__icontains=q) | Q(company__name__icontains=q))
    rows = []
    for ipo in ipos:
        s = SubjectToSauda.objects.filter(ipo=ipo).order_by("-observed_at").first()
        if not s:
            continue
        rows.append({
            "ipo": ipo,
            "sts": s,
            "previous": s.previous_value,
            "change": float(s.value) - float(s.previous_value) if s.previous_value else 0,
        })
    rows.sort(key=lambda r: float(r["sts"].value), reverse=True)
    return render(request, "grey_market/subject_sauda.html", {
        "rows": rows,
        "q": q,
        "disclaimer": True,
    })
