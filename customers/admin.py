from django.contrib import admin

from .models import Customer, CustomerDocument


class CustomerDocumentInline(admin.TabularInline):
    model = CustomerDocument
    extra = 0


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["full_name", "phone", "tazkira_number", "province", "is_deleted"]
    list_filter = ["province"]
    search_fields = ["full_name", "phone", "tazkira_number", "passport_number"]
    inlines = [CustomerDocumentInline]

    def get_queryset(self, request):
        return Customer.all_objects.all()
