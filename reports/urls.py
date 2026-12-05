from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportsIndexView.as_view(), name="index"),
    path("accounting/", views.AccountingView.as_view(), name="accounting"),
    path("export/sales/pdf/", views.export_sales_pdf, name="export_sales_pdf"),
    path("export/sales/excel/", views.export_sales_excel, name="export_sales_excel"),
    path("export/expenses/excel/", views.export_expenses_excel, name="export_expenses_excel"),
    path("export/inventory/excel/", views.export_inventory_excel, name="export_inventory_excel"),
    path("export/profit/pdf/", views.export_profit_pdf, name="export_profit_pdf"),
]
