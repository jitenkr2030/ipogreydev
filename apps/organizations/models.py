"""
Organisation model — represents B2B customer company.
"""
from django.db import models
from django.conf import settings


class Organization(models.Model):
    """B2B customer organisation (enterprise customer, broker, fintech)."""

    class Type(models.TextChoices):
        INDIVIDUAL = "individual", "Individual"
        STARTUP = "startup", "Startup"
        SME = "sme", "SME Business"
        ENTERPRISE = "enterprise", "Enterprise"
        BROKER = "broker", "Stock Broker"
        FINTECH = "fintech", "Fintech Company"
        RESEARCH = "research", "Research Firm"
        PUBLISHER = "publisher", "Publisher / Media"
        INSTITUTION = "institution", "Institution"

    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=255, blank=True)
    type = models.CharField(max_length=20, choices=Type.choices, default=Type.STARTUP)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=120, blank=True)
    domain_whitelist = models.TextField(
        blank=True,
        help_text="Comma-separated domains allowed to join this org",
    )
    gstin = models.CharField(max_length=20, blank=True)
    pan = models.CharField(max_length=12, blank=True)
    address_line = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=120, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    country = models.CharField(max_length=80, default="India")
    logo = models.URLField(blank=True)

    # Subscription
    plan = models.ForeignKey(
        "billing.Plan",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="orgs",
    )
    custom_api_limit = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Overrides plan default if set",
    )
    sla_tier = models.CharField(max_length=40, default="standard")

    is_active = models.BooleanField(default=True)
    is_whitelabel = models.BooleanField(default=False)
    whitelabel_brand_name = models.CharField(max_length=120, blank=True)
    whitelabel_primary_color = models.CharField(max_length=20, default="#1f2937")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        return self.members.count()

    @property
    def active_members(self):
        return self.members.filter(is_active=True)
