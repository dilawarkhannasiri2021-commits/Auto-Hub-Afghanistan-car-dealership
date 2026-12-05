from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AutoHubUserAdmin(UserAdmin):
    list_display = ["username", "first_name", "last_name", "role", "is_active_employee", "is_staff"]
    list_filter = ["role", "is_active_employee", "is_staff", "groups"]
    fieldsets = UserAdmin.fieldsets + (
        (
            "AutoHub Profile",
            {
                "fields": (
                    "role",
                    "phone",
                    "profile_picture",
                    "must_change_password",
                    "is_active_employee",
                )
            },
        ),
    )
