"""
Company models — issuer company profiles (spec §2.3).
"""
from django.db import models


class Industry(models.Model):
    """Industry / sector classification."""

    name = models.CharField(max_length=120, unique=True)
    sector = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "industries"

    def __str__(self):
        return self.name


class Company(models.Model):
    """Issuer company — the entity raising capital through an IPO."""

    class Exchange(models.TextChoices):
        BSE = "BSE", "BSE"
        NSE = "NSE", "NSE"
        BOTH = "BOTH", "BSE + NSE"
        BSE_SME = "BSE_SME", "BSE SME"
        NSE_EMERGE = "NSE_EMERGE", "NSE Emerge"

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    legal_name = models.CharField(max_length=255, blank=True)
    logo = models.URLField(blank=True)
    website = models.URLField(blank=True)

    industry = models.ForeignKey(
        Industry, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="companies",
    )
    sector = models.CharField(max_length=120, blank=True)
    sub_sector = models.CharField(max_length=120, blank=True)

    business_description = models.TextField(blank=True)
    business_activities = models.TextField(blank=True)

    # Registration details
    incorporation_date = models.DateField(null=True, blank=True)
    cin = models.CharField(max_length=21, blank=True, help_text="Corporate Identity Number")
    pan = models.CharField(max_length=12, blank=True)
    isin = models.CharField(max_length=16, blank=True)

    registered_office = models.TextField(blank=True)
    corporate_office = models.TextField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=120, blank=True)
    pincode = models.CharField(max_length=10, blank=True)

    # Listing exchange(s)
    exchange = models.CharField(
        max_length=20, choices=Exchange.choices, default=Exchange.BOTH,
    )

    # Documents (URLs)
    drhp_url = models.URLField(blank=True, help_text="Draft Red Herring Prospectus")
    rhp_url = models.URLField(blank=True, help_text="Red Herring Prospectus")
    prospectus_url = models.URLField(blank=True)

    competitors = models.TextField(
        blank=True,
        help_text="Comma-separated list of competitor company names",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base = slugify(self.name)
            slug = base
            i = 1
            while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{i}"
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Promoter(models.Model):
    """Company promoter / significant shareholder."""

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE,
        related_name="promoters",
    )
    name = models.CharField(max_length=255)
    designation = models.CharField(max_length=120, blank=True)
    din = models.CharField(max_length=11, blank=True, help_text="Director Identification Number")
    holding_percentage = models.DecimalField(
        max_digits=6, decimal_places=2, default=0,
    )
    background = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} — {self.company.name}"


class ManagementPersonnel(models.Model):
    """Key managerial personnel."""

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE,
        related_name="management",
    )
    name = models.CharField(max_length=255)
    designation = models.CharField(max_length=120)
    age = models.PositiveIntegerField(null=True, blank=True)
    qualification = models.CharField(max_length=255, blank=True)
    experience_years = models.PositiveIntegerField(null=True, blank=True)
    brief = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.designation}) — {self.company.name}"


class FinancialRecord(models.Model):
    """Historical financials — revenue, profit, balance sheet items (spec §2.3)."""

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE,
        related_name="financials",
    )
    period = models.CharField(max_length=20, help_text="e.g. FY2023, FY2022, Mar-23")
    period_end_date = models.DateField(null=True, blank=True)

    revenue = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    revenue_growth_pct = models.DecimalField(
        max_digits=8, decimal_places=2, default=0,
    )
    ebitda = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    ebitda_margin_pct = models.DecimalField(
        max_digits=8, decimal_places=2, default=0,
    )
    profit_after_tax = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    pat_margin_pct = models.DecimalField(
        max_digits=8, decimal_places=2, default=0,
    )
    total_assets = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_liabilities = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_debt = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net_worth = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    eps = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    nav = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pe_ratio = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, blank=True,
        help_text="Computed from issue price",
    )
    roce_pct = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    roe_pct = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta:
        ordering = ["-period_end_date"]
        unique_together = [("company", "period")]

    def __str__(self):
        return f"{self.company.name} — {self.period}"


class RiskFactor(models.Model):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE,
        related_name="risk_factors",
    )
    category = models.CharField(max_length=80, blank=True)
    summary = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    severity = models.CharField(
        max_length=20, choices=[("low","Low"),("medium","Medium"),("high","High")],
        default="medium",
    )

    def __str__(self):
        return f"{self.company.name}: {self.summary[:60]}"
