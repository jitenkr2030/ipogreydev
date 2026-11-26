"""Companies app — public views for issuer company database."""
from django.shortcuts import render, get_object_or_404
from django.http import HttpRequest, HttpResponse

from apps.companies.models import Company


def company_list(request: HttpRequest) -> HttpResponse:
    q = request.GET.get("q", "").strip()
    qs = Company.objects.select_related("industry")
    if q:
        qs = qs.filter(name__icontains=q)
    qs = qs.order_by("name")
    return render(request, "companies/list.html", {
        "companies": qs,
        "q": q,
    })


def company_detail(request: HttpRequest, slug: str) -> HttpResponse:
    company = get_object_or_404(Company, slug=slug)
    financials = company.financials.order_by("-period_end_date")
    promoters = company.promoters.all()
    management = company.management.all()
    risks = company.risk_factors.all()
    ipos = company.ipos.all()
    return render(request, "companies/detail.html", {
        "company": company,
        "financials": financials,
        "promoters": promoters,
        "management": management,
        "risks": risks,
        "ipos": ipos,
    })
