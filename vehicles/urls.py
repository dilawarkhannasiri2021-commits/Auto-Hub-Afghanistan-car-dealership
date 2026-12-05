from django.urls import path

from . import views

app_name = "vehicles"

urlpatterns = [
    path("", views.VehicleListView.as_view(), name="list"),
    path("add/", views.VehicleCreateView.as_view(), name="add"),
    path("recycle-bin/", views.RecycleBinListView.as_view(), name="recycle_bin"),
    path("<int:pk>/", views.VehicleDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.VehicleUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.VehicleDeleteView.as_view(), name="delete"),
    path("<int:pk>/restore/", views.restore_vehicle_view, name="restore"),
    path("<int:pk>/status/", views.change_status_view, name="change_status"),
    path("<int:pk>/service/add/", views.add_service_record_view, name="add_service"),
    path("<int:pk>/document/add/", views.add_document_view, name="add_document"),
]
