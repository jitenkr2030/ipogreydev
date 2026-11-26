"""
Template context processors — role-based navigation.
"""
from django.conf import settings


# ---------------------------------------------------------------------------
# Nav definitions per role
# ---------------------------------------------------------------------------

NAV_ANON = [
    {"label": "Home", "url": "/", "icon": "grid"},
    {"label": "IPO Mainboard", "url": "/ipos/", "icon": "briefcase"},
    {"label": "SME IPO", "url": "/sme/", "icon": "rocket"},
    {"label": "GMP Tracker", "url": "/gmp/", "icon": "trending-up"},
    {"label": "IPO Calendar", "url": "/calendar/", "icon": "calendar"},
    {"label": "Market Analytics", "url": "/analytics/", "icon": "chart"},
    {"label": "Pricing & Plans", "url": "/billing/plans/", "icon": "tag"},
    {"label": "API Docs", "url": "/api/docs/", "icon": "code"},
]

NAV_INVESTOR = [
    {"label": "Dashboard", "url": "/dashboard/investor/", "icon": "grid"},
    {"label": "IPO Mainboard", "url": "/ipos/", "icon": "briefcase"},
    {"label": "SME IPO", "url": "/sme/", "icon": "rocket"},
    {"label": "GMP Tracker", "url": "/gmp/", "icon": "trending-up"},
    {"label": "Kostak & STS", "url": "/kostak/", "icon": "scale"},
    {"label": "IPO Calendar", "url": "/calendar/", "icon": "calendar"},
    {"label": "Subscription", "url": "/subscriptions/", "icon": "users"},
    {"label": "Allotment", "url": "/allotments/", "icon": "check"},
    {"label": "Listing", "url": "/listings/", "icon": "dollar"},
    {"label": "Historical", "url": "/historical/", "icon": "archive"},
    {"label": "IPO Comparison", "url": "/ipos/compare/", "icon": "chart"},
    {"label": "Market Analytics", "url": "/analytics/", "icon": "chart"},
    {"label": "My Watchlist", "url": "/watchlist/", "icon": "check"},
    {"label": "Notifications", "url": "/notifications/", "icon": "check"},
    {"label": "Upgrade Plan", "url": "/billing/plans/", "icon": "tag"},
]

NAV_DEVELOPER = [
    {"label": "Dev Dashboard", "url": "/dashboard/developer/", "icon": "grid"},
    {"label": "API Keys & Webhooks", "url": "/developers/", "icon": "code"},
    {"label": "API Docs", "url": "/api/docs/", "icon": "code"},
    {"label": "Swagger UI", "url": "/api/swagger/", "icon": "code"},
    {"label": "White-Label Widgets", "url": "/widgets/", "icon": "layout"},
    {"label": "API Usage Report", "url": "/reports/api-usage/", "icon": "chart"},
    {"label": "Data Exports", "url": "/reports/", "icon": "archive"},
    {"label": "My Subscription", "url": "/billing/subscription/", "icon": "tag"},
    {"label": "Browse IPOs", "url": "/ipos/", "icon": "briefcase"},
    {"label": "GMP Tracker", "url": "/gmp/", "icon": "trending-up"},
    {"label": "Support", "url": "/crm/tickets/new/", "icon": "check"},
]

NAV_ENTERPRISE = [
    {"label": "Ent Dashboard", "url": "/dashboard/enterprise/", "icon": "grid"},
    {"label": "API Keys & Webhooks", "url": "/developers/", "icon": "code"},
    {"label": "White-Label Widgets", "url": "/widgets/", "icon": "layout"},
    {"label": "API Usage Report", "url": "/reports/api-usage/", "icon": "chart"},
    {"label": "Data Exports", "url": "/reports/", "icon": "archive"},
    {"label": "My Subscription", "url": "/billing/subscription/", "icon": "tag"},
    {"label": "Browse IPOs", "url": "/ipos/", "icon": "briefcase"},
    {"label": "GMP Tracker", "url": "/gmp/", "icon": "trending-up"},
    {"label": "Support", "url": "/crm/tickets/new/", "icon": "check"},
]

