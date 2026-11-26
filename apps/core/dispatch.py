"""
Webhook delivery & notification dispatch (spec §13).

Provides helper functions that other apps call when interesting events happen.
For webhook delivery, uses requests (if installed) or urllib as fallback.
In production, replace synchronous delivery with Celery tasks.
"""
import json
import hashlib
import hmac
import logging
from typing import Dict, Any, Optional

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone

logger = logging.getLogger(__name__)

# Try to import requests for nicer HTTP; fall back to urllib
try:
    import requests
    HAVE_REQUESTS = True
except ImportError:
    import urllib.request
    import urllib.error
    HAVE_REQUESTS = False


def _compute_signature(secret: str, payload: bytes) -> str:
    """Compute HMAC-SHA256 signature of payload using secret."""
    if not secret:
        return ""
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def deliver_webhook(event_type: str, payload: Dict[str, Any], user=None) -> int:
    """Deliver an event to all matching active webhooks for a user.

    Returns number of successful deliveries.
    """
    from apps.api_platform.models import WebhookEndpoint, WebhookDelivery
    qs = WebhookEndpoint.objects.filter(is_active=True)
    if user:
        qs = qs.filter(user=user)
    success_count = 0
    body = json.dumps({
        "event": event_type,
        "payload": payload,
        "timestamp": timezone.now().isoformat(),
    }, default=str).encode("utf-8")

    for webhook in qs:
        # Check event filter
        if webhook.event_types.strip():
            subscribed = [t.strip() for t in webhook.event_types.split(",")]
            if event_type not in subscribed:
                continue

        signature = _compute_signature(webhook.secret, body)
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "IPOGrey-Webhook/1.0",
            "X-IPOGrey-Event": event_type,
            "X-IPOGrey-Signature": signature,
        }

        status_code = None
        response_body = ""
        delivered_at = None
        success = False

        try:
            if HAVE_REQUESTS:
                r = requests.post(webhook.url, data=body, headers=headers, timeout=10)
                status_code = r.status_code
                response_body = r.text[:1000]
                success = 200 <= r.status_code < 300
            else:
                req = urllib.request.Request(webhook.url, data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=10) as resp:
                    status_code = resp.status
                    response_body = resp.read(1000).decode("utf-8", errors="replace")
                    success = 200 <= status_code < 300
            delivered_at = timezone.now()
            if success:
                success_count += 1
            else:
                webhook.failure_count += 1
                webhook.save(update_fields=["failure_count"])
        except Exception as e:
            response_body = f"Error: {type(e).__name__}: {str(e)[:200]}"
            webhook.failure_count += 1
            webhook.save(update_fields=["failure_count"])
            logger.warning("Webhook delivery failed for %s: %s", webhook.url, e)

        webhook.last_delivery_at = delivered_at
        webhook.last_status = status_code
        webhook.save(update_fields=["last_delivery_at", "last_status"])

        WebhookDelivery.objects.create(
            webhook=webhook,
            event_type=event_type,
            payload={"event": event_type, "data": payload},
            status_code=status_code,
            response_body=response_body,
            delivered_at=delivered_at,
            success=success,
        )

    return success_count


# ---------------------------------------------------------------------------
# Notification dispatch (spec §13)
# ---------------------------------------------------------------------------

