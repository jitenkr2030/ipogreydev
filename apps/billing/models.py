"""Billing models — plans, subscriptions, invoices (spec §17)."""
from django.db import models
from django.conf import settings


class Plan(models.Model):
    """Subscription plan (spec §17.1)."""

    class Cycle(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        YEARLY = "yearly", "Yearly"
        LIFETIME = "lifetime", "Lifetime"

    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    yearly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    cycle = models.CharField(
        max_length=10, choices=Cycle.choices, default=Cycle.MONTHLY,
    )

    # Limits
    api_calls_per_month = models.PositiveIntegerField(default=100)
    api_calls_per_day = models.PositiveIntegerField(default=10)
    history_months = models.PositiveIntegerField(default=3)
    widget_count = models.PositiveIntegerField(default=0)
    webhook_count = models.PositiveIntegerField(default=0)
    whitelabel = models.BooleanField(default=False)
    dedicated_feeds = models.BooleanField(default=False)
    sla_tier = models.CharField(max_length=40, default="standard")

    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "monthly_price"]

    def __str__(self):
        return self.name

    @property
    def price_display(self):
        if self.monthly_price == 0:
            return "Free"
        return f"₹{int(self.monthly_price):,}/mo"

    @property
    def yearly_price_display(self):
        if self.yearly_price == 0:
            return "—"
        return f"₹{int(self.yearly_price):,}/yr"


class Subscription(models.Model):
    """Active customer subscription (spec §17.2)."""

    class Status(models.TextChoices):
        TRIAL = "trial", "Trial"
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past Due"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    organisation = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="subscriptions",
    )
    plan = models.ForeignKey(
        Plan, on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.ACTIVE,
    )
    cycle = models.CharField(
        max_length=10, choices=Plan.Cycle.choices, default=Plan.Cycle.MONTHLY,
    )
    started_at = models.DateField()
    current_period_start = models.DateField()
    current_period_end = models.DateField()
    cancelled_at = models.DateField(null=True, blank=True)
    trial_ends_at = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email} — {self.plan.name} ({self.status})"


class Invoice(models.Model):
    """Generated invoice for a subscription (spec §17.2)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SENT = "sent", "Sent"
        PAID = "paid", "Paid"
        OVERDUE = "overdue", "Overdue"
        VOID = "void", "Void"

    subscription = models.ForeignKey(
        Subscription, on_delete=models.CASCADE,
        related_name="invoices",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="invoices",
    )
    number = models.CharField(max_length=40, unique=True)
    issue_date = models.DateField()
    due_date = models.DateField()
    period_start = models.DateField()
    period_end = models.DateField()

    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_pct = models.DecimalField(max_digits=5, decimal_places=2, default=18)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    customer_name = models.CharField(max_length=255)
    customer_email = models.EmailField()
    customer_gstin = models.CharField(max_length=20, blank=True)
    customer_address = models.TextField(blank=True)

    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.DRAFT,
    )
    razorpay_order_id = models.CharField(max_length=80, blank=True)
    razorpay_payment_id = models.CharField(max_length=80, blank=True)
    razorpay_signature = models.CharField(max_length=200, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.number} — {self.customer_name} — ₹{self.total_amount}"


class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True)
    description = models.CharField(max_length=255, blank=True)
    discount_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
    )
    discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
    )
    max_redemptions = models.PositiveIntegerField(null=True, blank=True)
    redemptions = models.PositiveIntegerField(default=0)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code
