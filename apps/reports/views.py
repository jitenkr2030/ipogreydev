"""
Reports & Data Export (spec §16).

Supported formats: CSV, Excel (xlsx), PDF, JSON.
Report types: IPO database, GMP history, Kostak history, Subject to Sauda,
subscription, listing performance, SME IPOs, sector performance, monthly market,
API usage, customer billing.
"""
import csv
import io
import json
from datetime import date, timedelta
from decimal import Decimal

from django.http import HttpResponse, JsonResponse, HttpRequest
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Avg, F, Q
from django.db.models.functions import TruncMonth, TruncYear

from apps.ipos.models import IPO
from apps.grey_market.models import GMP, Kostak, SubjectToSauda
from apps.subscriptions.models import SubscriptionRecord
from apps.listings.models import ListingRecord
from apps.companies.models import Company


# ---------------------------------------------------------------------------
# Helper: build queryset by report type
# ---------------------------------------------------------------------------

REPORT_REGISTRY = [
    # (code, label, model_or_queryset_fn, fields)
    ("ipos", "IPO Database", lambda: IPO.objects.select_related("company"),
     ["id", "name", "ipo_type", "status", "price_band_low", "price_band_high",
      "issue_size", "lot_size", "open_date", "close_date", "listing_date",
      "exchange", "sector"]),
    ("gmp", "GMP History", lambda: GMP.objects.select_related("ipo", "source"),
     ["id", "ipo__name", "value", "source__name", "observed_at",
      "verification_status", "confidence"]),
    ("kostak", "Kostak History", lambda: Kostak.objects.select_related("ipo", "source"),
     ["id", "ipo__name", "value", "source__name", "observed_at", "confidence"]),
    ("subject_sauda", "Subject to Sauda", lambda: SubjectToSauda.objects.select_related("ipo", "source"),
     ["id", "ipo__name", "value", "source__name", "observed_at", "confidence"]),
    ("subscription", "Subscription Reports", lambda: SubscriptionRecord.objects.select_related("ipo"),
     ["id", "ipo__name", "as_of", "overall", "retail", "qib", "nii",
      "employee", "shareholder", "is_final"]),
    ("listings", "Listing Performance", lambda: ListingRecord.objects.select_related("ipo"),
     ["id", "ipo__name", "issue_price", "listing_price", "opening_price",
      "closing_price", "listing_gain", "listing_gain_close", "listed_on"]),
    ("sme", "SME IPO Reports", lambda: IPO.objects.filter(ipo_type="sme").select_related("company"),
     ["id", "name", "status", "price_band_low", "price_band_high", "issue_size",
      "lot_size", "open_date", "close_date", "listing_date", "exchange"]),
    ("companies", "Company Database", lambda: Company.objects.select_related("industry"),
     ["id", "name", "industry__name", "sector", "city", "state", "exchange",
      "cin", "incorporation_date"]),
]


def get_report_qs(code: str):
    for c, _, fn, fields in REPORT_REGISTRY:
        if c == code:
            return fn(), fields
    return None, None


def serialize_value(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, timezone.datetime)):
        return v.isoformat()
    if v is None:
        return ""
    return str(v)


def get_nested_attr(obj, field):
    for part in field.split("__"):
        obj = getattr(obj, part, None)
        if obj is None:
            return ""
    return serialize_value(obj)


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

def reports_index(request: HttpRequest):
    """Reports landing page — pick report type and format."""
    return render(request, "reports/index.html", {
        "reports": [{"code": c, "label": l} for c, l, _, _ in REPORT_REGISTRY],
    })


def export_csv(request: HttpRequest, report_code: str):
    """Export report as CSV."""
    qs, fields = get_report_qs(report_code)
    if qs is None:
        return HttpResponse("Unknown report", status=404)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="ipogrey_{report_code}_{date.today().isoformat()}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow(fields)
    for obj in qs:
        writer.writerow([get_nested_attr(obj, f) for f in fields])
    return response


def export_json(request: HttpRequest, report_code: str):
    """Export report as JSON."""
    qs, fields = get_report_qs(report_code)
    if qs is None:
        return HttpResponse("Unknown report", status=404)
    rows = []
    for obj in qs:
        rows.append({f: get_nested_attr(obj, f) for f in fields})
    response = JsonResponse(
        {"report": report_code, "count": len(rows), "generated_at": timezone.now().isoformat(),
         "results": rows},
        safe=False, json_dumps_params={"indent": 2},
    )
    response["Content-Disposition"] = (
        f'attachment; filename="ipogrey_{report_code}_{date.today().isoformat()}.json"'
    )
    return response