def create_notification(
    user,
    type_: str,
    title: str,
    message: str,
    ipo=None,
    metadata: Optional[Dict] = None,
    channels: Optional[list] = None,
):
    """Create a notification & dispatch via configured channels.

    Args:
        user: User instance
        type_: Notification.Type value
        title: short title
        message: longer body
        ipo: optional related IPO
        metadata: extra JSON data
        channels: list of channels to use; defaults from user prefs
    """
    from apps.watchlists.models import Notification, NotificationPreference

    # Determine channels
    if channels is None:
        prefs, _ = NotificationPreference.objects.get_or_create(user=user)
        channels = [c.strip() for c in prefs.channels.split(",") if c.strip()]
        if not channels:
            channels = ["in_app"]

    notif = Notification.objects.create(
        user=user, type=type_, title=title, message=message,
        ipo=ipo, metadata=metadata or {},
        channel=channels[0] if channels else "in_app",
    )

    # Dispatch via each channel
    for ch in channels:
        if ch == "in_app":
            continue  # already stored
        if ch == "email" and getattr(user, "notify_email", True):
            try:
                send_mail(
                    subject=f"[IPOGrey] {title}",
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
                notif.delivered_at = timezone.now()
                notif.save(update_fields=["delivered_at"])
            except Exception as e:
                logger.warning("Email dispatch failed for %s: %s", user.email, e)
        elif ch == "sms" and getattr(user, "notify_sms", False):
            # Stub: integrate with Twilio / MSG91 / Gupshup
            logger.info("SMS dispatch (stub) for %s: %s", user.phone, title)
        elif ch == "whatsapp" and getattr(user, "notify_whatsapp", False):
            # Stub: integrate with WhatsApp Business API
            logger.info("WhatsApp dispatch (stub) for %s: %s", user.phone, title)
        elif ch == "push":
            # Stub: integrate with FCM / OneSignal
            logger.info("Push notification (stub) for %s: %s", user.email, title)
        elif ch == "webhook":
            deliver_webhook(
                f"notification.{type_}",
                {"title": title, "message": message, "user": user.email},
                user=user,
            )

    return notif


# ---------------------------------------------------------------------------
# Convenience dispatchers for common events
# ---------------------------------------------------------------------------

def notify_ipo_open(ipo):
    """Fire when an IPO opens for subscription."""
    from apps.watchlists.models import WatchlistItem
    items = WatchlistItem.objects.filter(ipo=ipo).select_related("user")
    for item in items:
        create_notification(
            user=item.user,
            type_="ipo_open",
            title=f"IPO Open: {ipo.name}",
            message=f"{ipo.name} is now open for subscription. "
                    f"Price band: {ipo.price_band_display}. "
                    f"Closes on {ipo.close_date}.",
            ipo=ipo,
        )
    deliver_webhook("ipo.open", {
        "ipo_id": ipo.id, "name": ipo.name, "slug": ipo.slug,
        "price_band": str(ipo.price_band_display),
        "open_date": ipo.open_date.isoformat() if ipo.open_date else None,
        "close_date": ipo.close_date.isoformat() if ipo.close_date else None,
    })


def notify_ipo_close(ipo):
    """Fire when an IPO is about to close."""
    from apps.watchlists.models import WatchlistItem
    items = WatchlistItem.objects.filter(ipo=ipo).select_related("user")
    for item in items:
        create_notification(
            user=item.user,
            type_="ipo_close",
            title=f"IPO Closing Reminder: {ipo.name}",
            message=f"{ipo.name} closes today. Last chance to apply.",
            ipo=ipo,
        )


def notify_gmp_change(ipo, old_value, new_value):
    """Fire when GMP moves significantly."""
    from apps.watchlists.models import WatchlistItem
    if not old_value or not new_value:
        return
    change_pct = abs((float(new_value) - float(old_value)) / float(old_value) * 100) if float(old_value) else 0
    items = WatchlistItem.objects.filter(ipo=ipo).select_related("user")
    for item in items:
        # Check user's threshold
        threshold = float(item.target_alert_pct or 10)
        if change_pct >= threshold:
            direction = "up" if new_value > old_value else "down"
            create_notification(
                user=item.user,
                type_="gmp_change",
                title=f"GMP {direction.upper()}: {ipo.name}",
                message=f"GMP for {ipo.name} moved from ₹{old_value} to ₹{new_value} "
                        f"({change_pct:.1f}% {direction}).",
                ipo=ipo,
                metadata={"old": str(old_value), "new": str(new_value), "change_pct": change_pct},
            )
    deliver_webhook("gmp.change", {
        "ipo_id": ipo.id, "name": ipo.name, "slug": ipo.slug,
        "old_value": str(old_value), "new_value": str(new_value),
        "change_pct": round(change_pct, 2),
    })


def notify_allotment_update(ipo):
    """Fire when allotment is finalized."""
    from apps.watchlists.models import WatchlistItem
    items = WatchlistItem.objects.filter(ipo=ipo).select_related("user")
    for item in items:
        create_notification(
            user=item.user,
            type_="allotment",
            title=f"Allotment Update: {ipo.name}",
            message=f"Allotment for {ipo.name} has been finalized. "
                    f"Check your application status with the registrar.",
            ipo=ipo,
        )


def notify_listing(ipo):
    """Fire when an IPO lists on the exchange."""
    from apps.watchlists.models import WatchlistItem
    items = WatchlistItem.objects.filter(ipo=ipo).select_related("user")
    for item in items:
        create_notification(
            user=item.user,
            type_="listing",
            title=f"Listing Today: {ipo.name}",
            message=f"{ipo.name} is listing today on {ipo.get_exchange_display()}. "
                    f"Issue price: ₹{ipo.price_band_high:g}.",
            ipo=ipo,
        )
