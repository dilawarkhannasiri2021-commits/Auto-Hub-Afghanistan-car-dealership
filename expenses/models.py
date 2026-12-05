"""
Expenses app: records dealership operating costs (rent, electricity,
salaries, advertising, etc.). Feeds into the net-profit calculation on
the dashboard (revenue from sales - total expenses = net profit).
Category is a CharField with choices rather than a FK to an ExpenseCategory
model, since the category list from the spec is fixed and a separate table
would add complexity without benefit for this use case.
"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Expense(BaseModel):
    class Category(models.TextChoices):
        RENT = "rent", _("Rent")
        ELECTRICITY = "electricity", _("Electricity")
        WATER = "water", _("Water")
        INTERNET = "internet", _("Internet")
        SALARY = "salary", _("Salary")
        FUEL = "fuel", _("Fuel")
        REPAIR = "repair", _("Repair & Maintenance")
        ADVERTISING = "advertising", _("Advertising")
        TRANSPORTATION = "transportation", _("Transportation")
        MAINTENANCE = "maintenance", _("Office Maintenance")
        MISCELLANEOUS = "miscellaneous", _("Miscellaneous")

    class PaymentMethod(models.TextChoices):
        CASH = "cash", _("Cash")
        BANK = "bank", _("Bank Transfer")

    title = models.CharField(_("title"), max_length=150)
    category = models.CharField(_("category"), max_length=30, choices=Category.choices, db_index=True)
    amount = models.DecimalField(_("amount (AFN)"), max_digits=12, decimal_places=2)
    expense_date = models.DateField(_("expense date"), db_index=True)
    payment_method = models.CharField(_("payment method"), max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    paid_to = models.CharField(_("paid to"), max_length=120, blank=True)
    reference = models.CharField(_("reference / receipt #"), max_length=80, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    recorded_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="expenses_recorded"
    )

    class Meta:
        verbose_name = _("expense")
        verbose_name_plural = _("expenses")
        ordering = ["-expense_date", "-created_at"]
        indexes = [
            models.Index(fields=["expense_date"]),
            models.Index(fields=["category"]),
        ]

    def __str__(self):
        return f"{self.expense_date} · {self.get_category_display()} · {self.amount} ؋"
