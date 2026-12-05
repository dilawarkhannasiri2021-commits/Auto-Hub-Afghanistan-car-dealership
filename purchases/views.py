from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry
from core.utils import log_activity

from .forms import PurchaseDocumentForm, PurchaseForm, PurchaseSearchForm
from .models import Purchase


class PurchaseListView(RolePermissionRequiredMixin, ListView):
    model = Purchase
    permission_required = "purchases.view_purchase"
    template_name = "purchases/purchase_list.html"
    context_object_name = "purchases"
    paginate_by = 20

    def get_queryset(self):
        qs = Purchase.objects.select_related("vehicle", "supplier").all()
        form = PurchaseSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            if q:
                qs = qs.filter(
                    Q(purchase_number__icontains=q)
                    | Q(vehicle__brand__icontains=q)
                    | Q(vehicle__stock_number__icontains=q)
                    | Q(supplier__company_name__icontains=q)
                )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["search_form"] = PurchaseSearchForm(self.request.GET or None)
        ctx["total_spent"] = Purchase.objects.aggregate(t=Sum("total_cost"))["t"] or 0
        return ctx


class PurchaseDetailView(RolePermissionRequiredMixin, DetailView):
    model = Purchase
    permission_required = "purchases.view_purchase"
    template_name = "purchases/purchase_detail.html"
    context_object_name = "purchase"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["document_form"] = PurchaseDocumentForm()
        return ctx


class PurchaseCreateView(RolePermissionRequiredMixin, CreateView):
    model = Purchase
    form_class = PurchaseForm
    permission_required = "purchases.add_purchase"
    template_name = "purchases/purchase_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        log_activity(self.request.user, AuditLogEntry.Action.CREATE, target=self.object,
                     description=_("Purchase %(num)s recorded") % {"num": self.object.purchase_number},
                     request=self.request)
        messages.success(self.request, _("Purchase recorded."))
        return response

    def get_success_url(self):
        return reverse("purchases:detail", args=[self.object.pk])


class PurchaseUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = Purchase
    form_class = PurchaseForm
    permission_required = "purchases.change_purchase"
    template_name = "purchases/purchase_form.html"

    def get_success_url(self):
        return reverse("purchases:detail", args=[self.object.pk])


def add_document_view(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    if not request.user.has_perm("purchases.change_purchase"):
        messages.error(request, _("Permission denied."))
        return redirect("purchases:detail", pk=pk)
    if request.method == "POST":
        form = PurchaseDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.purchase = purchase
            doc.save()
            messages.success(request, _("Document uploaded."))
    return redirect("purchases:detail", pk=pk)
