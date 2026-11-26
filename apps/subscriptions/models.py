"""
Subscription models — IPO subscription tracking (spec §3).

NOTE: This is IPO subscription (how many times an IPO is subscribed),
NOT customer billing subscription. Billing lives in apps.billing.
"""
from django.db import models


class SubscriptionRecord(models.Model):
    """Hourly / daily subscription snapshot for an IPO."""

    ipo = models.ForeignKey(
        "ipos.IPO", on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    as_of = models.DateTimeField(help_text="Snapshot timestamp")

    # Category-wise subscription (times)
    overall = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    retail = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    qib = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    nii = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    employee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shareholder = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Bids info
    total_applications = models.PositiveIntegerField(default=0)
    total_shares_bid = models.PositiveBigIntegerField(default=0)
    total_amount_bid = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        help_text="Total amount bid in INR",
    )

    source = models.CharField(max_length=200, blank=True)
    is_final = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-as_of"]
        indexes = [
            models.Index(fields=["ipo", "-as_of"]),
        ]
        unique_together = [("ipo", "as_of")]

    def __str__(self):
        return f"{self.ipo.name} {self.overall}x @ {self.as_of:%Y-%m-%d %H:%M}"
