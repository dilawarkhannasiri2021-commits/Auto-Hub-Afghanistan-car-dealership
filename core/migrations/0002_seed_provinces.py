from django.db import migrations

# Afghanistan's 34 provinces (Velayat). Names given in English, Dari, Pashto.
PROVINCES = [
    ("Badakhshan", "بدخشان", "بدخشان"),
    ("Badghis", "بادغیس", "بادغیس"),
    ("Baghlan", "بغلان", "بغلان"),
    ("Balkh", "بلخ", "بلخ"),
    ("Bamyan", "بامیان", "بامیان"),
    ("Daykundi", "دایکندی", "دایکندي"),
    ("Farah", "فراه", "فراه"),
    ("Faryab", "فاریاب", "فاریاب"),
    ("Ghazni", "غزنی", "غزني"),
    ("Ghor", "غور", "غور"),
    ("Helmand", "هلمند", "هلمند"),
    ("Herat", "هرات", "هرات"),
    ("Jowzjan", "جوزجان", "جوزجان"),
    ("Kabul", "کابل", "کابل"),
    ("Kandahar", "کندهار", "کندهار"),
    ("Kapisa", "کاپیسا", "کاپیسا"),
    ("Khost", "خوست", "خوست"),
    ("Kunar", "کنر", "کونړ"),
    ("Kunduz", "کندز", "کندز"),
    ("Laghman", "لغمان", "لغمان"),
    ("Logar", "لوگر", "لوګر"),
    ("Nangarhar", "ننگرهار", "ننګرهار"),
    ("Nimroz", "نیمروز", "نیمروز"),
    ("Nuristan", "نورستان", "نورستان"),
    ("Paktia", "پکتیا", "پکتیا"),
    ("Paktika", "پکتیکا", "پکتیکا"),
    ("Panjshir", "پنجشیر", "پنجشیر"),
    ("Parwan", "پروان", "پروان"),
    ("Samangan", "سمنگان", "سمنګان"),
    ("Sar-e Pol", "سرپل", "سرپل"),
    ("Takhar", "تخار", "تخار"),
    ("Urozgan", "ارزگان", "اروزګان"),
    ("Wardak", "وردک", "وردګ"),
    ("Zabul", "زابل", "زابل"),
]


def seed_provinces(apps, schema_editor):
    Province = apps.get_model("core", "Province")
    for name_en, name_fa, name_ps in PROVINCES:
        Province.objects.get_or_create(
            name_en=name_en, defaults={"name_fa": name_fa, "name_ps": name_ps}
        )


def unseed_provinces(apps, schema_editor):
    Province = apps.get_model("core", "Province")
    Province.objects.filter(name_en__in=[p[0] for p in PROVINCES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_provinces, unseed_provinces),
    ]
