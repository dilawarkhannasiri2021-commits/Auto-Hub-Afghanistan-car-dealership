from django.contrib import admin
from .models import Installment


@admin.register(Installment)
class InstallmentAdmin(admin.ModelAdmin):
    list_display = ["sale", "installment_number", "due_date", "amount_due", "amount_paid", "status"]
    list_filter = ["status"]
    search_fields = ["sale__invoice_number", "sale__customer__full_name"]
    readonly_fields = ["amount_paid", "paid_date"]
