from django.contrib import messages
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import DetailView, ListView, View

from core.mixins import RolePermissionRequiredMixin
from vehicles.models import Vehicle

from .forms import SaleForm, SalePaymentForm, SaleSearchForm
from .models import Sale
from .services import cancel_sale, finalize_sale, record_payment


class SaleListView(RolePermissionRequiredMixin, ListView):
    model = Sale
    permission_required = "sales.view_sale"
    template_name = "sales/sale_list.html"
    context_object_name = "sales"
    paginate_by = 20

    def get_queryset(self):
        qs = Sale.objects.select_related("vehicle", "customer", "salesman").all()
        form = SaleSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            status = form.cleaned_data.get("status")
            method = form.cleaned_data.get("payment_method")
            if q:
                qs = qs.filter(
                    Q(invoice_number__icontains=q)
                    | Q(vehicle__brand__icontains=q)
                    | Q(vehicle__model_name__icontains=q)
                    | Q(vehicle__stock_number__icontains=q)
                    | Q(customer__full_name__icontains=q)
                )
            if status:
                qs = qs.filter(status=status)
            if method:
                qs = qs.filter(payment_method=method)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = SaleSearchForm(self.request.GET or None)
        context["total_revenue"] = Sale.objects.filter(
            status=Sale.SaleStatus.COMPLETED
        ).aggregate(total=Sum("total_amount"))["total"] or 0
        return context


class SaleDetailView(RolePermissionRequiredMixin, DetailView):
    model = Sale
    permission_required = "sales.view_sale"
    template_name = "sales/sale_detail.html"
    context_object_name = "sale"

    def get_queryset(self):
        return Sale.objects.select_related(
            "vehicle", "customer", "salesman", "created_by"
        ).prefetch_related("payments")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["payment_form"] = SalePaymentForm()
        context["can_cancel"] = (
            self.object.status == Sale.SaleStatus.COMPLETED
            and self.request.user.has_perm("sales.change_sale")
        )
        return context


class POSView(RolePermissionRequiredMixin, View):
    """
    The main POS interface. GET renders the POS form; POST finalizes
    the sale via the service layer (atomic transaction).
    """
    permission_required = "sales.add_sale"
    template_name = "sales/pos.html"

    def get(self, request):
        form = SaleForm()
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = SaleForm(request.POST)
        if form.is_valid():
            try:
                sale = finalize_sale(form.cleaned_data, created_by=request.user)
                messages.success(
                    request,
                    _("Sale %(inv)s completed successfully.") % {"inv": sale.invoice_number},
                )
                return redirect("sales:detail", pk=sale.pk)
            except ValueError as e:
                messages.error(request, str(e))
        return render(request, self.template_name, {"form": form})


def cancel_sale_view(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if not request.user.has_perm("sales.change_sale"):
        messages.error(request, _("You do not have permission to cancel sales."))
        return redirect("sales:detail", pk=pk)
    if request.method == "POST":
        try:
            cancel_sale(sale, cancelled_by=request.user)
            messages.success(request, _("Sale %(inv)s has been cancelled.") % {"inv": sale.invoice_number})
        except ValueError as e:
            messages.error(request, str(e))
    return redirect("sales:detail", pk=pk)


def record_payment_view(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if not request.user.has_perm("sales.add_salepayment"):
        messages.error(request, _("You do not have permission to record payments."))
        return redirect("sales:detail", pk=pk)
    if request.method == "POST":
        form = SalePaymentForm(request.POST)
        if form.is_valid():
            try:
                record_payment(sale, form.cleaned_data, recorded_by=request.user)
                messages.success(request, _("Payment recorded."))
            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, _("Invalid payment data: %(errors)s") % {"errors": form.errors})
    return redirect("sales:detail", pk=pk)


def vehicle_price_ajax(request):
    """
    AJAX: given a vehicle pk, return its selling price + minimum price
    so the POS form can auto-populate the price field when a vehicle
    is selected, without a full page reload.
    """
    vehicle_id = request.GET.get("vehicle_id")
    if not vehicle_id:
        return JsonResponse({"error": "missing vehicle_id"}, status=400)
    try:
        vehicle = Vehicle.objects.get(pk=vehicle_id, status__in=["available", "reserved"])
        return JsonResponse({
            "selling_price": str(vehicle.selling_price),
            "minimum_price": str(vehicle.minimum_price or vehicle.selling_price),
            "stock_number": vehicle.stock_number,
            "label": f"{vehicle.year} {vehicle.brand} {vehicle.model_name}",
            "total_cost": str(vehicle.total_cost),
        })
    except Vehicle.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
