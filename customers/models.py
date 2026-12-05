"""
Customers app.

Design notes:
- Tazkira (national ID) and Passport are both optional since not every
  customer will have both, but at least one should typically be on file
  for a vehicle purchase -- enforced as a soft validation in the form
  (warn, don't hard-block) rather than a DB constraint, since paperwork
  realities vary and the dealership shouldn't be unable to save a record
  because of strict enforcement here.
- province/district reuse core.models.Province/District rather than free
  text, so customer addresses stay consistent with the rest of the app
  and support future "customers by province" reporting.
- purchase_history / installment_history aren't stored here -- they're
  reverse relations from the sales/installments apps once those exist
  (Sale.customer, Installment.sale.customer). This model only holds the
  customer's own identity/contact data.
"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


def customer_photo_upload_path(instance, filename):
    return f"customers/{instance.pk or 'new'}/{filename}"


class Customer(BaseModel):
    photo = models.ImageField(_("photo"), upload_to="customers/", null=True, blank=True)

    full_name = models.CharField(_("full name"), max_length=150, db_index=True)
    father_name = models.CharField(_("father's name"), max_length=150, blank=True)

    tazkira_number = models.CharField(_("Tazkira number"), max_length=50, blank=True, db_index=True)
    passport_number = models.CharField(_("passport number"), max_length=50, blank=True, db_index=True)

    phone = models.CharField(_("phone"), max_length=30, db_index=True)
    whatsapp = models.CharField(_("WhatsApp"), max_length=30, blank=True)
    email = models.EmailField(_("email"), blank=True)

    province = models.ForeignKey(
        "core.Province", verbose_name=_("province"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="customers",
    )
    district = models.ForeignKey(
        "core.District", verbose_name=_("district"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="customers",
    )
    address = models.CharField(_("address"), max_length=255, blank=True)

    occupation = models.CharField(_("occupation"), max_length=120, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    created_by = models.ForeignKey(
        "accounts.User", verbose_name=_("added by"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="customers_added",
    )

    class Meta:
        verbose_name = _("customer")
        verbose_name_plural = _("customers")
        ordering = ["full_name"]
        indexes = [
            models.Index(fields=["full_name"]),
            models.Index(fields=["phone"]),
        ]

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        from django.urls import reverse

        return reverse("customers:detail", args=[self.pk])


def customer_document_upload_path(instance, filename):
    return f"customers/{instance.customer.pk}/documents/{filename}"


class CustomerDocument(models.Model):
    """Tazkira scan, passport copy, contracts etc."""

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(_("document title"), max_length=120)
    file = models.FileField(_("file"), upload_to=customer_document_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("customer document")
        verbose_name_plural = _("customer documents")
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.customer.full_name} · {self.title}"
