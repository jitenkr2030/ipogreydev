"""
Core public-facing views — home page, dashboard router, search, error handlers.
"""
from django.shortcuts import render, redirect
from django.http import HttpRequest, HttpResponse
from django.db.models import Q


def home_view(request):
    """Marketing-style landing page with quick stats and CTA."""
    from apps.ipos.models import IPO
    from apps.grey_market.models import GMP

    total_ipos = IPO.objects.count()
    open_ipos = IPO.objects.filter(status="open").count()
    upcoming_ipos = IPO.objects.filter(status="upcoming").count()
    listed_ipos = IPO.objects.filter(status="listed").count()
    latest_gmps = (
        GMP.objects.select_related("ipo")
        .order_by("-observed_at")[:8]
    )

    ctx = {
        "stats": {
            "total_ipos": total_ipos,
            "open_ipos": open_ipos,
            "upcoming_ipos": upcoming_ipos,
            "listed_ipos": listed_ipos,
        },
        "latest_gmps": latest_gmps,
    }
    return render(request, "home.html", ctx)


def dashboard_view(request):
    """Generic dashboard router — dispatches by role."""
    if not request.user.is_authenticated:
        return redirect("/auth/login/?next=/dashboard/")
    role = getattr(request.user, "role", "user")
    if role in ("super_admin", "platform_admin"):
        return redirect("/dashboard/admin/")
    if role == "developer":
        return redirect("/dashboard/developer/")
    if role == "enterprise_admin":
        return redirect("/dashboard/enterprise/")
    return redirect("/dashboard/investor/")


def health(request):
    return HttpResponse("ok", content_type="text/plain")


def search_view(request: HttpRequest) -> HttpResponse:
    """Global search across IPOs and companies."""
    q = request.GET.get("q", "").strip()
    ipos = []
    companies = []
    if len(q) >= 2:
        from apps.ipos.models import IPO
        from apps.companies.models import Company
        ipos = IPO.objects.filter(
            Q(name__icontains=q) | Q(symbol__icontains=q) |
            Q(company__name__icontains=q) | Q(sector__icontains=q)
        ).select_related("company")[:20]
        companies = Company.objects.filter(
            Q(name__icontains=q) | Q(sector__icontains=q) |
            Q(cin__icontains=q) | Q(isin__icontains=q)
        )[:20]
    return render(request, "search.html", {
        "q": q,
        "ipos": ipos,
        "companies": companies,
        "total_results": len(ipos) + len(companies),
    })


# ---------------------------------------------------------------------------
# Custom error handlers
# ---------------------------------------------------------------------------

def handler_404(request, exception=None):
    """Custom 404 page."""
    return render(request, "404.html", status=404)


def handler_500(request):
    """Custom 500 page."""
    return render(request, "500.html", status=500)


def handler_403(request, exception=None):
    """Custom 403 page."""
    return render(request, "403.html", status=403)
