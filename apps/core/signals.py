"""
Django signals — auto-fire notifications on model changes.

Connects to GMP/Kostak/STS post_save signals to trigger webhook delivery
and notification dispatch when grey market values change. Also runs data
validation checks and queues issues for review (spec §10.2).
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from apps.grey_market.models import GMP, Kostak, SubjectToSauda
from apps.ipos.models import IPO


@receiver(post_save, sender=GMP)
def gmp_post_save(sender, instance, created, **kwargs):
    """When a new GMP record is created:
    1. Run validation checks (duplicates, conflicts, sanity)
    2. Fire webhook + notify watchlist users if value changed
    """
    if not created:
        return

    # Run validations (never let them break save)
    try:
        from apps.core.validation import validate_gmp, detect_duplicate_gmp, detect_conflicting_gmp, queue_for_review
        issues = validate_gmp(instance) + detect_duplicate_gmp(instance) + detect_conflicting_gmp(instance)
        if issues:
            queue_for_review(instance, issues)
    except Exception:
        pass

    # Notify on value change
    from apps.core.dispatch import notify_gmp_change
    prev = instance.previous_value
    if prev is None:
        prev_record = GMP.objects.filter(
            ipo=instance.ipo, observed_at__lt=instance.observed_at,
        ).order_by("-observed_at").first()
        prev = prev_record.value if prev_record else None
    if prev is not None and float(prev) != float(instance.value):
        try:
            notify_gmp_change(instance.ipo, prev, instance.value)
        except Exception:
            pass


@receiver(post_save, sender=IPO)
def ipo_post_save(sender, instance, created, **kwargs):
    """When an IPO is saved:
    1. Run validation checks
    2. Fire notifications on status changes (open/listed)
    """
    try:
        from apps.core.validation import validate_ipo, queue_for_review
        issues = validate_ipo(instance)
        if issues:
            queue_for_review(instance, issues, field_name="status")
    except Exception:
        pass

    if created:
        return

    # Skip during bulk operations or if no previous state known
    from apps.core.dispatch import notify_ipo_open, notify_listing
    try:
        if instance.status == "open" and instance.open_date == timezone.now().date():
            notify_ipo_open(instance)
        elif instance.status == "listed" and instance.listing_date == timezone.now().date():
            notify_listing(instance)
    except Exception:
        pass
