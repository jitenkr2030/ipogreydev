"""
Grey Market models — GMP, Kostak, Subject to Sauda.

DISCLAIMER: All grey market values are unofficial, indicative quotations
from market sources. They are NOT exchange-published prices or guaranteed
listing-price indicators. (spec §1)
"""
from django.db import models
from django.conf import settings


class DataSource(models.Model):
    """A source of grey market / IPO data (spec §10.3)."""

    class Category(models.TextChoices):
        EXCHANGE = "exchange", "Exchange"
        SEBI = "sebi", "SEBI Filing"
        ISSUER = "issuer", "Issuer Company"
        REGISTRAR = "registrar", "Registrar"
        NEWS = "news", "News / Media"
        GREY_MARKET = "grey_market", "Grey Market Source"
        MANUAL = "manual", "Manual Entry"
        API = "api", "External API"
        LICENSED = "licensed", "Licensed Feed"

    name = models.CharField(max_length=200, unique=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    url = models.URLField(blank=True)
    is_licensed = models.BooleanField(default=False)
    licensing_status = models.CharField(max_length=80, blank=True)
    reliability_score = models.DecimalField(
        max_digits=4, decimal_places=2, default=0.75,
        help_text="0-1 reliability score",
    )
    last_successful_collection = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"


class GreyMarketObservation(models.Model):
    """Abstract base for GMP/Kostak/SubjectSauda observations with
    full provenance (spec §10.4)."""

    ipo = models.ForeignKey(
        "ipos.IPO", on_delete=models.CASCADE,
        related_name="%(class)ss",
    )
    value = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text="Observed value in INR",
    )
    source = models.ForeignKey(
        DataSource, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="%(class)ss",
    )
    source_name = models.CharField(max_length=200, blank=True)
    observed_at = models.DateTimeField(help_text="When source reported this value")
    collected_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=[
            ("unverified", "Unverified"),
            ("auto_verified", "Auto-verified"),
            ("manually_verified", "Manually verified"),
            ("flagged", "Flagged"),
            ("rejected", "Rejected"),
        ],
        default="unverified",
    )
    confidence = models.DecimalField(
        max_digits=4, decimal_places=2, default=0.50,
        help_text="0-1 confidence level",
    )
    previous_value = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )

    class Meta:
        abstract = True
        ordering = ["-observed_at"]
        indexes = [
            models.Index(fields=["ipo", "-observed_at"]),
        ]


class GMP(GreyMarketObservation):
    """Grey Market Premium — premium at which IPO shares trade unofficially
    before listing."""

    class Meta(GreyMarketObservation.Meta):
        verbose_name = "GMP record"
        verbose_name_plural = "GMP records"

    def __str__(self):
        return f"{self.ipo.name} GMP ₹{self.value} @ {self.observed_at:%Y-%m-%d}"

    @property
    def premium(self):
        return self.value

    @property
    def gmp_pct(self):
        """GMP as % of issue price (high band)."""
        ipo = self.ipo
        if not ipo.price_band_high:
            return 0
        return round(float(self.value) / float(ipo.price_band_high) * 100, 2)


class Kostak(GreyMarketObservation):
    """Kostak rate — per-application rate at which IPO application is bought/
    sold in the grey market."""

    class Meta(GreyMarketObservation.Meta):
        verbose_name = "Kostak record"
        verbose_name_plural = "Kostak records"

    def __str__(self):
        return f"{self.ipo.name} Kostak ₹{self.value} @ {self.observed_at:%Y-%m-%d}"


class SubjectToSauda(GreyMarketObservation):
    """Subject to Sauda — conditional deal where seller gets paid only if
    allotment happens."""

    class Meta(GreyMarketObservation.Meta):
        verbose_name = "Subject to Sauda record"
        verbose_name_plural = "Subject to Sauda records"

    def __str__(self):
        return f"{self.ipo.name} STS ₹{self.value} @ {self.observed_at:%Y-%m-%d}"


# ----- Source reliability and conflict tracking (spec §1.4, §10.2) -----

class DataConflict(models.Model):
    """Records when two sources disagree on the same value."""

    ipo = models.ForeignKey("ipos.IPO", on_delete=models.CASCADE, related_name="conflicts")
    data_type = models.CharField(max_length=20, choices=[
        ("gmp", "GMP"), ("kostak", "Kostak"), ("subject_sauda", "Subject to Sauda"),
        ("subscription", "Subscription"), ("listing_price", "Listing Price"),
    ])
    value_a = models.DecimalField(max_digits=12, decimal_places=2)
    value_b = models.DecimalField(max_digits=12, decimal_places=2)
    source_a = models.CharField(max_length=200)
    source_b = models.CharField(max_length=200)
    detected_at = models.DateTimeField(auto_now_add=True)
    resolution = models.TextField(blank=True)
    resolved = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.ipo.name} {self.data_type} conflict ₹{self.value_a} vs ₹{self.value_b}"
