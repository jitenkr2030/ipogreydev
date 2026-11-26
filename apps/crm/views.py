"""CRM views — B2B pipeline & support tickets (spec §18)."""
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum

from apps.crm.models import Lead, Deal, SupportTicket, TicketReply, Contract, Contact


def crm_overview(request: HttpRequest) -> HttpResponse:
    """CRM overview / enterprise solutions page."""
    leads = Lead.objects.all()
    deals = Deal.objects.all()
    tickets = SupportTicket.objects.filter(status__in=["open", "in_progress", "waiting"])
    contracts = Contract.objects.all()
    pipeline_value = deals.filter(stage__in=["demo","proposal","negotiation"]).aggregate(s=Sum("value"))["s"] or 0
    won_value = deals.filter(stage="closed_won").aggregate(s=Sum("value"))["s"] or 0
    return render(request, "crm/overview.html", {
        "stats": {
            "leads": leads.count(),
            "open_deals": deals.filter(stage__in=["demo","proposal","negotiation"]).count(),
            "pipeline_value": float(pipeline_value),
            "won_value": float(won_value),
            "contracts": contracts.count(),
            "open_tickets": tickets.count(),
        },
        "leads": leads.order_by("-created_at")[:10],
        "deals": deals.order_by("-created_at")[:10],
        "tickets": tickets.order_by("-created_at")[:10],
    })


@login_required
def leads_list(request: HttpRequest) -> HttpResponse:
    qs = Lead.objects.select_related("assigned_to", "organisation")
    stage = request.GET.get("stage")
    if stage and stage in dict(Lead._meta.get_field("stage").choices):
        qs = qs.filter(stage=stage)
    qs = qs.order_by("-created_at")
    return render(request, "crm/leads.html", {
        "leads": qs,
        "stage": stage,
        "stages": Lead._meta.get_field("stage").choices,
    })


@login_required
def lead_create(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return render(request, "crm/lead_form.html", {"lead": None})
    lead = Lead.objects.create(
        name=request.POST.get("name", "").strip(),
        email=request.POST.get("email", "").strip(),
        phone=request.POST.get("phone", "").strip(),
        company=request.POST.get("company", "").strip(),
        designation=request.POST.get("designation", "").strip(),
        city=request.POST.get("city", "").strip(),
        source=request.POST.get("source", "website"),
        stage=request.POST.get("stage", "new"),
        interest=request.POST.get("interest", "").strip(),
        notes=request.POST.get("notes", "").strip(),
        est_value=request.POST.get("est_value") or 0,
        assigned_to=request.user,
    )
    messages.success(request, f"Lead {lead.name} created.")
    return redirect("/crm/leads/")


@login_required
def lead_update_stage(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("/crm/leads/")
    lead = get_object_or_404(Lead, pk=pk)
    stage = request.POST.get("stage")
    if stage in dict(Lead._meta.get_field("stage").choices):
        lead.stage = stage
        lead.save()
        messages.success(request, f"Lead moved to {lead.get_stage_display()}.")
    return redirect("/crm/leads/")


@login_required
def deals_list(request: HttpRequest) -> HttpResponse:
    deals = Deal.objects.select_related("lead", "assigned_to").order_by("-created_at")
    return render(request, "crm/deals.html", {"deals": deals})


@login_required
def support_tickets(request: HttpRequest) -> HttpResponse:
    qs = SupportTicket.objects.select_related("user", "assigned_to").order_by("-created_at")
    status = request.GET.get("status")
    if status and status in dict(SupportTicket._meta.get_field("status").choices):
        qs = qs.filter(status=status)
    return render(request, "crm/support.html", {
        "tickets": qs,
        "status": status,
        "statuses": SupportTicket._meta.get_field("status").choices,
    })


@login_required
def ticket_detail(request: HttpRequest, pk: int) -> HttpResponse:
    ticket = get_object_or_404(SupportTicket, pk=pk)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            TicketReply.objects.create(
                ticket=ticket, author=request.user, body=body,
                is_internal=request.POST.get("internal") == "on",
            )
            if request.POST.get("resolve") == "on":
                from django.utils import timezone
                ticket.status = "resolved"
                ticket.resolved_at = timezone.now()
                ticket.save()
            messages.success(request, "Reply added.")
            return redirect(f"/crm/tickets/{pk}/")
    replies = ticket.replies.select_related("author").order_by("created_at")
    return render(request, "crm/ticket_detail.html", {
        "ticket": ticket,
        "replies": replies,
    })


@login_required
def new_support_ticket(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return render(request, "crm/ticket_form.html")
    ticket = SupportTicket.objects.create(
        user=request.user,
        subject=request.POST.get("subject", "").strip(),
        body=request.POST.get("body", "").strip(),
        priority=request.POST.get("priority", "normal"),
    )
    messages.success(request, f"Ticket #{ticket.id} created.")
    return redirect(f"/crm/tickets/{ticket.id}/")


@login_required
def contracts_list(request: HttpRequest) -> HttpResponse:
    contracts = Contract.objects.select_related("deal", "signed_by").order_by("-created_at")
    return render(request, "crm/contracts.html", {"contracts": contracts})
