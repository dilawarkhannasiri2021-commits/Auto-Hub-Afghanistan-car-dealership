from django.contrib import admin
from .models import Purchase, PurchaseDocument


class PurchaseDocumentInline(admin.TabularInline):
    model = PurchaseDocument
    extra = 0


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ["purchase_number", "vehicle", "supplier", "purchase_date", "total_cost"]
    search_fields = ["purchase_number", "vehicle__stock_number", "supplier__company_name"]
    readonly_fields = ["purchase_number", "total_cost"]
    inlines = [PurchaseDocumentInline]
