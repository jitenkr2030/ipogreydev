from django.urls import path

from apps.data_mgmt import views, bulk_import

urlpatterns = [
    path("", views.data_dashboard, name="data-dashboard"),
    path("validation/<int:pk>/", views.approve_validation, name="validation-action"),
    path("bulk-import/", bulk_import.bulk_import_home, name="bulk-import"),
    path("bulk-import/gmp/", bulk_import.bulk_import_gmp, name="bulk-import-gmp"),
    path("bulk-import/ipo/", bulk_import.bulk_import_ipo, name="bulk-import-ipo"),
]
