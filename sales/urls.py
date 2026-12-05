from django.urls import path

from . import views

app_name = "sales"

urlpatterns = [
    path("", views.SaleListView.as_view(), name="list"),
    path("pos/", views.POSView.as_view(), name="pos"),
    path("ajax/vehicle-price/", views.vehicle_price_ajax, name="ajax_vehicle_price"),
    path("<int:pk>/", views.SaleDetailView.as_view(), name="detail"),
    path("<int:pk>/cancel/", views.cancel_sale_view, name="cancel"),
    path("<int:pk>/payment/add/", views.record_payment_view, name="add_payment"),
]
