"""
Installments app: breaks the remaining balance on an installment Sale
into a payment schedule. Each Installment row is one expected monthly
payment; when money is collected, record_payment() on the Sale
creates a SalePayment and marks the Installment as PAID.

Design: Installment links back to Sale (not directly to Vehicle/Customer)
because the financial obligation belongs to the sale transaction, not the
asset. This also means accounting is clean: Installment.amount_due sums
to Sale.total_amount - Sale.down_payment by construction.
"""
from decimal import Decimal

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel


class Installment(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PAID = "paid", _("Paid")
        OVERDUE = "overdue", _("Overdue")
        PARTIAL = "partial", _("Partially Paid")

    sale = models.ForeignKey(
        "sales.Sale", verbose_name=_("sale"), on_delete=models.CASCADE, related_name="installments"
    )
    installment_number = models.PositiveSmallIntegerField(_("installment #"))
    due_date = models.DateField(_("due date"), db_index=True)
    amount_due = models.DecimalField(_("amount due"), max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(_("amount paid"), max_digits=12, decimal_places=2, default=0)
    paid_date = models.DateField(_("date paid"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    late_fee = models.DecimalField(_("late fee"), max_digits=10, decimal_places=2, default=0)
    notes = models.CharField(_("notes"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("installment")
        verbose_name_plural = _("installments")
        ordering = ["due_date"]
        unique_together = [["sale", "installment_number"]]
        indexes = [
            models.Index(fields=["due_date", "status"]),
        ]

    def __str__(self):
        return f"{self.sale.invoice_number} · #{self.installment_number} · {self.due_date}"

    @property
    def remaining(self):
        return self.amount_due + self.late_fee - self.amount_paid

    @property
    def is_overdue(self):
        return self.status in [self.Status.PENDING, self.Status.PARTIAL] and self.due_date < timezone.localdate()

    def refresh_status(self):
        """Recompute status based on payment and date. Call after recording a payment."""
        if self.amount_paid >= self.amount_due + self.late_fee:
            self.status = self.Status.PAID
            if not self.paid_date:
                self.paid_date = timezone.localdate()
        elif self.amount_paid > 0:
            self.status = self.Status.PARTIAL if not self.is_overdue else self.Status.OVERDUE
        elif self.is_overdue:
            self.status = self.Status.OVERDUE
        else:
            self.status = self.Status.PENDING
        self.save(update_fields=["status", "amount_paid", "paid_date", "late_fee"])
