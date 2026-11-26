"""
Bulk data import views for data ops team (spec §19 — Data Operations Team).

Supports CSV import for IPOs, GMP records, and companies.
"""
import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone

from apps.ipos.models import IPO
from apps.companies.models import Company
from apps.grey_market.models import GMP, DataSource


def is_data_ops(user):
    """Check if user has data ops permissions."""
    if not user.is_authenticated:
        return False
    return user.role in {
        "super_admin", "platform_admin", "data_manager",
        "data_analyst", "data_verification",
    } or user.is_staff


@login_required
@user_passes_test(is_data_ops)
def bulk_import_home(request: HttpRequest) -> HttpResponse:
    """Landing page for bulk imports."""
    return render(request, "data_mgmt/bulk_import.html", {})


@login_required
@user_passes_test(is_data_ops)
def bulk_import_gmp(request: HttpRequest) -> HttpResponse:
    """Bulk import GMP records from CSV.

    Expected CSV columns: ipo_slug, value, observed_at (ISO format), source_name
    """
    if request.method != "POST":
        return render(request, "data_mgmt/bulk_import_form.html", {
            "data_type": "GMP",
            "expected_columns": ["ipo_slug", "value", "observed_at", "source_name"],
            "example": "tata-technologies,810,2026-11-25T10:00:00,IPO Grey Market Source A",
            "action": "/data/bulk-import/gmp/",
        })

    csv_file = request.FILES.get("csv_file")
    if not csv_file:
        messages.error(request, "No file uploaded.")
        return redirect("/data/bulk-import/")

    if not csv_file.name.endswith(".csv"):
        messages.error(request, "File must be a .csv")
        return redirect("/data/bulk-import/")

    decoded = csv_file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(decoded))

    created, updated, errors = 0, 0, []
    for row_num, row in enumerate(reader, start=2):
        try:
            ipo = IPO.objects.get(slug=row["ipo_slug"].strip())
            value = Decimal(row["value"].strip())
            observed_at = datetime.fromisoformat(row["observed_at"].strip())
            if timezone.is_naive(observed_at):
                observed_at = timezone.make_aware(observed_at)
            source = None
            source_name = row.get("source_name", "").strip()
            if source_name:
                source = DataSource.objects.filter(name=source_name).first()
            obj, created_flag = GMP.objects.update_or_create(
                ipo=ipo, observed_at=observed_at,
                defaults={
                    "value": value,
                    "source": source,
                    "source_name": source_name,
                    "verification_status": "unverified",
                    "confidence": Decimal("0.5"),
                },
            )
            if created_flag:
                created += 1
            else:
                updated += 1
        except IPO.DoesNotExist:
            errors.append(f"Row {row_num}: IPO slug '{row.get('ipo_slug', '?')}' not found")
        except (KeyError, ValueError, InvalidOperation) as e:
            errors.append(f"Row {row_num}: {type(e).__name__}: {e}")

    msg = f"Imported: {created} created, {updated} updated."
    if errors:
        msg += f" {len(errors)} errors."
    messages.success(request, msg)
    if errors:
        messages.warning(request, "Errors: " + " | ".join(errors[:5]))

    return redirect("/data/")


@login_required
@user_passes_test(is_data_ops)
def bulk_import_ipo(request: HttpRequest) -> HttpResponse:
    """Bulk import IPO records from CSV.

    Expected: name, company_name, ipo_type, price_band_low, price_band_high, lot_size, open_date, close_date
    """
    if request.method != "POST":
        return render(request, "data_mgmt/bulk_import_form.html", {
            "data_type": "IPO",
            "expected_columns": ["name", "company_name", "ipo_type", "price_band_low",
                                  "price_band_high", "lot_size", "open_date", "close_date"],
            "example": "My New IPO,My Company,mainboard,100,110,150,2026-12-01,2026-12-05",
            "action": "/data/bulk-import/ipo/",
        })

    csv_file = request.FILES.get("csv_file")
    if not csv_file:
        messages.error(request, "No file uploaded.")
        return redirect("/data/bulk-import/")

    decoded = csv_file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(decoded))

    created, updated, errors = 0, 0, []
    for row_num, row in enumerate(reader, start=2):
        try:
            company = Company.objects.get(name__icontains=row["company_name"].strip())
            defaults = {
                "company": company,
                "ipo_type": row.get("ipo_type", "mainboard").strip(),
                "status": row.get("status", "upcoming").strip(),
                "price_band_low": Decimal(row["price_band_low"].strip()),
                "price_band_high": Decimal(row["price_band_high"].strip()),
                "lot_size": int(row["lot_size"].strip()),
                "open_date": row.get("open_date") or None,
                "close_date": row.get("close_date") or None,
            }
            obj, created_flag = IPO.objects.update_or_create(
                name=row["name"].strip(), defaults=defaults,
            )
            if created_flag:
                created += 1
            else:
                updated += 1
        except Company.DoesNotExist:
            errors.append(f"Row {row_num}: Company '{row.get('company_name', '?')}' not found")
        except Exception as e:
            errors.append(f"Row {row_num}: {type(e).__name__}: {e}")

    messages.success(request, f"Imported: {created} created, {updated} updated.")
    if errors:
        messages.warning(request, f"{len(errors)} errors: " + " | ".join(errors[:5]))

    return redirect("/data/")
