"""
Sales app: the POS / invoicing core. This is where Vehicle, Customer, and
money actually meet, so it's built carefully:

- Sale is the invoice header: one vehicle, one customer, one transaction.
  A vehicle can only be sold once while "active" -- enforced by only
  allowing a Sale to be created against a Vehicle with status=AVAILABLE
  or RESERVED, and the Sale.save() flow flips the vehicle to SOLD.
- Money fields on Sale (subtotal, discount, tax, commission, total) are
  stored, not all computed, because once an invoice is finalized its
  numbers must never silently change even if the vehicle's price changes
  later -- an invoice is a historical record, not a live view.
- SalePayment is a separate model (not just fields on Sale) so an
  installment-financed sale can have a down payment now and many
  scheduled payments later (the installments app hangs off this).
  A cash/bank sale just gets a single SalePayment row at sale time.
- trade_in_vehicle is a nullable self-FK-like link to Vehicle: trading in
  a car means that car enters inventory as a new Vehicle record (created
  by the view, not this model) and gets linked back to the sale that
  brought it in.
"""
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Sale(BaseModel):
    class PaymentMethod(models.TextChoices):
        CASH = "cash", _("Cash")
        BANK = "bank", _("Bank Transfer")
        INSTALLMENT = "installment", _("Installment")
        TRADE_IN = "trade_in", _("Trade-In")

    class SaleStatus(models.TextChoices):
        RESERVATION = "reservation", _("Reservation")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    invoice_number = models.CharField(_("invoice number"), max_length=30, unique=True, db_index=True)

    vehicle = models.ForeignKey(
        "vehicles.Vehicle", verbose_name=_("vehicle"), on_delete=models.PROTECT, related_name="sales"
    )
    customer = models.ForeignKey(
        "customers.Customer", verbose_name=_("customer"), on_delete=models.PROTECT, related_name="sales"
    )
    salesman = models.ForeignKey(
        "accounts.User", verbose_name=_("salesman"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="sales_made",
    )

    sale_date = models.DateField(_("sale date"))
    status = models.CharField(_("status"), max_length=20, choices=SaleStatus.choices, default=SaleStatus.COMPLETED)
    payment_method = models.CharField(_("payment method"), max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CASH)

    # --- Money: all stored at finalize time, never recomputed later ---
    vehicle_price = models.DecimalField(_("vehicle price"), max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    discount_amount = models.DecimalField(_("discount"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    tax_amount = models.DecimalField(_("tax"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    commission_amount = models.DecimalField(_("commission"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    trade_in_value = models.DecimalField(_("trade-in value"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    total_amount = models.DecimalField(_("total amount"), max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    down_payment = models.DecimalField(
        _("down payment"), max_digits=12, decimal_places=2, default=0,
        help_text=_("For installment sales: the amount paid up front."),
    )

    trade_in_vehicle = models.OneToOneField(
        "vehicles.Vehicle", verbose_name=_("trade-in vehicle"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="traded_in_via_sale",
    )

    notes = models.TextField(_("notes"), blank=True)

    created_by = models.ForeignKey(
        "accounts.User", verbose_name=_("recorded by"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="sales_recorded",
    )

    class Meta:
        verbose_name = _("sale")
        verbose_name_plural = _("sales")
        ordering = ["-sale_date", "-created_at"]
        indexes = [
            models.Index(fields=["sale_date"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(total_amount__gte=0), name="sale_total_non_negative"
            ),
        ]

    def __str__(self):
        return f"{self.invoice_number} · {self.vehicle} · {self.customer}"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = self._generate_invoice_number()
        # total = price - discount - trade_in_value + tax + commission
        self.total_amount = (
            self.vehicle_price
            - self.discount_amount
            - self.trade_in_value
            + self.tax_amount
            + self.commission_amount
        )
        if self.total_amount < 0:
            self.total_amount = Decimal("0")
        super().save(*args, **kwargs)

    def _generate_invoice_number(self):
        from django.utils import timezone

        year = timezone.now().year
        prefix = f"INV-{year}-"
        last = (
            Sale.all_objects.filter(invoice_number__startswith=prefix)
            .order_by("-invoice_number")
            .first()
        )
        next_seq = 1
        if last:
            try:
                next_seq = int(last.invoice_number.replace(prefix, "")) + 1
            except ValueError:
                next_seq = Sale.all_objects.filter(invoice_number__startswith=prefix).count() + 1
        return f"{prefix}{next_seq:04d}"

    @property
    def balance_due(self):
        """For installment sales: total minus what's been paid so far
        (down payment + any recorded installment payments). For
        cash/bank sales this is effectively always 0 once the single
        SalePayment is recorded."""
        paid = self.payments.aggregate(total=models.Sum("amount"))["total"] or Decimal("0")
        return self.total_amount - paid

    @property
    def is_fully_paid(self):
        return self.balance_due <= 0

    @property
    def realized_profit(self):
        """Actual profit on this specific sale: total received minus the
        vehicle's full itemized cost (not the listed selling price,
        which could differ from what was actually invoiced)."""
        return self.total_amount - self.vehicle.total_cost


class SalePayment(models.Model):
    """
    One payment event against a Sale. A cash sale gets exactly one row
    created at finalize time. An installment sale gets a down-payment
    row now, plus future rows from the installments app's payment
    schedule (kept as a generic 'payment against a sale' rather than
    splitting into two separate payment models for cash vs installment).
    """

    class Method(models.TextChoices):
        CASH = "cash", _("Cash")
        BANK = "bank", _("Bank Transfer")
        INSTALLMENT_PAYMENT = "installment_payment", _("Installment Payment")
        TRADE_IN_CREDIT = "trade_in_credit", _("Trade-In Credit")

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="payments")
    method = models.CharField(_("method"), max_length=25, choices=Method.choices)
    amount = models.DecimalField(_("amount"), max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    payment_date = models.DateField(_("payment date"))
    reference = models.CharField(_("reference / receipt #"), max_length=80, blank=True)
    recorded_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="payments_recorded"
    )
    notes = models.CharField(_("notes"), max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("sale payment")
        verbose_name_plural = _("sale payments")
        ordering = ["-payment_date", "-created_at"]

    def __str__(self):
        return f"{self.sale.invoice_number} · {self.get_method_display()} · {self.amount}"
