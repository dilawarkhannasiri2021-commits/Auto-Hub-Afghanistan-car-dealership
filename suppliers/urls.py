from django.urls import path

from . import views

app_name = "suppliers"

urlpatterns = [
    path("", views.SupplierListView.as_view(), name="list"),
    path("add/", views.SupplierCreateView.as_view(), name="add"),
    path("recycle-bin/", views.RecycleBinListView.as_view(), name="recycle_bin"),
    path("<int:pk>/", views.SupplierDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.SupplierUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.SupplierDeleteView.as_view(), name="delete"),
    path("<int:pk>/restore/", views.restore_supplier_view, name="restore"),
]
