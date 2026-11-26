"""Developer portal — API key management HTML views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from apps.api_platform.models import APIKey, WebhookEndpoint, WidgetConfig, APIUsageLog


@login_required
def developer_portal(request: HttpRequest) -> HttpResponse:
    """Developer portal landing page (spec §11.4)."""
    keys = APIKey.objects.filter(user=request.user)
    usage = APIUsageLog.objects.filter(user=request.user).order_by("-created_at")[:30]
    webhooks = WebhookEndpoint.objects.filter(user=request.user)
    widgets = WidgetConfig.objects.filter(user=request.user)
    ctx = {
        "api_keys": keys,
        "usage_logs": usage,
        "webhooks": webhooks,
        "widgets": widgets,
        "stats": {
            "total_keys": keys.count(),
            "active_keys": keys.filter(is_active=True).count(),
            "calls_today": APIUsageLog.objects.filter(
                user=request.user, created_at__date=timezone.now().date(),
            ).count(),
            "calls_30d": APIUsageLog.objects.filter(user=request.user).count(),
        },
    }
    return render(request, "api_platform/portal.html", ctx)


@login_required
def create_api_key(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return redirect("/developers/")
    name = request.POST.get("name", "Default Key").strip() or "Default Key"
    sandbox = request.POST.get("sandbox") == "on"
    daily = request.POST.get("daily_quota") or "1000"
    try:
        daily = int(daily)
    except ValueError:
        daily = 1000
    raw, h = APIKey.generate_key()
    key = APIKey.objects.create(
        user=request.user, name=name, key_hash=h,
        last_four=raw[-4:], is_sandbox=sandbox,
        daily_quota=daily, monthly_quota=daily * 30,
        ip_whitelist=request.POST.get("ip_whitelist", ""),
    )
    messages.success(
        request,
        f"API key created. Save this now — it won't be shown again: {raw}",
    )
    return redirect("/developers/")


@login_required
def revoke_api_key(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("/developers/")
    key = get_object_or_404(APIKey, pk=pk, user=request.user)
    key.is_active = False
    key.revoked_at = timezone.now()
    key.save()
    messages.success(request, f"Key {key.masked} revoked.")
    return redirect("/developers/")


@login_required
def regenerate_api_key(request: HttpRequest, pk: int) -> HttpResponse:
    """Regenerate an API key — new raw key shown once via flash message."""
    if request.method != "POST":
        return redirect("/developers/")
    key = get_object_or_404(APIKey, pk=pk, user=request.user)
    raw, new_hash = APIKey.generate_key()
    key.key_hash = new_hash
    key.last_four = raw[-4:]
    key.last_used_at = None
    key.calls_today = 0
    key.calls_this_month = 0
    key.is_active = True
    key.revoked_at = None
    key.save()
    messages.success(
        request,
        f"Key regenerated. Save this now — it won't be shown again: {raw}",
    )
    return redirect("/developers/")


@login_required
def create_webhook(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return redirect("/developers/")
    url = request.POST.get("url", "").strip()
    events = request.POST.get("event_types", "gmp.change").strip()
    if not url:
        messages.error(request, "URL is required.")
        return redirect("/developers/")
    WebhookEndpoint.objects.create(
        user=request.user, url=url, event_types=events,
        secret=request.POST.get("secret", ""),
    )
    messages.success(request, "Webhook registered.")
    return redirect("/developers/")


@login_required
def create_widget(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return redirect("/developers/")
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, "Widget name required.")
        return redirect("/developers/")
    WidgetConfig.objects.create(
        user=request.user, name=name,
        organisation=request.user.organisation,
        widget_type=request.POST.get("widget_type", "latest_gmp"),
        brand_name=request.POST.get("brand_name", ""),
        brand_logo_url=request.POST.get("brand_logo_url", ""),
        primary_color=request.POST.get("primary_color", "#1f2937"),
        accent_color=request.POST.get("accent_color", "#10b981"),
        theme=request.POST.get("theme", "light"),
        width=int(request.POST.get("width", 320)),
        height=int(request.POST.get("height", 240)),
        refresh_seconds=int(request.POST.get("refresh_seconds", 300)),
        allowed_domains=request.POST.get("allowed_domains", ""),
    )
    messages.success(request, "Widget created. Use the embed token to display.")
    return redirect("/developers/")


def widget_embed(request: HttpRequest, token: str) -> HttpResponse:
    """Public widget embed page."""
    from django.shortcuts import get_object_or_404
    w = get_object_or_404(WidgetConfig, embed_token=token, is_active=True)
    w.views_count = (w.views_count or 0) + 1
    w.save(update_fields=["views_count"])
    # Pick sample data based on widget type
    from apps.ipos.models import IPO
    from apps.grey_market.models import GMP
    data = {"widget": w, "ipos": IPO.objects.filter(status="open")[:5]}
    if w.widget_type in ("latest_gmp", "gmp_chart"):
        data["gmps"] = GMP.objects.select_related("ipo").order_by("-observed_at")[:8]
    return render(request, "api_platform/widget_embed.html", data)
