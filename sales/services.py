"""
Sales service layer.

All the business logic that touches more than one model (Vehicle status
flip, SalePayment creation, audit logging) lives here rather than in
views or model.save(), so it can be:
  - called from both the web view and future API endpoints
  - tested in isolation without HTTP machinery
  - wrapped in a single atomic transaction (if one step fails, all fail)
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import AuditLogEntry
from core.utils import log_activity
from vehicles.models import Vehicle

from .models import Sale, SalePayment


@transaction.atomic
def finalize_sale(form_data: dict, created_by) -> Sale:
    """
    Create a Sale, record the initial payment(s), and flip the vehicle
    status to SOLD (or RESERVED for reservation-only sales).

    form_data keys mirror SaleForm.cleaned_data.
    Returns the saved Sale instance.
    Raises ValueError on business-rule violations that the form
    layer didn't (shouldn't) catch.
    """
    vehicle: Vehicle = form_data["vehicle"]
    payment_method = form_data["payment_method"]
    status = form_data.get("status", Sale.SaleStatus.COMPLETED)

    # Guard: don't double-sell
    if vehicle.status == Vehicle.Status.SOLD:
        raise ValueError(_("This vehicle is already marked as sold."))

    # Build the Sale
    sale = Sale(
        vehicle=vehicle,
        customer=form_data["customer"],
        salesman=created_by,
        sale_date=form_data["sale_date"],
        status=status,
        payment_method=payment_method,
        vehicle_price=form_data["vehicle_price"],
        discount_amount=form_data.get("discount_amount") or Decimal("0"),
        tax_amount=form_data.get("tax_amount") or Decimal("0"),
        commission_amount=form_data.get("commission_amount") or Decimal("0"),
        trade_in_value=form_data.get("trade_in_value") or Decimal("0"),
        trade_in_vehicle=form_data.get("trade_in_vehicle"),
        down_payment=form_data.get("down_payment") or Decimal("0"),
        notes=form_data.get("notes", ""),
        created_by=created_by,
    )
    # sale.save() auto-generates invoice_number and computes total_amount
    sale.save()

    today = timezone.localdate()

    # Record initial payment row(s)
    if payment_method == Sale.PaymentMethod.CASH:
        SalePayment.objects.create(
            sale=sale,
            method=SalePayment.Method.CASH,
            amount=sale.total_amount,
            payment_date=today,
            recorded_by=created_by,
        )

    elif payment_method == Sale.PaymentMethod.BANK:
        SalePayment.objects.create(
            sale=sale,
            method=SalePayment.Method.BANK,
            amount=sale.total_amount,
            payment_date=today,
            recorded_by=created_by,
        )

    elif payment_method == Sale.PaymentMethod.INSTALLMENT:
        down = sale.down_payment
        if down and down > 0:
            SalePayment.objects.create(
                sale=sale,
                method=SalePayment.Method.CASH,
                amount=down,
                payment_date=today,
                notes=_("Down payment"),
                recorded_by=created_by,
            )
        # Remaining balance → installments app will create the schedule
        # (plugged in once installments module is built)

    elif payment_method == Sale.PaymentMethod.TRADE_IN:
        if sale.trade_in_value > 0:
            SalePayment.objects.create(
                sale=sale,
                method=SalePayment.Method.TRADE_IN_CREDIT,
                amount=sale.trade_in_value,
                payment_date=today,
                recorded_by=created_by,
            )
        # Remaining balance after trade-in credit recorded as cash
        remaining = sale.total_amount - sale.trade_in_value
        if remaining > 0:
            SalePayment.objects.create(
                sale=sale,
                method=SalePayment.Method.CASH,
                amount=remaining,
                payment_date=today,
                recorded_by=created_by,
            )

    # Flip vehicle status
    if status == Sale.SaleStatus.COMPLETED:
        vehicle.status = Vehicle.Status.SOLD
    elif status == Sale.SaleStatus.RESERVATION:
        vehicle.status = Vehicle.Status.RESERVED
    vehicle.save(update_fields=["status", "updated_at"])

    log_activity(
        created_by,
        AuditLogEntry.Action.CREATE,
        target=sale,
        description=_("Sale %(inv)s finalized — %(vehicle)s to %(customer)s")
        % {
            "inv": sale.invoice_number,
            "vehicle": str(vehicle),
            "customer": str(sale.customer),
        },
    )

    return sale


@transaction.atomic
def cancel_sale(sale: Sale, cancelled_by) -> Sale:
    """
    Cancel a completed sale: restore vehicle to Available, mark sale
    cancelled, log it. Does NOT reverse financial records (those stay
    in the ledger for accounting purposes).
    """
    if sale.status == Sale.SaleStatus.CANCELLED:
        raise ValueError(_("Sale is already cancelled."))

    sale.status = Sale.SaleStatus.CANCELLED
    sale.save(update_fields=["status", "updated_at"])

    # Restore vehicle to available
    vehicle = sale.vehicle
    vehicle.status = Vehicle.Status.AVAILABLE
    vehicle.save(update_fields=["status", "updated_at"])

    log_activity(
        cancelled_by,
        AuditLogEntry.Action.STATUS_CHANGE,
        target=sale,
        description=_("Sale %(inv)s cancelled — %(vehicle)s returned to Available")
        % {"inv": sale.invoice_number, "vehicle": str(vehicle)},
    )

    return sale


@transaction.atomic
def record_payment(sale: Sale, form_data: dict, recorded_by) -> SalePayment:
    """
    Record an additional payment against an existing sale (used for
    installment payments received later). Updates sale balance.
    """
    payment = SalePayment.objects.create(
        sale=sale,
        method=form_data["method"],
        amount=form_data["amount"],
        payment_date=form_data["payment_date"],
        reference=form_data.get("reference", ""),
        notes=form_data.get("notes", ""),
        recorded_by=recorded_by,
    )

    log_activity(
        recorded_by,
        AuditLogEntry.Action.PAYMENT,
        target=sale,
        description=_("Payment %(amount)s recorded on %(inv)s")
        % {"amount": f"{payment.amount:,.0f} AFN", "inv": sale.invoice_number},
    )

    return payment
