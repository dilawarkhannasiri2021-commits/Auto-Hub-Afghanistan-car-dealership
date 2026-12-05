from django.contrib import admin
from .models import Employee, Department, AttendanceRecord


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["name"]


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ["full_name", "department", "position", "salary", "employment_status"]
    list_filter = ["employment_status", "department"]
    search_fields = ["full_name", "phone", "national_id"]

    def get_queryset(self, request):
        return Employee.all_objects.all()


@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ["employee", "date", "status"]
    list_filter = ["status", "date"]
