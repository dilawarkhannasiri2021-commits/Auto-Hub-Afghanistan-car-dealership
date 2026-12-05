"""
Reusable view mixins for role-based access control.

AutoHub uses Django's built-in Group + Permission system rather than a
custom roles table -- this keeps it standard, lets `manage.py` and the
admin manage roles out of the box, and avoids inventing a parallel
permission system. Groups created by the accounts app migration:
Admin, Manager, Salesman, Receptionist, Accountant, Viewer.

Usage on any view:
    class VehicleCreateView(RolePermissionRequiredMixin, CreateView):
        permission_required = "vehicles.add_vehicle"
        ...
"""
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


class RolePermissionRequiredMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """
    Combines login-required + Django permission-required into one mixin,
    so every protected view in the project gets both checks by declaring
    a single `permission_required` attribute. Raises 403 rather than
    redirecting on permission failure (a logged-in user without rights
    should see "not allowed", not be bounced to login).
    """

    raise_exception = True

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        raise PermissionDenied(
            "You do not have permission to perform this action."
        )


class OwnerOrPermissionMixin(RolePermissionRequiredMixin):
    """
    For views where a user should be allowed to edit their own records
    (e.g. a salesman editing their own draft sale) OR have the elevated
    permission to edit anyone's. Subclasses must implement
    `get_owner_field()` returning the FK attribute name that holds the
    owning user (e.g. "created_by").
    """

    owner_field = "created_by"

    def has_permission(self):
        if super().has_permission():
            return True
        obj = self.get_object()
        owner = getattr(obj, self.owner_field, None)
        return owner == self.request.user


def is_admin_or_manager(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name__in=["Admin", "Manager"]).exists()
    )
