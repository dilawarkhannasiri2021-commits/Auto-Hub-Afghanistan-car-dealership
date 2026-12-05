from django.apps import AppConfig


def register_pashto_locale():
    """
    Django ships locale metadata (bidi flag, display name, etc.) for
    hundreds of languages in django.conf.locale.LANG_INFO -- but NOT for
    Pashto ('ps'). Without an entry there, two things silently break even
    though 'ps' is listed in settings.LANGUAGES:

    1. django.utils.translation.check_for_language('ps') returns False,
       which makes the built-in `set_language` view (used by the language
       switcher in the topbar) silently refuse to switch to Pashto and
       just redirect back without setting the language cookie.
    2. Code that inspects LANG_INFO for bidi/display info (some third-party
       widgets, Django admin's language list) won't know Pashto is RTL.

    Fix: inject a LANG_INFO entry for 'ps' before anything else touches
    the translation machinery. This must run in AppConfig.ready() (after
    Django's locale module is importable, before any request is handled)
    rather than in settings.py, since LANG_INFO lives in django.conf.locale
    and settings.py loading order doesn't guarantee that module is ready.

    Actual .po/.mo translation FILES still need to be compiled via
    `django-admin makemessages -l ps` + `compilemessages` (requires the
    gettext toolchain, which isn't part of this build environment -- run
    that locally where gettext is installed, same workflow as the Tailor
    Management System's Pashto translation pass).
    """
    from django.conf.locale import LANG_INFO

    if "ps" not in LANG_INFO:
        LANG_INFO["ps"] = {
            "bidi": True,
            "code": "ps",
            "name": "Pashto",
            "name_local": "پښتو",
        }


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Core"

    def ready(self):
        register_pashto_locale()
