"""API platform models — keys, usage, webhooks, widgets (spec §11, §14)."""
import secrets
import hashlib

from django.db import models
from django.conf import settings


class APIKey(models.Model):
    """Developer API key for authentication & quota tracking (spec §11.4)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="api_keys",
    )
    name = models.CharField(max_length=120, help_text="Label for the key")
    key_prefix = models.CharField(max_length=12, default="ig_live_")
    key_hash = models.CharField(max_length=64, unique=True)
    last_four = models.CharField(max_length=4, default="****")

    is_active = models.BooleanField(default=True)
    is_sandbox = models.BooleanField(default=False)
    ip_whitelist = models.TextField(
        blank=True,
        help_text="Comma-separated list of allowed IPs",
    )

    # Quota
    daily_quota = models.PositiveIntegerField(default=1000)
    monthly_quota = models.PositiveIntegerField(default=30000)
    calls_today = models.PositiveIntegerField(default=0)
    calls_this_month = models.PositiveIntegerField(default=0)
    total_calls = models.PositiveBigIntegerField(default=0)

    last_used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} — {self.name} ({self.key_prefix}...{self.last_four})"

    @classmethod
    def generate_key(cls):
        """Generate a new API key — returns (raw_key, hash). Only the hash is stored."""
        raw = "ig_live_" + secrets.token_urlsafe(32)
        h = hashlib.sha256(raw.encode()).hexdigest()
        return raw, h

    @property
    def masked(self):
        return f"{self.key_prefix}...{self.last_four}"

    def check_ip_allowed(self, ip):
        if not self.ip_whitelist.strip():
            return True
        allowed = [x.strip() for x in self.ip_whitelist.split(",") if x.strip()]
        return ip in allowed


class APIUsageLog(models.Model):
    """Per-request log entry for analytics & billing."""

    api_key = models.ForeignKey(
        APIKey, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="usage_logs",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="api_usage",
    )
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=255)
    endpoint = models.CharField(max_length=120, blank=True)
    status_code = models.PositiveIntegerField(default=200)
    response_ms = models.PositiveIntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["api_key", "-created_at"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self):
        return f"{self.method} {self.path} → {self.status_code} @ {self.created_at:%Y-%m-%d %H:%M:%S}"


class WebhookEndpoint(models.Model):
    """Developer webhook config (spec §11.4)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="webhooks",
    )
    url = models.URLField()
    event_types = models.TextField(
        help_text="Comma-separated event types",
        default="gmp.change,ipo.open,ipo.close,allotment.update,listing.update",
    )
    is_active = models.BooleanField(default=True)
    secret = models.CharField(max_length=128, blank=True)
    last_delivery_at = models.DateTimeField(null=True, blank=True)
    last_status = models.PositiveIntegerField(null=True, blank=True)
    failure_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Webhook {self.url} ({self.user.email})"


class WebhookDelivery(models.Model):
    webhook = models.ForeignKey(
        WebhookEndpoint, on_delete=models.CASCADE,
        related_name="deliveries",
    )
    event_type = models.CharField(max_length=80)
    payload = models.JSONField(default=dict)
    status_code = models.PositiveIntegerField(null=True, blank=True)
    response_body = models.TextField(blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "webhook deliveries"


class WidgetConfig(models.Model):
    """White-label widget configuration (spec §14)."""

    class WidgetType(models.TextChoices):
        LATEST_GMP = "latest_gmp", "Latest GMP"
        UPCOMING_IPO = "upcoming_ipo", "Upcoming IPO"
        OPEN_IPO = "open_ipo", "Open IPO"
        SME_IPO = "sme_ipo", "SME IPO"
        CALENDAR = "calendar", "IPO Calendar"
        SUBSCRIPTION = "subscription", "Subscription"
        LISTING_PERF = "listing_perf", "Listing Performance"
        GMP_CHART = "gmp_chart", "Historical GMP Chart"
        COMPARISON = "comparison", "IPO Comparison"
        MARKET_OVERVIEW = "market_overview", "Market Overview"

    organisation = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="widgets",
        null=True, blank=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="widgets",
    )
    name = models.CharField(max_length=120)
    widget_type = models.CharField(
        max_length=30, choices=WidgetType.choices,
        default=WidgetType.LATEST_GMP,
    )
    brand_name = models.CharField(max_length=120, blank=True)
    brand_logo_url = models.URLField(blank=True)
    primary_color = models.CharField(max_length=20, default="#1f2937")
    accent_color = models.CharField(max_length=20, default="#10b981")
    font_family = models.CharField(max_length=120, default="Inter, sans-serif")
    theme = models.CharField(
        max_length=10, choices=[("light","Light"),("dark","Dark")],
        default="light",
    )
    width = models.PositiveIntegerField(default=320)
    height = models.PositiveIntegerField(default=240)
    refresh_seconds = models.PositiveIntegerField(default=300)
    allowed_domains = models.TextField(blank=True, help_text="Comma-separated domains")
    embed_token = models.CharField(max_length=64, unique=True)
    views_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_widget_type_display()})"

    def save(self, *args, **kwargs):
        if not self.embed_token:
            import secrets
            self.embed_token = secrets.token_urlsafe(24)
        super().save(*args, **kwargs)
