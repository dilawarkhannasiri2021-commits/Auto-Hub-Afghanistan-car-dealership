"""
Core app: shared base classes used by every other app in AutoHub Afghanistan.

Design notes:
- TimeStampedModel: every business record needs created/updated tracking for
  audit purposes. This is mixed into nearly all models in the project.
- SoftDeleteModel: dealership data (vehicles, customers, invoices) should
  never be hard-deleted -- financial/legal records must be recoverable.
  Provides a recycle bin pattern instead of django's destructive delete.
- AuditLogEntry: lightweight, app-agnostic activity log. Uses generic
  foreign keys so any model (Vehicle, Sale, Customer, ...) can be logged
  without each app needing its own audit table.
"""
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """Abstract base: adds created_at / updated_at to any model."""

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(is_deleted=False)

    def dead(self):
        return self.filter(is_deleted=True)

    def delete(self):
        """Bulk soft-delete instead of bulk hard-delete."""
        return self.update(is_deleted=True, deleted_at=timezone.now())

    def hard_delete(self):
        return super().delete()


class SoftDeleteManager(models.Manager):
    """Default manager: only returns non-deleted rows (the common case)."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).alive()


class AllObjectsManager(models.Manager):
    """Manager that returns everything, including soft-deleted rows.
    Used by the recycle bin views."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db)


class SoftDeleteModel(models.Model):
    """
    Abstract base implementing the recycle-bin pattern.

    objects        -> only alive rows (use this everywhere by default)
    all_objects     -> everything, including soft-deleted (recycle bin / admin)
    """

    is_deleted = models.BooleanField(_("is deleted"), default=False, db_index=True)
    deleted_at = models.DateTimeField(_("deleted at"), null=True, blank=True)

    objects = SoftDeleteManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False, hard=False):
        if hard:
            return super().delete(using=using, keep_parents=keep_parents)
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=["is_deleted", "deleted_at"])


class BaseModel(TimeStampedModel, SoftDeleteModel):
    """Most business models (Vehicle, Customer, Sale, ...) should inherit
    this rather than the two mixins separately."""

    class Meta:
        abstract = True


class AuditLogEntry(models.Model):
    """
    App-agnostic activity log entry. One row per meaningful action
    (create / update / delete / login / payment / status-change ...).

    Kept deliberately simple (string action + generic FK to the affected
    object) rather than per-app audit tables, so every module gets audit
    logging for free by calling core.utils.log_activity(...).
    """

    class Action(models.TextChoices):
        CREATE = "create", _("Created")
        UPDATE = "update", _("Updated")
        DELETE = "delete", _("Deleted")
        RESTORE = "restore", _("Restored")
        LOGIN = "login", _("Logged in")
        LOGOUT = "logout", _("Logged out")
        STATUS_CHANGE = "status_change", _("Status changed")
        PAYMENT = "payment", _("Payment recorded")
        OTHER = "other", _("Other")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_entries",
    )
    action = models.CharField(_("action"), max_length=20, choices=Action.choices)
    description = models.CharField(_("description"), max_length=255, blank=True)

    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    target = GenericForeignKey("content_type", "object_id")

    ip_address = models.GenericIPAddressField(_("IP address"), null=True, blank=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("audit log entry")
        verbose_name_plural = _("audit log entries")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self):
        who = self.user.get_full_name() if self.user else _("System")
        return f"{who} · {self.get_action_display()} · {self.created_at:%Y-%m-%d %H:%M}"


class Province(models.Model):
    """Afghanistan's 34 provinces (Velayat). Seeded via data migration."""

    name_en = models.CharField(_("name (English)"), max_length=100, unique=True)
    name_fa = models.CharField(_("name (Dari)"), max_length=100, blank=True)
    name_ps = models.CharField(_("name (Pashto)"), max_length=100, blank=True)

    class Meta:
        verbose_name = _("province")
        verbose_name_plural = _("provinces")
        ordering = ["name_en"]

    def __str__(self):
        return self.name_en


class District(models.Model):
    """Districts belong to a province. Seeded for major provinces; dealership
    staff can add more via admin since Afghanistan has 400+ districts and
    a full hardcoded list is unnecessary maintenance overhead."""

    province = models.ForeignKey(
        Province, on_delete=models.CASCADE, related_name="districts"
    )
    name_en = models.CharField(_("name (English)"), max_length=100)
    name_fa = models.CharField(_("name (Dari)"), max_length=100, blank=True)
    name_ps = models.CharField(_("name (Pashto)"), max_length=100, blank=True)

    class Meta:
        verbose_name = _("district")
        verbose_name_plural = _("districts")
        ordering = ["name_en"]
        unique_together = [["province", "name_en"]]

    def __str__(self):
        return f"{self.name_en}, {self.province.name_en}"


class CompanyProfile(models.Model):
    """
    Singleton-style settings model: one row holds the dealership's business
    info (name, logo, currency, tax rate, invoice footer, stamp). Loaded via
    core.utils.get_company_profile() which creates the row on first access.
    """

    name = models.CharField(_("dealership name"), max_length=200, default="AutoHub Afghanistan")
    logo = models.ImageField(_("logo"), upload_to="company/", null=True, blank=True)
    stamp = models.ImageField(_("company stamp"), upload_to="company/", null=True, blank=True)

    phone = models.CharField(_("phone"), max_length=30, blank=True)
    whatsapp = models.CharField(_("WhatsApp"), max_length=30, blank=True)
    email = models.EmailField(_("email"), blank=True)
    address = models.CharField(_("address"), max_length=255, blank=True)

    class Currency(models.TextChoices):
        AFN = "AFN", _("Afghan Afghani (AFN)")
        USD = "USD", _("US Dollar (USD)")

    base_currency = models.CharField(
        _("base currency"), max_length=3, choices=Currency.choices, default=Currency.AFN
    )
    usd_exchange_rate = models.DecimalField(
        _("USD to AFN exchange rate"),
        max_digits=10,
        decimal_places=2,
        default=70.00,
        help_text=_("How many AFN equal 1 USD. Used for optional USD display."),
    )
    enable_usd_display = models.BooleanField(_("show USD conversion"), default=True)

    tax_rate_percent = models.DecimalField(
        _("default tax rate (%)"), max_digits=5, decimal_places=2, default=0
    )
    invoice_footer_note = models.TextField(_("invoice footer note"), blank=True)

    class Theme(models.TextChoices):
        LIGHT = "light", _("Light")
        DARK = "dark", _("Dark")

    default_theme = models.CharField(
        _("default theme"), max_length=10, choices=Theme.choices, default=Theme.LIGHT
    )

    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("company profile")
        verbose_name_plural = _("company profile")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Enforce singleton: always pk=1
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass  # singleton row is never deletable
