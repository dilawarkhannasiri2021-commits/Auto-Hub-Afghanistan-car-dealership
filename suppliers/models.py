"""
Suppliers app. Vehicle inventory needs a real Supplier FK to record
where each car was bought from, so this model is built now even though
the full suppliers UI (list/CRUD views, outstanding balance tracking,
purchase history) is a separate module coming later. This file holds
exactly what vehicles.Vehicle depends on, kept genuinely functional
(registered in admin, usable today) rather than a placeholder stub.
"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Supplier(BaseModel):
    company_name = models.CharField(_("company name"), max_length=150)
    contact_person = models.CharField(_("contact person"), max_length=120, blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    email = models.EmailField(_("email"), blank=True)
    country = models.CharField(_("country"), max_length=80, blank=True)
    address = models.CharField(_("address"), max_length=255, blank=True)
    outstanding_balance = models.DecimalField(
        _("outstanding balance"), max_digits=12, decimal_places=2, default=0,
        help_text=_("Amount the dealership still owes this supplier."),
    )
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        verbose_name = _("supplier")
        verbose_name_plural = _("suppliers")
        ordering = ["company_name"]

    def __str__(self):
        return self.company_name
