from django.urls import path

from apps.ipo_calendar import views

urlpatterns = [
    path("", views.calendar_view, name="calendar"),
    path("list/", views.calendar_list, name="calendar-list"),
    path("export.ics", views.ics_export, name="calendar-ics-all"),
    path("<slug:slug>/export.ics", views.ics_export, name="calendar-ics-ipo"),
    path("<slug:slug>/google-calendar/", views.google_calendar_link, name="calendar-google"),
]
