"""
Account views — login, register, profile, role-based dashboard routers.
"""
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpRequest
from django.views.decorators.http import require_http_methods
from django.contrib import messages

from apps.accounts.models import User


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@require_http_methods(["GET", "POST"])
def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("/dashboard/")
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password", "")
        next_url = request.POST.get("next") or request.GET.get("next") or "/dashboard/"
        user = authenticate(request, username=email, password=password)
        if user is None:
            messages.error(request, "Invalid email or password.")
            return render(request, "accounts/login.html", {"email": email, "next": next_url})
        login(request, user)
        return redirect(next_url)
    return render(request, "accounts/login.html", {"next": request.GET.get("next", "/dashboard/")})


@require_http_methods(["GET", "POST"])
def register_view(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        first = request.POST.get("first_name", "").strip()
        last = request.POST.get("last_name", "").strip()
        password = request.POST.get("password", "")
        confirm = request.POST.get("confirm", "")
        role = request.POST.get("role", "user")
        phone = request.POST.get("phone", "").strip()
        if password != confirm:
            messages.error(request, "Passwords do not match.")
            return render(request, "accounts/register.html",
                          {"email": email, "first_name": first, "last_name": last, "phone": phone})
        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "An account with this email already exists.")
            return render(request, "accounts/register.html",
                          {"email": email, "first_name": first, "last_name": last, "phone": phone})
        if role not in dict(User._meta.get_field("role").choices):
            role = "user"
        user = User.objects.create_user(
            email=email, password=password,
            first_name=first, last_name=last,
            role=role, phone=phone,
            is_staff=(role in {"super_admin", "platform_admin"}),
        )
        login(request, user)
        messages.success(request, f"Welcome to IPOGrey, {user.display_name}!")
        return redirect("/dashboard/")
    return render(request, "accounts/register.html")


def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect("/")


# ---------------------------------------------------------------------------
# Dashboards (role-based)
# ---------------------------------------------------------------------------

@login_required
def investor_dashboard(request):
    """Investor dashboard — overview, upcoming IPOs, GMP, watchlist (spec §12.1)."""
    from apps.ipos.models import IPO
    from apps.grey_market.models import GMP
    from apps.watchlists.models import Watchlist

    upcoming = IPO.objects.filter(status="upcoming").order_by("open_date")[:6]
    open_ipos = IPO.objects.filter(status="open").order_by("close_date")[:6]
    listed_recent = IPO.objects.filter(status="listed").order_by("-listing_date")[:6]
    latest_gmps = (
        GMP.objects.select_related("ipo")
        .order_by("-observed_at")[:8]
    )
    my_watchlists = Watchlist.objects.filter(user=request.user)

    ctx = {
        "section": "dashboard",
        "upcoming": upcoming,
        "open_ipos": open_ipos,
        "listed_recent": listed_recent,
        "latest_gmps": latest_gmps,
        "my_watchlists": my_watchlists,
        "stats": {
            "total_ipos": IPO.objects.count(),
            "sme_ipos": IPO.objects.filter(ipo_type="sme").count(),
            "open": IPO.objects.filter(status="open").count(),
            "upcoming": IPO.objects.filter(status="upcoming").count(),
        },
    }
    return render(request, "dashboards/investor.html", ctx)


@login_required
def developer_dashboard(request):
    """Developer dashboard — API keys, usage, docs (spec §12.2)."""
    from apps.api_platform.models import APIKey, APIUsageLog, WebhookEndpoint
    keys = APIKey.objects.filter(user=request.user)
    usage_logs = APIUsageLog.objects.filter(api_key__user=request.user).order_by("-created_at")[:20]
    webhooks = WebhookEndpoint.objects.filter(user=request.user)
    ctx = {
        "section": "developer_dashboard",
        "api_keys": keys,
        "usage_logs": usage_logs,
        "webhooks": webhooks,
        "stats": {
            "total_keys": keys.count(),
            "active_keys": keys.filter(is_active=True).count(),
            "calls_30d": APIUsageLog.objects.filter(
                api_key__user=request.user
            ).count(),
        },
    }
    return render(request, "dashboards/developer.html", ctx)


@login_required
def enterprise_dashboard(request):
    """Enterprise dashboard — org, team, widgets (spec §12.3)."""
    org = request.user.organisation
    if not org:
        messages.info(request, "Your account is not linked to an organisation.")
    from apps.organizations.models import Organization
    from apps.api_platform.models import WidgetConfig
    members = org.members.all() if org else []
    widgets = WidgetConfig.objects.filter(organisation=org) if org else []
    ctx = {
        "section": "enterprise_dashboard",
        "org": org,
        "members": members,
        "widgets": widgets,
    }
    return render(request, "dashboards/enterprise.html", ctx)


@login_required
def admin_dashboard(request):
    """Super admin / platform admin dashboard (spec §19)."""
    if not request.user.is_staff_role:
        messages.error(request, "Admin access required.")
        return redirect("/dashboard/")
    from apps.ipos.models import IPO
    from apps.accounts.models import User
    from apps.billing.models import Subscription
    from apps.crm.models import Lead, Deal
    from apps.core.models import AuditLog

    ctx = {
        "section": "admin_dashboard",
        "stats": {
            "users": User.objects.count(),
            "ipos": IPO.objects.count(),
            "leads": Lead.objects.count(),
            "open_deals": Deal.objects.filter(stage__in=["negotiation", "demo", "proposal"]).count(),
            "subscriptions": Subscription.objects.filter(status="active").count(),
        },
        "recent_audit": AuditLog.objects.select_related("actor").order_by("-created_at")[:15],
        "recent_users": User.objects.order_by("-date_joined")[:10],
    }
    return render(request, "dashboards/admin.html", ctx)
