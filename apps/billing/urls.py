from django.urls import path

from apps.billing import views

urlpatterns = [
    path("plans/", views.plans_view, name="billing-plans"),
    path("subscription/", views.my_subscription, name="billing-subscription"),
    path("subscribe/<str:plan_code>/", views.subscribe, name="billing-subscribe"),
    path("subscription/<int:pk>/cancel/", views.cancel_subscription, name="billing-cancel"),
    path("invoice/<str:number>/", views.invoice_detail, name="billing-invoice"),
]
