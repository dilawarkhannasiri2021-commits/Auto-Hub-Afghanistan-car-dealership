from django.db import migrations


def assign_group_permissions(apps, schema_editor):
    """
    Manager: full customer CRUD.
    Salesman: view + add + change (needs to register new customers and
      update contact info during a sale) but not delete.
    Receptionist: view + add (front-desk intake) + change.
    Accountant: view-only (for installment/payment reporting).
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

    view = perms_for("customers", "customer", ["view_customer"])
    add = perms_for("customers", "customer", ["add_customer"])
    change = perms_for("customers", "customer", ["change_customer"])
    delete = perms_for("customers", "customer", ["delete_customer"])

    role_permissions = {
        "Manager": view + add + change + delete,
        "Salesman": view + add + change,
        "Receptionist": view + add + change,
        "Accountant": view,
        "Viewer": [],
    }

    for group_name, perms in role_permissions.items():
        group, _created = Group.objects.get_or_create(name=group_name)
        group.permissions.add(*perms)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(assign_group_permissions, noop_reverse),
    ]
