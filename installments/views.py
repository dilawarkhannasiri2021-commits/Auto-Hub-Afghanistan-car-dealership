from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.generic import ListView, TemplateView

from core.mixins import RolePermissionRequiredMixin
from sales.models import Sale

from .forms import GenerateScheduleForm, InstallmentPaymentForm
from .models import Installment
from .services import generate_schedule, record_installment_payment


class InstallmentListView(RolePermissionRequiredMixin, ListView):
    """All installments, filterable by status — the main collections view."""
    model = Installment
    permission_required = "installments.view_installment"
    template_name = "installments/installment_list.html"
    context_object_name = "installments"
    paginate_by = 25

    def get_queryset(self):
        qs = Installment.objects.select_related(
            "sale__vehicle", "sale__customer"
        ).all()
        status = self.request.GET.get("status")
        if status:
            qs = qs.filter(status=status)
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(
                Q(sale__invoice_number__icontains=q)
                | Q(sale__customer__full_name__icontains=q)
                | Q(sale__vehicle__stock_number__icontains=q)
            )
        return qs.order_by("due_date")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = timezone.localdate()
        ctx["status_choices"] = Installment.Status.choices
        ctx["current_status"] = self.request.GET.get("status", "")
        ctx["overdue_count"] = Installment.objects.filter(
            due_date__lt=today, status__in=["pending", "partial"]
        ).count()
        ctx["total_pending"] = Installment.objects.filter(
            status__in=["pending", "partial", "overdue"]
        ).aggregate(t=Sum("amount_due"))["t"] or 0
        return ctx


class SaleInstallmentsView(RolePermissionRequiredMixin, TemplateView):
    """Schedule view for a specific sale — generate or display."""
    permission_required = "installments.view_installment"
    template_name = "installments/sale_schedule.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        sale = get_object_or_404(Sale, pk=self.kwargs["sale_pk"])
        ctx["sale"] = sale
        ctx["installments"] = sale.installments.all()
        ctx["generate_form"] = GenerateScheduleForm()
        ctx["payment_form"] = InstallmentPaymentForm()
        ctx["balance_due"] = sale.balance_due
        return ctx


def generate_schedule_view(request, sale_pk):
    sale = get_object_or_404(Sale, pk=sale_pk)
    if not request.user.has_perm("installments.add_installment"):
        messages.error(request, _("Permission denied."))
        return redirect("installments:sale_schedule", sale_pk=sale_pk)
    if request.method == "POST":
        form = GenerateScheduleForm(request.POST)
        if form.is_valid():
            try:
                insts = generate_schedule(
                    sale,
                    form.cleaned_data["num_installments"],
                    form.cleaned_data["start_date"],
                )
                messages.success(
                    request,
                    _("%(n)s installments scheduled.") % {"n": len(insts)},
                )
            except ValueError as e:
                messages.error(request, str(e))
    return redirect("installments:sale_schedule", sale_pk=sale_pk)


def record_payment_view(request, pk):
    installment = get_object_or_404(Installment, pk=pk)
    if not request.user.has_perm("installments.change_installment"):
        messages.error(request, _("Permission denied."))
        return redirect("installments:sale_schedule", sale_pk=installment.sale_id)
    if request.method == "POST":
        form = InstallmentPaymentForm(request.POST)
        if form.is_valid():
            try:
                record_installment_payment(
                    installment,
                    form.cleaned_data["amount"],
                    recorded_by=request.user,
                    reference=form.cleaned_data.get("reference", ""),
                )
                messages.success(request, _("Payment recorded."))
            except Exception as e:
                messages.error(request, str(e))
    return redirect("installments:sale_schedule", sale_pk=installment.sale_id)
