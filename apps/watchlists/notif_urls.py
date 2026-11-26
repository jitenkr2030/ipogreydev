from django.urls import path

from apps.watchlists import views

urlpatterns = [
    path("", views.notifications_list, name="notifications-list"),
    path("<int:pk>/read/", views.mark_notification_read, name="notification-read"),
    path("all-read/", views.mark_all_read, name="notifications-all-read"),
]
