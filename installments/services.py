"""
Installments service layer.
Handles schedule generation and payment collection, keeping the
business logic out of views and models.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import AuditLogEntry
from core.utils import log_activity
from sales.models import Sale, SalePayment

from .models import Installment


@transaction.atomic
def generate_schedule(sale: Sale, num_installments: int, start_date: date) -> list:
    """
    Create equal monthly Installment rows for an installment sale.
    The total to spread = sale.total_amount - sale.down_payment.
    Remainder from rounding goes onto the last installment.
    """
    if sale.payment_method != Sale.PaymentMethod.INSTALLMENT:
        raise ValueError(_("This sale is not an installment sale."))

    if Installment.objects.filter(sale=sale).exists():
        raise ValueError(_("A payment schedule already exists for this sale."))

    balance = sale.total_amount - sale.down_payment
    if balance <= 0:
        raise ValueError(_("No remaining balance to schedule."))

    per_installment = (balance / num_installments).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    installments = []

    for i in range(1, num_installments + 1):
        due = start_date + relativedelta(months=i - 1)
        amount = per_installment
        if i == num_installments:
            # absorb rounding difference in last installment
            paid_so_far = per_installment * (num_installments - 1)
            amount = balance - paid_so_far

        inst = Installment.objects.create(
            sale=sale,
            installment_number=i,
            due_date=due,
            amount_due=amount,
        )
        installments.append(inst)

    log_activity(
        None,
        AuditLogEntry.Action.CREATE,
        target=sale,
        description=_(
            "Generated %(n)s-installment schedule for %(inv)s"
        ) % {"n": num_installments, "inv": sale.invoice_number},
    )
    return installments


@transaction.atomic
def record_installment_payment(installment: Installment, amount: Decimal, recorded_by, reference: str = "") -> Installment:
    """
    Record a payment against a specific installment:
    - Updates installment amount_paid and refreshes status.
    - Creates a SalePayment row so the sale's balance_due stays accurate.
    """
    installment.amount_paid += amount
    installment.refresh_status()

    SalePayment.objects.create(
        sale=installment.sale,
        method=SalePayment.Method.INSTALLMENT_PAYMENT,
        amount=amount,
        payment_date=timezone.localdate(),
        reference=reference,
        recorded_by=recorded_by,
        notes=_("Installment #%(n)s") % {"n": installment.installment_number},
    )

    log_activity(
        recorded_by,
        AuditLogEntry.Action.PAYMENT,
        target=installment.sale,
        description=_("Installment #%(n)s payment %(amount)s on %(inv)s")
        % {
            "n": installment.installment_number,
            "amount": f"{amount:,.0f} ؋",
            "inv": installment.sale.invoice_number,
        },
    )
    return installment


def mark_overdue_installments():
    """
    Utility: scans all pending/partial installments past their due date
    and marks them overdue. Called from a management command or cron.
    """
    today = timezone.localdate()
    updated = (
        Installment.objects.filter(
            due_date__lt=today,
            status__in=[Installment.Status.PENDING, Installment.Status.PARTIAL],
        ).update(status=Installment.Status.OVERDUE)
    )
    return updated
