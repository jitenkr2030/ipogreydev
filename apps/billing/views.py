"""Billing views — plans, subscription, invoices (spec §17)."""
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from apps.billing.models import Plan, Subscription, Invoice, Coupon


def plans_view(request: HttpRequest) -> HttpResponse:
    """Pricing & plans page (spec §17.1)."""
    plans = Plan.objects.filter(is_active=True).order_by("sort_order", "monthly_price")
    return render(request, "billing/plans.html", {"plans": plans})


@login_required
def my_subscription(request: HttpRequest) -> HttpResponse:
    """Customer subscription management."""
    subs = Subscription.objects.filter(user=request.user).order_by("-current_period_end")
    invoices = Invoice.objects.filter(user=request.user).order_by("-issue_date")
    active = subs.filter(status__in=["trial", "active"]).first()
    return render(request, "billing/my_subscription.html", {
        "subscriptions": subs,
        "invoices": invoices,
        "active": active,
    })


@login_required
def subscribe(request: HttpRequest, plan_code: str) -> HttpResponse:
    if request.method != "POST":
        return redirect("/billing/plans/")
    plan = get_object_or_404(Plan, code=plan_code, is_active=True)
    today = timezone.now().date()
    cycle = request.POST.get("cycle", "monthly")
    if cycle not in ("monthly", "yearly"):
        cycle = "monthly"
    end = today + (timedelta(days=30) if cycle == "monthly" else timedelta(days=365))
    sub = Subscription.objects.create(
        user=request.user, plan=plan, cycle=cycle,
        status="active", started_at=today,
        current_period_start=today, current_period_end=end,
    )
    # Generate invoice
    amount = plan.monthly_price if cycle == "monthly" else plan.yearly_price
    gst = round(float(amount) * 0.18, 2)
    inv_no = f"IG-{today.strftime('%Y%m%d')}-{sub.id:04d}"
    Invoice.objects.create(
        subscription=sub, user=request.user, number=inv_no,
        issue_date=today, due_date=today + timedelta(days=7),
        period_start=today, period_end=end,
        amount=amount, gst_amount=gst,
        total_amount=float(amount) + gst,
        customer_name=request.user.get_full_name() or request.user.email,
        customer_email=request.user.email,
        customer_gstin=request.user.gstin,
        customer_address=f"{request.user.city}",
    )
    messages.success(request, f"Subscribed to {plan.name}. Invoice generated.")
    return redirect("/billing/subscription/")


@login_required
def cancel_subscription(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("/billing/subscription/")
    sub = get_object_or_404(Subscription, pk=pk, user=request.user)
    sub.status = "cancelled"
    sub.cancelled_at = timezone.now().date()
    sub.save()
    messages.success(request, "Subscription cancelled.")
    return redirect("/billing/subscription/")


@login_required
def invoice_detail(request: HttpRequest, number: str) -> HttpResponse:
    inv = get_object_or_404(Invoice, number=number, user=request.user)
    return render(request, "billing/invoice.html", {"invoice": inv})