NAV_SALES = [
    {"label": "CRM Dashboard", "url": "/crm/", "icon": "grid"},
    {"label": "Leads", "url": "/crm/leads/", "icon": "users"},
    {"label": "New Lead", "url": "/crm/leads/new/", "icon": "users"},
    {"label": "Deals", "url": "/crm/deals/", "icon": "dollar"},
    {"label": "Support Tickets", "url": "/crm/tickets/", "icon": "check"},
    {"label": "New Ticket", "url": "/crm/tickets/new/", "icon": "check"},
    {"label": "Contracts", "url": "/crm/contracts/", "icon": "briefcase"},
    {"label": "Pricing & Plans", "url": "/billing/plans/", "icon": "tag"},
    {"label": "Market Analytics", "url": "/analytics/", "icon": "chart"},
]

NAV_DATA_OPS = [
    {"label": "Data Dashboard", "url": "/data/", "icon": "grid"},
    {"label": "Bulk Import", "url": "/data/bulk-import/", "icon": "archive"},
    {"label": "IPO Mainboard", "url": "/ipos/", "icon": "briefcase"},
    {"label": "SME IPO", "url": "/sme/", "icon": "rocket"},
    {"label": "GMP Tracker", "url": "/gmp/", "icon": "trending-up"},
    {"label": "Companies", "url": "/companies/", "icon": "building"},
    {"label": "Reports", "url": "/reports/", "icon": "archive"},
]

NAV_ADMIN = [
    {"label": "Admin Dashboard", "url": "/dashboard/admin/", "icon": "grid"},
    {"label": "IPO Mainboard", "url": "/ipos/", "icon": "briefcase"},
    {"label": "SME IPO", "url": "/sme/", "icon": "rocket"},
    {"label": "GMP Tracker", "url": "/gmp/", "icon": "trending-up"},
    {"label": "Kostak & STS", "url": "/kostak/", "icon": "scale"},
    {"label": "IPO Calendar", "url": "/calendar/", "icon": "calendar"},
    {"label": "Subscription", "url": "/subscriptions/", "icon": "users"},
    {"label": "Allotment", "url": "/allotments/", "icon": "check"},
    {"label": "Listing", "url": "/listings/", "icon": "dollar"},
    {"label": "Historical", "url": "/historical/", "icon": "archive"},
    {"label": "Companies", "url": "/companies/", "icon": "building"},
    {"label": "IPO Analytics", "url": "/analytics/", "icon": "chart"},
    {"label": "Developer APIs", "url": "/developers/", "icon": "code"},
    {"label": "Reports", "url": "/reports/", "icon": "archive"},
    {"label": "Data Operations", "url": "/data/", "icon": "archive"},
    {"label": "CRM", "url": "/crm/", "icon": "building"},
    {"label": "Pricing & Plans", "url": "/billing/plans/", "icon": "tag"},
    {"label": "Django Admin", "url": "/admin/", "icon": "code"},
]

# Role → nav mapping
ROLE_NAV = {
    "super_admin": NAV_ADMIN,
    "platform_admin": NAV_ADMIN,
    "data_manager": NAV_DATA_OPS,
    "data_analyst": NAV_DATA_OPS,
    "data_verification": NAV_DATA_OPS,
    "research_analyst": NAV_INVESTOR,
    "sales_manager": NAV_SALES,
    "customer_support": NAV_SALES,
    "enterprise_admin": NAV_ENTERPRISE,
    "developer": NAV_DEVELOPER,
    "user": NAV_INVESTOR,
}


def global_context(request):
    """Inject globally-useful variables + role-based nav into every template."""
    user = request.user
    if user.is_authenticated:
        role = getattr(user, "role", "user")
        nav_items = ROLE_NAV.get(role, NAV_INVESTOR)
    else:
        role = None
        nav_items = NAV_ANON

    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": settings.SITE_TAGLINE,
        "SITE_BRAND_SHORT": settings.SITE_BRAND_SHORT,
        "NAV_ITEMS": nav_items,
        "active_nav": _active_nav(request.path, nav_items),
        "user_role": role,
        "user_role_display": dict(getattr(user, '_meta', {}).get_field('role').choices if user.is_authenticated else {}).get(role, ""),
    }


def _active_nav(path, nav_items):
    """Pick the matching nav item for the current path."""
    best = None
    best_len = 0
    for item in nav_items:
        url = item["url"]
        if path.startswith(url) and len(url) > best_len:
            best = item["label"]
            best_len = len(url)
    return best
