"""Data ops dashboard — collection jobs & validation queue (spec §10, §19)."""
from django.shortcuts import render, redirect
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from apps.data_mgmt.models import CollectionJob, ValidationQueue
from apps.grey_market.models import DataSource


def data_dashboard(request: HttpRequest) -> HttpResponse:
    """Data ops dashboard."""
    jobs = CollectionJob.objects.all()[:50]
    sources = DataSource.objects.all()
    pending = ValidationQueue.objects.filter(status="pending").order_by("-created_at")[:30]
    approved_today = ValidationQueue.objects.filter(
        status="approved", reviewed_at__date=timezone.now().date(),
    ).count()
    return render(request, "data_mgmt/dashboard.html", {
        "jobs": jobs,
        "sources": sources,
        "pending": pending,
        "stats": {
            "sources": sources.count(),
            "active_sources": sources.filter(is_active=True).count(),
            "pending": pending.count(),
            "approved_today": approved_today,
        },
    })


@login_required
def approve_validation(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("/data/")
    v = ValidationQueue.objects.filter(pk=pk).first()
    if not v:
        messages.error(request, "Validation record not found.")
        return redirect("/data/")
    if not request.user.is_staff_role:
        messages.error(request, "Permission denied.")
        return redirect("/data/")
    action = request.POST.get("action", "approve")
    v.reviewed_by = request.user
    v.reviewed_at = timezone.now()
    v.notes = request.POST.get("notes", "")
    if action == "approve":
        v.status = ValidationQueue.Status.APPROVED
        messages.success(request, "Record approved.")
    elif action == "reject":
        v.status = ValidationQueue.Status.REJECTED
        messages.success(request, "Record rejected.")
    else:
        v.status = ValidationQueue.Status.FLAGGED
    v.save()
    return redirect("/data/")
