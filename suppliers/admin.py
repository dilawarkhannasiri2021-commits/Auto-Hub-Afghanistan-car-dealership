from django.contrib import admin

from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["company_name", "contact_person", "phone", "country", "outstanding_balance"]
    search_fields = ["company_name", "contact_person", "phone", "email"]
    list_filter = ["country"]
