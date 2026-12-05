from django.contrib import admin

from .models import ServiceRecord, Vehicle, VehicleDocument, VehicleImage


class VehicleImageInline(admin.TabularInline):
    model = VehicleImage
    extra = 1


class VehicleDocumentInline(admin.TabularInline):
    model = VehicleDocument
    extra = 0


class ServiceRecordInline(admin.TabularInline):
    model = ServiceRecord
    extra = 0


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ["stock_number", "brand", "model_name", "year", "status", "selling_price", "is_deleted"]
    list_filter = ["status", "brand", "year", "fuel_type", "transmission"]
    search_fields = ["stock_number", "vin", "engine_number", "chassis_number", "plate_number", "brand", "model_name"]
    readonly_fields = ["stock_number", "qr_code_token", "created_at", "updated_at"]
    inlines = [VehicleImageInline, VehicleDocumentInline, ServiceRecordInline]

    def get_queryset(self, request):
        # show soft-deleted rows too in admin, since admin is the recovery tool
        return Vehicle.all_objects.all()
