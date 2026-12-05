"""
Django settings for AutoHub Afghanistan.

Key decisions (see project conversation for rationale):
- SQLite as the database: this is a single-dealership, offline, portable
  desktop application (eventually packaged like PharmaPro with
  PyInstaller + Waitress + pywebview). A single .db file is dramatically
  easier to install, back up, and move to another computer than a
  PostgreSQL server. Avoid Postgres-only ORM features (ArrayField, etc.)
  so a future migration to Postgres stays a config change if ever needed.
- Custom AUTH_USER_MODEL set up before any migration is ever applied.
- BASE_DIR-relative MEDIA_ROOT/STATIC paths so the whole install is
  self-contained inside one folder (matters once this is packaged as a
  desktop app and installed on a different machine).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Core / security
# ---------------------------------------------------------------------------

SECRET_KEY = os.environ.get(
    "AUTOHUB_SECRET_KEY",
    "django-insecure-CHANGE-THIS-BEFORE-ANY-REAL-DEPLOYMENT-xk29zq",
)

DEBUG = os.environ.get("AUTOHUB_DEBUG", "True") == "True"

ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Third-party
    "crispy_forms",
    "crispy_bootstrap5",
    "django_filters",
    # AutoHub apps (added module by module as they're built)
    "core",
    "accounts",
    "dashboard",
    "suppliers",
    "vehicles",
    "customers",
    "sales",
    "purchases",
    "installments",
    "employees",
    "expenses",
    "reports",
    "notifications",
    "settings_app",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",  # must come before CommonMiddleware
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.LoginRequiredMiddleware",
]

ROOT_URLCONF = "autohub.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.company_profile",
            ],
        },
    },
]

WSGI_APPLICATION = "autohub.wsgi.application"

# ---------------------------------------------------------------------------
# Database -- SQLite, see module docstring for rationale
# ---------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {
            "timeout": 20,  # avoid "database is locked" under light concurrent use
        },
    }
}

# ---------------------------------------------------------------------------
# Custom user model
# ---------------------------------------------------------------------------

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:home"
LOGOUT_REDIRECT_URL = "accounts:login"

# ---------------------------------------------------------------------------
# Internationalization -- English / Dari / Pashto, RTL-ready
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "en"

LANGUAGES = [
    ("en", "English"),
    ("fa", "دری (Dari)"),
    ("ps", "پښتو (Pashto)"),
]

# Dari and Pashto are both RTL; Django auto-detects this via its bidi
# language list, but we keep it explicit here for template logic that
# needs to branch on direction (e.g. sidebar placement, icon mirroring).
LANGUAGES_BIDI = ["fa", "ps"]

LOCALE_PATHS = [BASE_DIR / "locale"]

TIME_ZONE = "Asia/Kabul"

USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static & media files -- self-contained paths for offline/portable install
# ---------------------------------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Third-party app config
# ---------------------------------------------------------------------------

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# ---------------------------------------------------------------------------
# File upload limits (vehicle photos, documents -- keep installs light)
# ---------------------------------------------------------------------------

DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024  # 20 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024

# ---------------------------------------------------------------------------
# Email -- this app runs offline with no internet/SMTP access by default.
# Password-reset emails are written to the console (dev) so the flow still
# works for testing; for real deployment with internet access, switch
# EMAIL_BACKEND to smtp and fill in the EMAIL_HOST_* settings, or rely on
# the Admin-driven "reset password" action instead (set directly by an
# Admin/Manager from the staff list) since most dealerships won't have a
# mail server configured on an offline desktop install.
# ---------------------------------------------------------------------------

EMAIL_BACKEND = os.environ.get(
    "AUTOHUB_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
DEFAULT_FROM_EMAIL = "noreply@autohub.local"

# ---------------------------------------------------------------------------
# Paths exempt from the global login-required middleware
# ---------------------------------------------------------------------------

LOGIN_EXEMPT_URL_PREFIXES = [
    "/accounts/login/",
    "/accounts/password/reset/",
    "/static/",
    "/media/",
    "/i18n/",
    "/admin/login/",
]
