from django.urls import path

from . import views

app_name = "customers"

urlpatterns = [
    path("", views.CustomerListView.as_view(), name="list"),
    path("add/", views.CustomerCreateView.as_view(), name="add"),
    path("recycle-bin/", views.RecycleBinListView.as_view(), name="recycle_bin"),
    path("ajax/districts/", views.districts_for_province, name="ajax_districts"),
    path("<int:pk>/", views.CustomerDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.CustomerUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.CustomerDeleteView.as_view(), name="delete"),
    path("<int:pk>/restore/", views.restore_customer_view, name="restore"),
    path("<int:pk>/document/add/", views.add_document_view, name="add_document"),
]
