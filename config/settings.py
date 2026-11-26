"""
Django settings for IPOGrey — India's IPO Market Intelligence & Data API Infrastructure.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "IPOGREY_SECRET_KEY",
    "django-insecure-ipogrey-dev-key-change-in-production-9876543210",
)

DEBUG = os.environ.get("IPOGREY_DEBUG", "true").lower() == "true"

ALLOWED_HOSTS = ["*"]

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    # 3rd-party
    "rest_framework",
    "rest_framework.authtoken",
    "drf_spectacular",
    "django_filters",
    "corsheaders",

    # IPOGrey apps
    "apps.accounts",
    "apps.organizations",
    "apps.companies",
    "apps.ipos",
    "apps.grey_market",
    "apps.subscriptions",
    "apps.allotments",
    "apps.listings",
    "apps.ipo_calendar",
    "apps.analytics",
    "apps.data_mgmt",
    "apps.api_platform",
    "apps.watchlists",
    "apps.billing",
    "apps.crm",
    "apps.reports",
    "apps.core",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.AuditMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context.global_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database (SQLite for sandbox; swap to Postgres for prod)
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static & Media
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# DRF
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
        "apps.api_platform.authentication.APIKeyAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": (
        "apps.api_platform.throttling.APIKeyRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "api_key": "1000/hour",
        "anon": "60/hour",
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "IPOGrey API",
    "DESCRIPTION": "India's IPO Market Intelligence & Data API Infrastructure. "
                   "Programmatic access to Mainboard & SME IPO data, grey market premiums, "
                   "subscription numbers, listings and analytics.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "CONTACT": {"name": "IPOGrey API Support", "email": "api@ipogrey.in"},
    "LICENSE": {"name": "Commercial — see T&Cs"},
    "TAGS": [
        {"name": "IPOs", "description": "Mainboard & SME IPO records"},
        {"name": "Grey Market", "description": "GMP, Kostak & Subject to Sauda"},
        {"name": "Subscription", "description": "Live & historical subscription"},
        {"name": "Allotments", "description": "Allotment & registrar info"},
        {"name": "Listings", "description": "Listing price & performance"},
        {"name": "Companies", "description": "Issuer company database"},
        {"name": "Calendar", "description": "IPO events calendar"},
        {"name": "Analytics", "description": "Market-wide research indicators"},
        {"name": "Account", "description": "User account & API keys"},
    ],
}

# ---------------------------------------------------------------------------
# CORS (open for dev; lock down in prod)
# ---------------------------------------------------------------------------
CORS_ALLOW_ALL_ORIGINS = True

# ---------------------------------------------------------------------------
# Site
# ---------------------------------------------------------------------------
SITE_NAME = "IPOGrey"
SITE_TAGLINE = "India's IPO Market Intelligence & Data API Infrastructure"
SITE_BRAND_SHORT = "IPOGrey"

LOGIN_URL = "/auth/login/"
LOGIN_REDIRECT_URL = "/dashboard/"
LOGOUT_REDIRECT_URL = "/"

# Email (console backend for sandbox)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "no-reply@ipogrey.in"

# Razorpay placeholder keys (sandbox mode)
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "rzp_test_XXXXXXXX")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "XXXXXXXX")
RAZORPAY_ENABLED = False  # set True in prod after key setup

# Cache
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "ipogrey-dev",
    }
}

#try simplejwt import; if not installed, install silently
try:
    import rest_framework_simplejwt  # noqa
except ImportError:
    import subprocess
    subprocess.run(["pip", "install", "--quiet", "djangorestframework-simplejwt"])
