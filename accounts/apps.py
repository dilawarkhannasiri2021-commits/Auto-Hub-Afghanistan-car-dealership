from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_default_groups(sender, **kwargs):
    """
    Ensures the six standard role groups always exist after migrations.
    Permissions for each group are assigned per-app as each app's
    migrations land (vehicles, sales, etc. each grant their relevant
    permissions to the matching groups) -- this just guarantees the
    groups themselves exist so the dropdown in user-management is never
    empty on a fresh install.
    """
    from django.contrib.auth.models import Group

    for name in ["Admin", "Manager", "Salesman", "Receptionist", "Accountant", "Viewer"]:
        Group.objects.get_or_create(name=name)


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Accounts & Users"

    def ready(self):
        post_migrate.connect(create_default_groups, sender=self)
