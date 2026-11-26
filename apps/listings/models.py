"""Listing performance models (spec §5)."""
from django.db import models


class ListingRecord(models.Model):
    """One-to-one extension of IPO with listing-day performance metrics."""

    ipo = models.OneToOneField(
        "ipos.IPO", on_delete=models.CASCADE,
        related_name="listing_record",
    )
    issue_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    listing_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    opening_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    closing_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    day_high = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    day_low = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    listing_gain = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Gain % from issue price to listing price",
    )
    listing_gain_close = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Gain % from issue price to day-1 close",
    )

    exchange = models.CharField(max_length=20, blank=True)
    listed_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.ipo.name} listing @ ₹{self.listing_price}"


class PostListingPerformance(models.Model):
    """Post-listing performance tracker — 1day, 1week, 1month, 3months, 6months, 1year."""

    ipo = models.ForeignKey(
        "ipos.IPO", on_delete=models.CASCADE,
        related_name="post_listing",
    )
    period = models.CharField(max_length=20, choices=[
        ("1d", "1 Day"), ("1w", "1 Week"), ("1m", "1 Month"),
        ("3m", "3 Months"), ("6m", "6 Months"), ("1y", "1 Year"), ("3y", "3 Years"),
    ])
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    return_pct = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    as_of = models.DateField()

    class Meta:
        unique_together = [("ipo", "period")]
        ordering = ["period"]

    def __str__(self):
        return f"{self.ipo.name} {self.period} return {self.return_pct}%"
