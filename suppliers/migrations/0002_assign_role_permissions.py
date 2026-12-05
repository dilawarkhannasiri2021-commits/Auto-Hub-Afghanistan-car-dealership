from django.db import migrations


def assign_group_permissions(apps, schema_editor):
    """
    Manager: full supplier CRUD (sourcing decisions, balances).
    Salesman: view-only (needs to see who a car came from, not manage suppliers).
    Receptionist: view-only.
    Accountant: view + change (manages outstanding balances/payments).
    Viewer: none.
    """
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    def perms_for(app_label, model, codenames):
        ct = ContentType.objects.filter(app_label=app_label, model=model).first()
        if not ct:
            return []
        return list(Permission.objects.filter(content_type=ct, codename__in=codenames))

    view = perms_for("suppliers", "supplier", ["view_supplier"])
    add = perms_for("suppliers", "supplier", ["add_supplier"])
    change = perms_for("suppliers", "supplier", ["change_supplier"])
    delete = perms_for("suppliers", "supplier", ["delete_supplier"])

    role_permissions = {
        "Manager": view + add + change + delete,
        "Salesman": view,
        "Receptionist": view,
        "Accountant": view + change,
        "Viewer": [],
    }

    for group_name, perms in role_permissions.items():
        group, _created = Group.objects.get_or_create(name=group_name)
        group.permissions.add(*perms)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("suppliers", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(assign_group_permissions, noop_reverse),
    ]
