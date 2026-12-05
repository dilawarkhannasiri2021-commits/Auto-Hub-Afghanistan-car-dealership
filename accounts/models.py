"""
Accounts app: custom User model + role groups.

Design decision: we extend AbstractUser (not AbstractBaseUser) since we
want Django's full built-in auth (password hashing, permissions, groups,
admin integration) and only need to ADD fields, not redefine the auth
flow from scratch. Custom user model is set up before the first migration
so swapping it later is never a problem for this project.

Roles are implemented as Django Groups (Admin, Manager, Salesman,
Receptionist, Accountant, Viewer), created in the post-migrate signal in
apps.py, with permissions wired up by name in each app's migrations.
A `role` field is kept on the user as a fast/simple denormalized label
for display purposes (e.g. dashboard greeting, employee list) -- the
*actual* enforcement always happens through the Group's permissions,
never by checking this field, so role checks stay centralized in
core.mixins / Django's permission system rather than scattered
`if user.role == "..."` checks.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", _("Admin")
        MANAGER = "manager", _("Manager")
        SALESMAN = "salesman", _("Salesman")
        RECEPTIONIST = "receptionist", _("Receptionist")
        ACCOUNTANT = "accountant", _("Accountant")
        VIEWER = "viewer", _("Viewer")

    role = models.CharField(
        _("role"),
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
        help_text=_(
            "Display label only. Actual access is controlled by the "
            "matching Django group's permissions."
        ),
    )
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    profile_picture = models.ImageField(
        _("profile picture"), upload_to="profiles/", null=True, blank=True
    )
    must_change_password = models.BooleanField(
        _("must change password on next login"), default=False
    )
    is_active_employee = models.BooleanField(
        _("active employee"),
        default=True,
        help_text=_("Deactivated employees can't log in but their history is kept."),
    )

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def initials(self):
        full = self.get_full_name() or self.username
        parts = full.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return full[:2].upper()