def export_excel(request: HttpRequest, report_code: str):
    """Export report as Excel (.xls via csv with excel content type)."""
    qs, fields = get_report_qs(report_code)
    if qs is None:
        return HttpResponse("Unknown report", status=404)
    # Lightweight: csv with Excel content type (openable in Excel/LibreOffice)
    response = HttpResponse(content_type="application/vnd.ms-excel")
    response["Content-Disposition"] = (
        f'attachment; filename="ipogrey_{report_code}_{date.today().isoformat()}.xls"'
    )
    # BOM for Excel UTF-8 detection
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(fields)
    for obj in qs:
        writer.writerow([get_nested_attr(obj, f) for f in fields])
    return response


def export_pdf(request: HttpRequest, report_code: str):
    """Export report as PDF (simple HTML-to-print or via reportlab if installed)."""
    qs, fields = get_report_qs(report_code)
    if qs is None:
        return HttpResponse("Unknown report", status=404)
    rows = [[get_nested_attr(obj, f) for f in fields] for obj in qs[:500]]  # cap for PDF
    title = dict((c, l) for c, l, _, _ in REPORT_REGISTRY).get(report_code, report_code)
    return render(request, "reports/pdf.html", {
        "title": title,
        "fields": fields,
        "rows": rows,
        "report_code": report_code,
        "generated_at": timezone.now(),
        "total_count": qs.count(),
    })


# ---------------------------------------------------------------------------
# Market summary reports
# ---------------------------------------------------------------------------

def monthly_market_report(request: HttpRequest, year: int = None, month: int = None):
    """Monthly market summary report."""
    today = date.today()
    year = year or today.year
    month = month or today.month
    ipos = IPO.objects.filter(open_date__year=year, open_date__month=month)
    funds = ipos.aggregate(s=Sum("issue_size"))["s"] or 0
    return render(request, "reports/market_summary.html", {
        "year": year, "month": month,
        "ipos": ipos,
        "stats": {
            "count": ipos.count(),
            "mainboard": ipos.filter(ipo_type="mainboard").count(),
            "sme": ipos.filter(ipo_type="sme").count(),
            "funds_cr": round(float(funds) / 1e7, 2),
            "listed": ipos.filter(status="listed").count(),
        },
    })


def yearly_market_report(request: HttpRequest, year: int = None):
    """Yearly market summary report."""
    today = date.today()
    year = year or today.year
    ipos = IPO.objects.filter(open_date__year=year)
    funds = ipos.aggregate(s=Sum("issue_size"))["s"] or 0

    # Sector breakdown
    sector_stats = (
        ipos.exclude(sector="").values("sector").annotate(
            count=Count("id"), funds=Sum("issue_size"),
        ).order_by("-count")
    )

    # Monthly breakdown
    monthly_stats = (
        ipos.annotate(month=TruncMonth("open_date")).values("month").annotate(
            count=Count("id"), funds=Sum("issue_size"),
        ).order_by("month")
    )

    # Listing performance
    listed = ipos.filter(status="listed", listing_price__isnull=False)

    return render(request, "reports/yearly_summary.html", {
        "year": year,
        "stats": {
            "count": ipos.count(),
            "mainboard": ipos.filter(ipo_type="mainboard").count(),
            "sme": ipos.filter(ipo_type="sme").count(),
            "funds_cr": round(float(funds) / 1e7, 2),
            "listed": listed.count(),
            "avg_listing_gain": _avg_listing_gain(listed),
        },
        "sector_stats": sector_stats,
        "monthly_stats": monthly_stats,
        "ipos": ipos.order_by("-open_date"),
    })


def _avg_listing_gain(qs):
    """Compute average listing gain % for a queryset of IPOs with listing prices."""
    if not qs.exists():
        return 0
    gains = []
    for ipo in qs:
        if ipo.price_band_high and ipo.listing_price:
            gains.append(
                float((ipo.listing_price - ipo.price_band_high) / ipo.price_band_high * 100)
            )
    return round(sum(gains) / len(gains), 2) if gains else 0


def api_usage_report(request: HttpRequest):
    """API usage report — for developer/admin."""
    from apps.api_platform.models import APIKey, APIUsageLog
    if not request.user.is_authenticated:
        from django.shortcuts import redirect
        return redirect("/auth/login/?next=/reports/api-usage/")
    keys = APIKey.objects.filter(user=request.user)
    usage = APIUsageLog.objects.filter(user=request.user)
    today = timezone.now().date()
    last_30 = today - timedelta(days=30)
    return render(request, "reports/api_usage.html", {
        "keys": keys,
        "usage_30d": usage.filter(created_at__date__gte=last_30).order_by("-created_at")[:100],
        "stats": {
            "total_keys": keys.count(),
            "active_keys": keys.filter(is_active=True).count(),
            "calls_30d": usage.filter(created_at__date__gte=last_30).count(),
            "calls_today": usage.filter(created_at__date=today).count(),
            "errors_30d": usage.filter(created_at__date__gte=last_30, status_code__gte=400).count(),
        },
        "endpoint_breakdown": list(
            usage.filter(created_at__date__gte=last_30)
            .values("endpoint").annotate(calls=Count("id")).order_by("-calls")[:10]
        ),
    })
