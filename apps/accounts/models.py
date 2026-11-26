"""
User model with role-based access (spec §19, §20).
"""
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom manager — email is the username field."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class Role(models.TextChoices):
    SUPER_ADMIN = "super_admin", "Super Admin"
    PLATFORM_ADMIN = "platform_admin", "Platform Administrator"
    DATA_MANAGER = "data_manager", "Data Manager"
    DATA_ANALYST = "data_analyst", "Data Analyst"
    DATA_VERIFICATION = "data_verification", "Data Verification Officer"
    RESEARCH_ANALYST = "research_analyst", "Research Analyst"
    SALES_MANAGER = "sales_manager", "Sales Manager"
    CUSTOMER_SUPPORT = "customer_support", "Customer Support"
    ENTERPRISE_ADMIN = "enterprise_admin", "Enterprise Administrator"
    DEVELOPER = "developer", "Developer"
    USER = "user", "Customer / Investor"


class User(AbstractUser):
    """
    Custom user with role, phone, organisation, and Indian-context fields.
    Username is overridden to be the email.
    """

    # Make email the username
    username = None
    email = models.EmailField("Email address", unique=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    # Profile
    role = models.CharField(
        max_length=30, choices=Role.choices, default=Role.USER
    )
    phone = models.CharField(max_length=20, blank=True)
    organisation = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="members",
    )
    job_title = models.CharField(max_length=120, blank=True)
    city = models.CharField(max_length=120, blank=True)
    gstin = models.CharField(max_length=20, blank=True, help_text="GSTIN for invoicing")
    avatar = models.URLField(blank=True)

    # Status
    is_verified = models.BooleanField(default=False)
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = models.CharField(max_length=64, blank=True)

    # Notification preferences
    notify_email = models.BooleanField(default=True)
    notify_sms = models.BooleanField(default=False)
    notify_whatsapp = models.BooleanField(default=False)
    notify_push = models.BooleanField(default=True)

    # Subscription
    plan = models.ForeignKey(
        "billing.Plan",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="subscribers",
    )
    plan_renewal_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.get_full_name() or self.email} ({self.get_role_display()})"

    @property
    def display_name(self):
        full = self.get_full_name()
        return full if full else self.email.split("@")[0]

    @property
    def is_staff_role(self):
        return self.role in {
            Role.SUPER_ADMIN, Role.PLATFORM_ADMIN,
            Role.DATA_MANAGER, Role.DATA_ANALYST,
            Role.DATA_VERIFICATION, Role.RESEARCH_ANALYST,
            Role.SALES_MANAGER, Role.CUSTOMER_SUPPORT,
        }

    @property
    def is_enterprise(self):
        return self.role == Role.ENTERPRISE_ADMIN
