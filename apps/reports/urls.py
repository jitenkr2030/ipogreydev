"""Reports URLs."""
from django.urls import path

from apps.reports import views

urlpatterns = [
    path("", views.reports_index, name="reports-index"),
    path("<str:report_code>/csv/", views.export_csv, name="report-csv"),
    path("<str:report_code>/excel/", views.export_excel, name="report-excel"),
    path("<str:report_code>/json/", views.export_json, name="report-json"),
    path("<str:report_code>/pdf/", views.export_pdf, name="report-pdf"),
    path("market/monthly/", views.monthly_market_report, name="report-monthly"),
    path("market/monthly/<int:year>/<int:month>/", views.monthly_market_report, name="report-monthly-specific"),
    path("market/yearly/", views.yearly_market_report, name="report-yearly"),
    path("market/yearly/<int:year>/", views.yearly_market_report, name="report-yearly-specific"),
    path("api-usage/", views.api_usage_report, name="report-api-usage"),
]
