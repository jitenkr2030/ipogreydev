"""CRM models (spec §18)."""
from django.db import models
from django.conf import settings


class Lead(models.Model):
    """B2B sales lead (spec §18)."""

    class Source(models.TextChoices):
        WEBSITE = "website", "Website"
        DEMO_REQUEST = "demo", "Demo Request"
        API_SIGNUP = "api_signup", "API Signup"
        REFERRAL = "referral", "Referral"
        EVENT = "event", "Event / Conference"
        OUTBOUND = "outbound", "Outbound"
        OTHER = "other", "Other"

    class Stage(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        QUALIFIED = "qualified", "Qualified"
        DEMO = "demo", "Demo Scheduled"
        PROPOSAL = "proposal", "Proposal Sent"
        NEGOTIATION = "negotiation", "Negotiation"
        WON = "won", "Won"
        LOST = "lost", "Lost"

    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    company = models.CharField(max_length=255, blank=True)
    designation = models.CharField(max_length=120, blank=True)
    city = models.CharField(max_length=120, blank=True)
    source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.WEBSITE,
    )
    stage = models.CharField(
        max_length=20, choices=Stage.choices, default=Stage.NEW,
    )
    interest = models.CharField(max_length=255, blank=True, help_text="Plan or feature of interest")
    notes = models.TextField(blank=True)
    est_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="assigned_leads",
    )
    organisation = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.company}) — {self.stage}"


class Deal(models.Model):
    """Sales deal — track from lead to closed-won (spec §18)."""

    class Stage(models.TextChoices):
        DEMO = "demo", "Demo"
        PROPOSAL = "proposal", "Proposal"
        NEGOTIATION = "negotiation", "Negotiation"
        CLOSED_WON = "closed_won", "Closed Won"
        CLOSED_LOST = "closed_lost", "Closed Lost"

    lead = models.ForeignKey(
        Lead, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="deals",
    )
    name = models.CharField(max_length=255)
    value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    stage = models.CharField(
        max_length=20, choices=Stage.choices, default=Stage.DEMO,
    )
    close_date = models.DateField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="deals",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} — ₹{self.value} ({self.stage})"


class SupportTicket(models.Model):
    """Customer support ticket (spec §18, §19)."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        WAITING = "waiting", "Waiting on Customer"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    subject = models.CharField(max_length=255)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_tickets",
    )
    body = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.OPEN,
    )
    priority = models.CharField(
        max_length=15, choices=Priority.choices, default=Priority.NORMAL,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="assigned_tickets",
    )
    ipo = models.ForeignKey(
        "ipos.IPO", on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.id} {self.subject} ({self.status})"


class TicketReply(models.Model):
    ticket = models.ForeignKey(
        SupportTicket, on_delete=models.CASCADE,
        related_name="replies",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    body = models.TextField()
    is_internal = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class Contact(models.Model):
    """CRM contact (spec §18)."""

    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="contacts",
    )
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    designation = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.email})"


class Contract(models.Model):
    """Data licensing / enterprise contract (spec §18)."""

    deal = models.ForeignKey(
        Deal, on_delete=models.CASCADE,
        related_name="contracts",
    )
    contract_no = models.CharField(max_length=60, unique=True)
    customer_name = models.CharField(max_length=255)
    effective_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    terms = models.TextField(blank=True)
    signed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    document_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.contract_no} — {self.customer_name}"
