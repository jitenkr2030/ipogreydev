"""Data validation queue & collection jobs (spec §10)."""
from django.db import models


class CollectionJob(models.Model):
    """Scheduled data collection job (spec §10.1)."""

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    source = models.CharField(max_length=200)
    data_type = models.CharField(max_length=40, choices=[
        ("gmp", "GMP"), ("kostak", "Kostak"), ("subject_sauda", "Subject to Sauda"),
        ("ipo_master", "IPO Master"), ("subscription", "Subscription"),
        ("listing", "Listing"), ("company", "Company"),
    ])
    schedule = models.CharField(max_length=80, default="manual")
    last_run_at = models.DateTimeField(null=True, blank=True)
    next_run_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SCHEDULED,
    )
    records_collected = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.source} {self.data_type} {self.status}"


class ValidationQueue(models.Model):
    """Pending data records needing human verification (spec §10.2)."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        FLAGGED = "flagged", "Flagged"

    data_type = models.CharField(max_length=40)
    target_id = models.CharField(max_length=64)
    field_name = models.CharField(max_length=120)
    proposed_value = models.TextField()
    existing_value = models.TextField(blank=True)
    issue = models.CharField(max_length=255, blank=True, help_text="What's wrong")
    source = models.CharField(max_length=200, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="validations",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.data_type} #{self.target_id} {self.field_name} ({self.status})"
