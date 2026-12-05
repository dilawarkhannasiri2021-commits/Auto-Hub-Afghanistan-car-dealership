from django.db import migrations


def assign_group_permissions(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    def perms_for(app_label, model, codenames):
        ct = ContentType.objects.filter(app_label=app_label, model=model).first()
        if not ct:
            return []
        return list(Permission.objects.filter(content_type=ct, codename__in=codenames))

    all_perms = lambda a, m: perms_for(a, m, [f"add_{m}", f"change_{m}", f"delete_{m}", f"view_{m}"])
    view_only = lambda a, m: perms_for(a, m, [f"view_{m}"])
    view_add_change = lambda a, m: perms_for(a, m, [f"view_{m}", f"add_{m}", f"change_{m}"])

    role_permissions = {
        "Manager": (
            all_perms("purchases", "purchase") +
            all_perms("installments", "installment") +
            all_perms("employees", "employee") +
            all_perms("employees", "attendancerecord") +
            all_perms("expenses", "expense")
        ),
        "Salesman": (
            view_only("purchases", "purchase") +
            view_only("installments", "installment") +
            view_only("employees", "employee")
        ),
        "Receptionist": (
            view_only("purchases", "purchase") +
            view_only("installments", "installment") +
            view_only("employees", "employee") +
            view_add_change("installments", "installment")
        ),
        "Accountant": (
            view_only("purchases", "purchase") +
            all_perms("installments", "installment") +
            view_only("employees", "employee") +
            all_perms("expenses", "expense")
        ),
        "Viewer": [],
    }

    for group_name, perms in role_permissions.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        if perms:
            group.permissions.add(*perms)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("purchases", "0001_initial"),
    ]
    operations = [migrations.RunPython(assign_group_permissions, noop_reverse)]
