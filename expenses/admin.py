from django.contrib import admin
from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["expense_date", "title", "category", "amount", "payment_method"]
    list_filter = ["category", "payment_method"]
    search_fields = ["title", "paid_to", "reference"]
    date_hierarchy = "expense_date"

    def get_queryset(self, request):
        return Expense.all_objects.all()
