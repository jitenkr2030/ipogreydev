"""Dashboard URLs — role-based dashboards."""
from django.urls import path

from apps.accounts import views
from apps.core.views import dashboard_view

urlpatterns = [
    path("", dashboard_view, name="dashboard-router"),
    path("investor/", views.investor_dashboard, name="investor-dashboard"),
    path("developer/", views.developer_dashboard, name="developer-dashboard"),
    path("enterprise/", views.enterprise_dashboard, name="enterprise-dashboard"),
    path("admin/", views.admin_dashboard, name="admin-dashboard"),
]
