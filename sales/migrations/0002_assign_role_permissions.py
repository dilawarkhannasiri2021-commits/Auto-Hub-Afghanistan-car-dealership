from django.db import migrations


def assign_group_permissions(apps, schema_editor):
    """
    Manager: full sales CRUD + cancel + payments.
    Salesman: add sale (POS), view own sales, add payments.
    Receptionist: view-only.
    Accountant: view + add payments (for recording cash collections).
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

    sale_view = perms_for("sales", "sale", ["view_sale"])
    sale_add = perms_for("sales", "sale", ["add_sale"])
    sale_change = perms_for("sales", "sale", ["change_sale"])
    sale_delete = perms_for("sales", "sale", ["delete_sale"])
    pay_add = perms_for("sales", "salepayment", ["add_salepayment", "view_salepayment"])

    role_permissions = {
        "Manager": sale_view + sale_add + sale_change + sale_delete + pay_add,
        "Salesman": sale_view + sale_add + pay_add,
        "Receptionist": sale_view,
        "Accountant": sale_view + pay_add,
        "Viewer": [],
    }

    for group_name, perms in role_permissions.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        group.permissions.add(*perms)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [("sales", "0001_initial")]
    operations = [migrations.RunPython(assign_group_permissions, noop_reverse)]
