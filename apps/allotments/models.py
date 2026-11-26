"""Allotment models (spec §4)."""
from django.db import models


class Registrar(models.Model):
    """IPO registrar company (e.g., Link Intime, Bigshare, Kfintech)."""

    name = models.CharField(max_length=200, unique=True)
    website = models.URLField(blank=True)
    pan_status_url = models.URLField(blank=True, help_text="PAN-based allotment status URL template")
    application_status_url = models.URLField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return self.name

    @property
    def ipo_count(self):
        return self.ipo_allotments.count()


class AllotmentInfo(models.Model):
    """Allotment details for an IPO (spec §4)."""

    ipo = models.OneToOneField(
        "ipos.IPO", on_delete=models.CASCADE,
        related_name="allotment_info",
    )
    registrar = models.ForeignKey(
        Registrar, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="ipo_allotments",
    )
    allotment_date = models.DateField(null=True, blank=True)
    finalization_date = models.DateField(null=True, blank=True)

    # Allotment statistics
    total_applications = models.PositiveIntegerField(default=0)
    total_shares_offered = models.PositiveBigIntegerField(default=0)
    total_shares_allotted = models.PositiveBigIntegerField(default=0)
    retail_applications = models.PositiveIntegerField(default=0)
    retail_allotted = models.PositiveIntegerField(default=0)

    # Probability stats
    retail_allotment_probability = models.DecimalField(
        max_digits=6, decimal_places=2, default=0,
        help_text="Estimated probability % for retail",
    )

    # Refund & demat
    refund_initiation_date = models.DateField(null=True, blank=True)
    demat_credit_date = models.DateField(null=True, blank=True)

    # Links
    allotment_status_url = models.URLField(blank=True)
    pan_status_url_template = models.URLField(blank=True)

    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Allotment info for {self.ipo.name}"


class RefundStatus(models.Model):
    """Bulk refund status per category."""

    allotment = models.ForeignKey(
        AllotmentInfo, on_delete=models.CASCADE,
        related_name="refunds",
    )
    category = models.CharField(max_length=40)
    total_applications = models.PositiveIntegerField(default=0)
    refunded = models.PositiveIntegerField(default=0)
    pending = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.allotment.ipo.name} {self.category} refund"
