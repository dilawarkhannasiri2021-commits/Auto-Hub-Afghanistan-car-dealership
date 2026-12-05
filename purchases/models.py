"""
Purchases app: records when the dealership buys a vehicle (from a supplier
or at auction). Links Supplier + Vehicle + payment method + costs into a
purchase invoice. The vehicle's cost fields (purchase_cost, transport_cost
etc.) stay on the Vehicle model as the authoritative source; Purchase is
the formal procurement record (invoice number, payment, documents).
"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Purchase(BaseModel):
    class PaymentMethod(models.TextChoices):
        CASH = "cash", _("Cash")
        BANK = "bank", _("Bank Transfer")
        INSTALLMENT = "installment", _("Installment")

    purchase_number = models.CharField(_("purchase number"), max_length=30, unique=True)
    vehicle = models.ForeignKey(
        "vehicles.Vehicle", verbose_name=_("vehicle"), on_delete=models.PROTECT, related_name="purchases"
    )
    supplier = models.ForeignKey(
        "suppliers.Supplier", verbose_name=_("supplier"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="purchases"
    )
    purchase_date = models.DateField(_("purchase date"))
    payment_method = models.CharField(_("payment method"), max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    purchase_price = models.DecimalField(_("purchase price"), max_digits=12, decimal_places=2)
    extra_costs = models.DecimalField(_("extra costs"), max_digits=12, decimal_places=2, default=0)
    total_cost = models.DecimalField(_("total cost"), max_digits=12, decimal_places=2)
    notes = models.TextField(_("notes"), blank=True)
    created_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="purchases_recorded"
    )

    class Meta:
        verbose_name = _("purchase")
        verbose_name_plural = _("purchases")
        ordering = ["-purchase_date", "-created_at"]
        indexes = [models.Index(fields=["purchase_date"])]

    def __str__(self):
        return f"{self.purchase_number} · {self.vehicle}"

    def save(self, *args, **kwargs):
        if not self.purchase_number:
            self.purchase_number = self._generate_purchase_number()
        self.total_cost = self.purchase_price + self.extra_costs
        super().save(*args, **kwargs)

    def _generate_purchase_number(self):
        from django.utils import timezone
        year = timezone.now().year
        prefix = f"PO-{year}-"
        last = Purchase.all_objects.filter(purchase_number__startswith=prefix).order_by("-purchase_number").first()
        seq = 1
        if last:
            try:
                seq = int(last.purchase_number.replace(prefix, "")) + 1
            except ValueError:
                seq = Purchase.all_objects.filter(purchase_number__startswith=prefix).count() + 1
        return f"{prefix}{seq:04d}"


def purchase_document_upload(instance, filename):
    return f"purchases/{instance.purchase.purchase_number}/{filename}"


class PurchaseDocument(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(_("title"), max_length=120)
    file = models.FileField(_("file"), upload_to=purchase_document_upload)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("purchase document")
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.purchase.purchase_number} · {self.title}"
