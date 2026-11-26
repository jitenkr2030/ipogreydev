from django.urls import path

from apps.api_platform import views

urlpatterns = [
    path("", views.api_docs_view, name="api-docs-page"),
]
