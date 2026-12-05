from django.contrib import admin

from .models import AuditLogEntry, CompanyProfile, District, Province


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    """Singleton settings -- admin always edits the one row, never lists/adds."""

    list_display = ["name", "base_currency", "default_theme"]

    def has_add_permission(self, request):
        return not CompanyProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class DistrictInline(admin.TabularInline):
    model = District
    extra = 1


@admin.register(Province)
class ProvinceAdmin(admin.ModelAdmin):
    list_display = ["name_en", "name_fa", "name_ps"]
    search_fields = ["name_en", "name_fa", "name_ps"]
    inlines = [DistrictInline]


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ["name_en", "province", "name_fa", "name_ps"]
    list_filter = ["province"]
    search_fields = ["name_en", "name_fa", "name_ps"]


@admin.register(AuditLogEntry)
class AuditLogEntryAdmin(admin.ModelAdmin):
    """Read-only: the audit trail must never be editable through the UI,
    or it stops being trustworthy as an audit trail."""

    list_display = ["created_at", "user", "action", "description", "content_type"]
    list_filter = ["action", "content_type"]
    search_fields = ["description", "user__username"]
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
