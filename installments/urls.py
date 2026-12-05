from django.urls import path
from . import views

app_name = "installments"

urlpatterns = [
    path("", views.InstallmentListView.as_view(), name="list"),
    path("sale/<int:sale_pk>/", views.SaleInstallmentsView.as_view(), name="sale_schedule"),
    path("sale/<int:sale_pk>/generate/", views.generate_schedule_view, name="generate"),
    path("<int:pk>/pay/", views.record_payment_view, name="pay"),
]
