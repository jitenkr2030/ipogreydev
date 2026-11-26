"""
Data validation rules (spec §10.2).

Automatic validators that run on IPO & grey market records.
Failed validations create entries in the ValidationQueue for human review.
"""
from decimal import Decimal
from datetime import date
from typing import List

from django.utils import timezone


def validate_ipo(ipo) -> List[str]:
    """Run all validations on an IPO record. Returns list of issue strings."""
    issues = []

    # Price band: high >= low > 0
    if ipo.price_band_high and ipo.price_band_low:
        if ipo.price_band_high < ipo.price_band_low:
            issues.append(f"Price band high (₹{ipo.price_band_high}) is less than low (₹{ipo.price_band_low})")
    if ipo.price_band_high and ipo.price_band_high <= 0:
        issues.append("Price band high must be positive")

    # Dates: open < close < allotment < refund < demat < listing
    date_pairs = [
        ("open_date", "close_date", ipo.open_date, ipo.close_date),
        ("close_date", "allotment_date", ipo.close_date, ipo.allotment_date),
        ("allotment_date", "refund_date", ipo.allotment_date, ipo.refund_date),
        ("allotment_date", "demat_credit_date", ipo.allotment_date, ipo.demat_credit_date),
        ("demat_credit_date", "listing_date", ipo.demat_credit_date, ipo.listing_date),
    ]
    for name_a, name_b, val_a, val_b in date_pairs:
        if val_a and val_b and val_a > val_b:
            issues.append(f"{name_a} ({val_a}) is after {name_b} ({val_b})")

    # Issue size components: fresh + OFS should equal total
    if ipo.issue_size and ipo.fresh_issue and ipo.offer_for_sale:
        components = ipo.fresh_issue + ipo.offer_for_sale
        diff = abs(ipo.issue_size - components)
        if diff > Decimal("1000000"):  # Allow 10 lakh rounding tolerance
            issues.append(
                f"Issue size (₹{ipo.issue_size}) doesn't match fresh (₹{ipo.fresh_issue}) + OFS (₹{ipo.offer_for_sale}) = ₹{components}"
            )

    # Reservation percentages should sum to 100
    total_res = (ipo.retail_reservation + ipo.qib_reservation + ipo.nii_reservation
                 + ipo.employee_reservation + ipo.shareholder_reservation)
    if abs(total_res - 100) > 0.5:
        issues.append(f"Reservation percentages sum to {total_res}%, expected 100%")

    # Lot size should be positive
    if ipo.lot_size <= 0:
        issues.append("Lot size must be positive")

    # Listing price sanity (if listed)
    if ipo.status == "listed":
        if not ipo.listing_price:
            issues.append("IPO marked as listed but listing_price is missing")
        if not ipo.listing_date:
            issues.append("IPO marked as listed but listing_date is missing")

    # Listing price outside ±10x of issue price (likely data error)
    if ipo.listing_price and ipo.price_band_high:
        ratio = float(ipo.listing_price) / float(ipo.price_band_high)
        if ratio > 10 or ratio < 0.1:
            issues.append(
                f"Listing price (₹{ipo.listing_price}) is {ratio:.1f}x of issue price (₹{ipo.price_band_high}) — verify"
            )

    return issues


def validate_gmp(gmp) -> List[str]:
    """Validate a GMP record."""
    issues = []
    if gmp.value < 0:
        # GMP can be negative (discount), but flag for review
        issues.append(f"GMP is negative (₹{gmp.value}) — confirm this is a discount, not a data error")
    if gmp.ipo and gmp.ipo.price_band_high:
        pct = float(gmp.value) / float(gmp.ipo.price_band_high) * 100
        if abs(pct) > 200:
            issues.append(
                f"GMP ₹{gmp.value} is {pct:.0f}% of issue price — verify source accuracy"
            )
    if not gmp.source and not gmp.source_name:
        issues.append("GMP record has no source attribution")
    if gmp.confidence < 0.3:
        issues.append(f"GMP confidence is very low ({gmp.confidence}) — manual review needed")
    return issues


def detect_duplicate_gmp(gmp) -> List[str]:
    """Check for duplicate GMP records (same value, same source, close timestamp)."""
    issues = []
    from apps.grey_market.models import GMP
    from datetime import timedelta
    window = timedelta(minutes=5)
    duplicates = GMP.objects.filter(
        ipo=gmp.ipo,
        source=gmp.source,
        value=gmp.value,
        observed_at__gte=gmp.observed_at - window,
        observed_at__lte=gmp.observed_at + window,
    ).exclude(pk=gmp.pk)
    if duplicates.exists():
        issues.append(f"Duplicate GMP record detected — {duplicates.count()} similar record(s) within 5 minutes")
    return issues


def detect_conflicting_gmp(gmp) -> List[str]:
    """Check for conflicting GMP from different sources at same time."""
    issues = []
    from apps.grey_market.models import GMP
    from datetime import timedelta
    window = timedelta(hours=1)
    conflicts = GMP.objects.filter(
        ipo=gmp.ipo,
        observed_at__gte=gmp.observed_at - window,
        observed_at__lte=gmp.observed_at + window,
    ).exclude(pk=gmp.pk).exclude(source=gmp.source)
    for c in conflicts:
        diff = abs(float(c.value) - float(gmp.value))
        if gmp.ipo.price_band_high:
            diff_pct = diff / float(gmp.ipo.price_band_high) * 100
            if diff_pct > 20:
                issues.append(
                    f"Conflicting GMP from {c.source}: ₹{c.value} vs ₹{gmp.value} (diff {diff_pct:.0f}%)"
                )
                # Record the conflict
                from apps.grey_market.models import DataConflict
                DataConflict.objects.get_or_create(
                    ipo=gmp.ipo, data_type="gmp",
                    value_a=gmp.value, value_b=c.value,
                    source_a=gmp.source_name or (gmp.source.name if gmp.source else ""),
                    source_b=c.source_name or (c.source.name if c.source else ""),
                )
    return issues


def queue_for_review(obj, issues: List[str], field_name: str = "value"):
    """Create ValidationQueue entries for each issue."""
    from apps.data_mgmt.models import ValidationQueue
    for issue in issues:
        ValidationQueue.objects.create(
            data_type=obj.__class__.__name__.lower(),
            target_id=str(obj.pk),
            field_name=field_name,
            proposed_value=str(getattr(obj, field_name, "")),
            issue=issue,
            source=getattr(obj, "source_name", "") or (getattr(obj, "source", None) and obj.source.name) or "",
            status="pending",
        )


def validate_and_queue(obj, validator_fn) -> tuple:
    """Run validator and queue issues. Returns (issues_count, list_of_issues)."""
    issues = validator_fn(obj)
    if issues:
        queue_for_review(obj, issues)
    return len(issues), issues
