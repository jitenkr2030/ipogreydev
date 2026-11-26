"""Watchlist views (spec §13)."""
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from apps.watchlists.models import Watchlist, WatchlistItem, Notification, NotificationPreference
from apps.ipos.models import IPO


@login_required
def my_watchlists(request: HttpRequest) -> HttpResponse:
    lists = Watchlist.objects.filter(user=request.user).prefetch_related("items__ipo")
    if not lists.exists():
        default = Watchlist.objects.create(
            user=request.user, name="My Watchlist",
            is_default=True,
        )
        lists = [default]
    return render(request, "watchlists/list.html", {"watchlists": lists})


@login_required
def create_watchlist(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return redirect("/watchlist/")
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, "Name required.")
        return redirect("/watchlist/")
    Watchlist.objects.create(
        user=request.user, name=name,
        description=request.POST.get("description", ""),
        color=request.POST.get("color", "#1f2937"),
    )
    messages.success(request, "Watchlist created.")
    return redirect("/watchlist/")


@login_required
def add_to_watchlist(request: HttpRequest, ipo_id: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("/watchlist/")
    ipo = get_object_or_404(IPO, pk=ipo_id)
    list_id = request.POST.get("watchlist_id")
    wl = get_object_or_404(Watchlist, pk=list_id, user=request.user)
    item, created = WatchlistItem.objects.get_or_create(
        watchlist=wl, ipo=ipo,
        defaults={
            "notes": request.POST.get("notes", ""),
            "target_alert_pct": request.POST.get("target_alert_pct", 10),
        },
    )
    if created:
        messages.success(request, f"Added {ipo.name} to {wl.name}.")
    else:
        messages.info(request, f"{ipo.name} is already in {wl.name}.")
    return redirect(request.META.get("HTTP_REFERER", "/watchlist/"))


@login_required
def remove_from_watchlist(request: HttpRequest, item_id: int) -> HttpResponse:
    item = get_object_or_404(WatchlistItem, pk=item_id, watchlist__user=request.user)
    item.delete()
    messages.success(request, "Removed from watchlist.")
    return redirect("/watchlist/")


@login_required
def delete_watchlist(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("/watchlist/")
    wl = get_object_or_404(Watchlist, pk=pk, user=request.user)
    if wl.is_default:
        messages.error(request, "Cannot delete the default watchlist.")
        return redirect("/watchlist/")
    wl.delete()
    messages.success(request, "Watchlist deleted.")
    return redirect("/watchlist/")


def notifications_list(request: HttpRequest) -> HttpResponse:
    if not request.user.is_authenticated:
        return redirect("/auth/login/?next=/notifications/")
    qs = Notification.objects.filter(user=request.user).order_by("-created_at")
    unread = qs.filter(is_read=False).count()
    notifs = qs[:50]
    return render(request, "watchlists/notifications.html", {
        "notifications": notifs,
        "unread": unread,
    })


@login_required
def mark_notification_read(request: HttpRequest, pk: int) -> HttpResponse:
    from django.http import JsonResponse
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.read_at = timezone.now()
    notif.save()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"ok": True})
    return redirect("/notifications/")


@login_required
def mark_all_read(request: HttpRequest) -> HttpResponse:
    Notification.objects.filter(user=request.user, is_read=False).update(
        is_read=True, read_at=timezone.now(),
    )
    messages.success(request, "All notifications marked as read.")
    return redirect("/notifications/")
