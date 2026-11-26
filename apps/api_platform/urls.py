from django.urls import path

from apps.api_platform import dev_views, views

urlpatterns = [
    path("", dev_views.developer_portal, name="developer-portal"),
    path("keys/create/", dev_views.create_api_key, name="create-api-key"),
    path("keys/<int:pk>/revoke/", dev_views.revoke_api_key, name="revoke-api-key"),
    path("keys/<int:pk>/regenerate/", dev_views.regenerate_api_key, name="regenerate-api-key"),
    path("webhooks/create/", dev_views.create_webhook, name="create-webhook"),
    path("widgets/create/", dev_views.create_widget, name="create-widget"),
    path("docs/", views.api_docs_view, name="api-docs"),
]
