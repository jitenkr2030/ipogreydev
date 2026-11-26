"""
IPO model — central registry for all IPOs (Mainboard + SME).

Combines spec §2.1 (Mainboard), §2.2 (SME) into a single model
discriminated by `ipo_type`, since most fields are common.
"""
from django.db import models
from django.utils import timezone


class IPO(models.Model):
    """Central IPO record."""

    class Type(models.TextChoices):
        MAINBOARD = "mainboard", "Mainboard"
        SME = "sme", "SME"

    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
        ALLOTTED = "allotted", "Allotted"
        LISTED = "listed", "Listed"
        WITHDRAWN = "withdrawn", "Withdrawn"
        POSTPONED = "postponed", "Postponed"

    class Exchange(models.TextChoices):
        BSE = "BSE", "BSE"
        NSE = "NSE", "NSE"
        BOTH = "BOTH", "BSE + NSE"
        BSE_SME = "BSE_SME", "BSE SME"
        NSE_EMERGE = "NSE_EMERGE", "NSE Emerge"

    # Identity
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    symbol = models.CharField(max_length=40, blank=True, help_text="Exchange ticker symbol")
    isin = models.CharField(max_length=16, blank=True)

    ipo_type = models.CharField(
        max_length=10, choices=Type.choices, default=Type.MAINBOARD,
    )
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.UPCOMING,
    )

    # Company
    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.PROTECT,
        related_name="ipos",
    )
    industry = models.CharField(max_length=120, blank=True)
    sector = models.CharField(max_length=120, blank=True)
    sub_sector = models.CharField(max_length=120, blank=True)

    # Issue details
    price_band_low = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_band_high = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    face_value = models.DecimalField(max_digits=12, decimal_places=2, default=10)
    issue_size = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        help_text="Total issue size in INR (crores will be derived)",
    )
    fresh_issue = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        help_text="Fresh issue amount in INR",
    )
    offer_for_sale = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        help_text="OFS amount in INR",
    )
    lot_size = models.PositiveIntegerField(default=1)
    minimum_investment = models.DecimalField(
        max_digits=14, decimal_places=2, default=0,
        help_text="Computed: lot_size x price_band_high",
    )
    issue_in_lots_only = models.BooleanField(default=True)

    # Reservation
    retail_reservation = models.DecimalField(
        max_digits=5, decimal_places=2, default=35,
        help_text="Retail portion % (default 35% for Mainboard)",
    )
    qib_reservation = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    nii_reservation = models.DecimalField(max_digits=5, decimal_places=2, default=15)
    employee_reservation = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    shareholder_reservation = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Dates
    open_date = models.DateField(null=True, blank=True)
    close_date = models.DateField(null=True, blank=True)
    allotment_date = models.DateField(null=True, blank=True)
    refund_date = models.DateField(null=True, blank=True)
    demat_credit_date = models.DateField(null=True, blank=True)
    listing_date = models.DateField(null=True, blank=True)

    # Exchange / registrar
    exchange = models.CharField(
        max_length=20, choices=Exchange.choices, default=Exchange.BOTH,
    )
    registrar = models.CharField(max_length=255, blank=True)
    registrar_website = models.URLField(blank=True)
    lead_managers = models.TextField(blank=True, help_text="Comma-separated list")
    syndicate_members = models.TextField(blank=True)

    # Documents
    drhp_url = models.URLField(blank=True)
    rhp_url = models.URLField(blank=True)
    prospectus_url = models.URLField(blank=True)

    # Listing (filled post-listing)
    listing_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )
    listing_open_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )
    listing_close_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )
    listing_high = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )
    listing_low = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )

    # Description
    objects_of_issue = models.TextField(blank=True)
    brief_description = models.TextField(blank=True)

    # Meta
    is_featured = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-open_date", "-created_at"]
        indexes = [
            models.Index(fields=["ipo_type", "status"]),
            models.Index(fields=["open_date"]),
            models.Index(fields=["listing_date"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_ipo_type_display()})"

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base = slugify(self.name)
            slug = base
            i = 1
            while IPO.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{i}"
                i += 1
            self.slug = slug
        # Auto-compute minimum investment if not set
        if self.lot_size and self.price_band_high and not self.minimum_investment:
            self.minimum_investment = self.lot_size * self.price_band_high
        # Auto-set status based on dates if still upcoming and open
        if self.status == "upcoming" and self.open_date:
            today = timezone.now().date()
            if self.open_date <= today and (self.close_date is None or self.close_date >= today):
                self.status = "open"
            elif self.close_date and self.close_date < today:
                self.status = "closed"
        super().save(*args, **kwargs)

    # ----- Convenience properties -----

    @property
    def price_band_display(self):
        if self.price_band_low and self.price_band_high:
            return f"₹{self.price_band_low:g} – ₹{self.price_band_high:g}"
        if self.price_band_high:
            return f"₹{self.price_band_high:g}"
        return "—"

    @property
    def issue_size_cr(self):
        return float(self.issue_size) / 1e7 if self.issue_size else 0

    @property
    def issue_size_display(self):
        cr = self.issue_size_cr
        if cr >= 100:
            return f"₹{cr/100:.2f} Cr"
        return f"₹{cr:.2f} Cr"

    @property
    def listing_gain_pct(self):
        """Returns % gain from issue price (high band) to listing price."""
        if not self.listing_price or not self.price_band_high:
            return None
        return round(
            float((self.listing_price - self.price_band_high) / self.price_band_high * 100),
            2,
        )

    @property
    def listing_gain_close_pct(self):
        if not self.listing_close_price or not self.price_band_high:
            return None
        return round(
            float((self.listing_close_price - self.price_band_high) / self.price_band_high * 100),
            2,
        )

    @property
    def latest_gmp(self):
        from apps.grey_market.models import GMP
        return GMP.objects.filter(ipo=self).order_by("-observed_at").first()

    @property
    def latest_kostak(self):
        from apps.grey_market.models import Kostak
        return Kostak.objects.filter(ipo=self).order_by("-observed_at").first()

    @property
    def latest_subject_sauda(self):
        from apps.grey_market.models import SubjectToSauda
        return SubjectToSauda.objects.filter(ipo=self).order_by("-observed_at").first()

    @property
    def subjecttosaudas(self):
        """Mirror FK related name for clarity."""
        from apps.grey_market.models import SubjectToSauda
        return SubjectToSauda.objects.filter(ipo=self)

    @property
    def latest_subscription(self):
        from apps.subscriptions.models import SubscriptionRecord
        return SubscriptionRecord.objects.filter(ipo=self).order_by("-as_of").first()

    @property
    def indicative_listing_price(self):
        """Issue price + latest GMP — unofficial, indicative only."""
        gmp = self.latest_gmp
        if not gmp or not self.price_band_high:
            return None
        return float(self.price_band_high) + float(gmp.premium)


class IPOEvent(models.Model):
    """IPO timeline events — used by calendar & detail pages."""

    class EventType(models.TextChoices):
        DRHP_FILED = "drhp_filed", "DRHP Filed"
        RHP_FILED = "rhp_filed", "RHP Filed"
        OPEN = "open", "IPO Opens"
        CLOSE = "close", "IPO Closes"
        ALLOTMENT = "allotment", "Allotment"
        REFUND = "refund", "Refund Initiation"
        DEMAT_CREDIT = "demat_credit", "Demat Credit"
        LISTING = "listing", "Listing"
        WITHDRAW = "withdraw", "Withdrawn"
        POSTPONE = "postpone", "Postponed"

    ipo = models.ForeignKey(IPO, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=20, choices=EventType.choices)
    event_date = models.DateField()
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["event_date"]
        unique_together = [("ipo", "event_type")]

    def __str__(self):
        return f"{self.ipo.name} — {self.get_event_type_display()} @ {self.event_date}"
