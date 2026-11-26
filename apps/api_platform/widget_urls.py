from django.urls import path

from apps.api_platform import dev_views

urlpatterns = [
    path("", lambda r: __import__("django.shortcuts", fromlist=["redirect"]).redirect("/developers/"), name="widgets-list"),
    path("embed/<str:token>/", dev_views.widget_embed, name="widget-embed"),
]
