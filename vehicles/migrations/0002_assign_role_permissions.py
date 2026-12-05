from django.db import migrations


def assign_group_permissions(apps, schema_editor):
    """
    Wire up sensible default permissions per role now that the vehicles
    app's permissions (add/change/delete/view_vehicle, etc.) exist.

    Admin: full access to everything (granted via is_superuser at account
    creation, not via group permissions, so this migration doesn't need
    to enumerate every permission for Admin).

    Manager: full vehicle CRUD + can manage staff accounts.
    Salesman: can view + add vehicles (record new stock) but not delete.
    Receptionist: view-only on vehicles (front-desk lookups).
    Accountant: view-only on vehicles (for cost/profit reporting).
    Viewer: no permissions by default (read-only audit/demo accounts).
    """
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    def perms_for(app_label, model, codenames):
        ct = ContentType.objects.filter(app_label=app_label, model=model).first()
        if not ct:
            return []
        return list(Permission.objects.filter(content_type=ct, codename__in=codenames))

    vehicle_view = perms_for("vehicles", "vehicle", ["view_vehicle"])
    vehicle_add = perms_for("vehicles", "vehicle", ["add_vehicle"])
    vehicle_change = perms_for("vehicles", "vehicle", ["change_vehicle"])
    vehicle_delete = perms_for("vehicles", "vehicle", ["delete_vehicle"])
    user_view = perms_for("accounts", "user", ["view_user"])
    user_add = perms_for("accounts", "user", ["add_user"])
    user_change = perms_for("accounts", "user", ["change_user"])

    role_permissions = {
        "Manager": vehicle_view + vehicle_add + vehicle_change + vehicle_delete + user_view + user_add + user_change,
        "Salesman": vehicle_view + vehicle_add + vehicle_change,
        "Receptionist": vehicle_view,
        "Accountant": vehicle_view,
        "Viewer": [],
    }

    for group_name, perms in role_permissions.items():
        group, _created = Group.objects.get_or_create(name=group_name)
        group.permissions.set(perms)


def noop_reverse(apps, schema_editor):
    pass  # permissions are safe to leave assigned on rollback


class Migration(migrations.Migration):

    dependencies = [
        ("vehicles", "0001_initial"),
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(assign_group_permissions, noop_reverse),
    ]
