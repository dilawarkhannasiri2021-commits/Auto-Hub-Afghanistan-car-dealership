from django.contrib import admin

from .models import Sale, SalePayment


class SalePaymentInline(admin.TabularInline):
    model = SalePayment
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ["invoice_number", "vehicle", "customer", "sale_date", "status", "payment_method", "total_amount"]
    list_filter = ["status", "payment_method", "sale_date"]
    search_fields = ["invoice_number", "vehicle__stock_number", "customer__full_name"]
    readonly_fields = ["invoice_number", "total_amount", "created_at", "updated_at"]
    inlines = [SalePaymentInline]

    def get_queryset(self, request):
        return Sale.all_objects.select_related("vehicle", "customer").all()


@admin.register(SalePayment)
class SalePaymentAdmin(admin.ModelAdmin):
    list_display = ["sale", "method", "amount", "payment_date"]
    list_filter = ["method"]
    search_fields = ["sale__invoice_number"]
