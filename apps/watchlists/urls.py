from django.urls import path

from apps.watchlists import views

urlpatterns = [
    path("", views.my_watchlists, name="watchlist-list"),
    path("create/", views.create_watchlist, name="watchlist-create"),
    path("<int:pk>/delete/", views.delete_watchlist, name="watchlist-delete"),
    path("add/<int:ipo_id>/", views.add_to_watchlist, name="watchlist-add"),
    path("item/<int:item_id>/remove/", views.remove_from_watchlist, name="watchlist-remove"),
]
