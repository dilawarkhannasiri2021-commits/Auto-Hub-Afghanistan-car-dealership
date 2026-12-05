from django.urls import path
from . import views

app_name = "purchases"

urlpatterns = [
    path("", views.PurchaseListView.as_view(), name="list"),
    path("add/", views.PurchaseCreateView.as_view(), name="add"),
    path("<int:pk>/", views.PurchaseDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.PurchaseUpdateView.as_view(), name="edit"),
    path("<int:pk>/document/add/", views.add_document_view, name="add_document"),
]
