"""Watchlist & notification models (spec §13)."""
from django.db import models
from django.conf import settings


class Watchlist(models.Model):
    """User's named IPO watchlist."""

    name = models.CharField(max_length=120)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="watchlists",
    )
    description = models.TextField(blank=True)
    color = models.CharField(max_length=20, default="#1f2937")
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = [("user", "name")]

    def __str__(self):
        return f"{self.user.email} — {self.name}"


class WatchlistItem(models.Model):
    watchlist = models.ForeignKey(
        Watchlist, on_delete=models.CASCADE,
        related_name="items",
    )
    ipo = models.ForeignKey(
        "ipos.IPO", on_delete=models.CASCADE,
        related_name="watchlist_items",
    )
    notes = models.TextField(blank=True)
    target_alert_pct = models.DecimalField(
        max_digits=8, decimal_places=2, default=10,
        help_text="Alert when GMP changes by this %",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("watchlist", "ipo")]
        ordering = ["-added_at"]


class Notification(models.Model):
    """In-app notification record (spec §13)."""

    class Channel(models.TextChoices):
        IN_APP = "in_app", "In-app"
        EMAIL = "email", "Email"
        SMS = "sms", "SMS"
        WHATSAPP = "whatsapp", "WhatsApp"
        PUSH = "push", "Push"
        WEBHOOK = "webhook", "Webhook"

    class Type(models.TextChoices):
        IPO_OPEN = "ipo_open", "IPO Open"
        IPO_CLOSE = "ipo_close", "IPO Closing Reminder"
        GMP_CHANGE = "gmp_change", "GMP Change"
        KOSTAK_CHANGE = "kostak_change", "Kostak Change"
        STS_CHANGE = "sts_change", "Subject to Sauda Change"
        ALLOTMENT = "allotment", "Allotment Update"
        LISTING = "listing", "Listing Reminder"
        SUBSCRIPTION_MILESTONE = "sub_milestone", "Subscription Milestone"
        SME_ALERT = "sme_alert", "SME IPO Alert"
        SYSTEM = "system", "System"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    channel = models.CharField(
        max_length=15, choices=Channel.choices, default=Channel.IN_APP,
    )
    type = models.CharField(max_length=20, choices=Type.choices)
    title = models.CharField(max_length=255)
    message = models.TextField()
    ipo = models.ForeignKey(
        "ipos.IPO", on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
        ]

    def __str__(self):
        return f"{self.user.email} — {self.type} — {self.title}"


class NotificationPreference(models.Model):
    """Per-user preferences for each notification type & channel."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_prefs",
    )
    on_ipo_open = models.BooleanField(default=True)
    on_ipo_close = models.BooleanField(default=True)
    on_gmp_change = models.BooleanField(default=True)
    on_gmp_threshold = models.DecimalField(
        max_digits=8, decimal_places=2, default=10,
        help_text="Notify when GMP changes by this %",
    )
    on_allotment = models.BooleanField(default=True)
    on_listing = models.BooleanField(default=True)
    on_subscription_milestone = models.BooleanField(default=True)
    on_sme_alert = models.BooleanField(default=False)

    channels = models.TextField(
        default="in_app,email",
        help_text="Comma-separated: in_app,email,sms,whatsapp,push",
    )

    def __str__(self):
        return f"Prefs for {self.user.email}"
