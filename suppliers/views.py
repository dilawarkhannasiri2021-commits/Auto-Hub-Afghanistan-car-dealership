from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry
from core.utils import log_activity

from .forms import SupplierForm, SupplierSearchForm
from .models import Supplier


class SupplierListView(RolePermissionRequiredMixin, ListView):
    model = Supplier
    permission_required = "suppliers.view_supplier"
    template_name = "suppliers/supplier_list.html"
    context_object_name = "suppliers"
    paginate_by = 20

    def get_queryset(self):
        qs = Supplier.objects.all()
        form = SupplierSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            if q:
                qs = qs.filter(
                    Q(company_name__icontains=q)
                    | Q(contact_person__icontains=q)
                    | Q(phone__icontains=q)
                )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = SupplierSearchForm(self.request.GET or None)
        return context


class SupplierDetailView(RolePermissionRequiredMixin, DetailView):
    model = Supplier
    permission_required = "suppliers.view_supplier"
    template_name = "suppliers/supplier_detail.html"
    context_object_name = "supplier"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Real relation: vehicles app's Vehicle.supplier FK already exists,
        # so "vehicles purchased" is genuine data, not a placeholder.
        context["vehicles_purchased"] = self.object.vehicles.all()[:25]
        return context


class SupplierCreateView(RolePermissionRequiredMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    permission_required = "suppliers.add_supplier"
    template_name = "suppliers/supplier_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.CREATE,
            target=self.object,
            description=_("Added supplier %(name)s") % {"name": self.object.company_name},
            request=self.request,
        )
        messages.success(self.request, _("Supplier added."))
        return response

    def get_success_url(self):
        return reverse("suppliers:detail", args=[self.object.pk])


class SupplierUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    permission_required = "suppliers.change_supplier"
    template_name = "suppliers/supplier_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.UPDATE,
            target=self.object,
            description=_("Updated supplier %(name)s") % {"name": self.object.company_name},
            request=self.request,
        )
        messages.success(self.request, _("Supplier updated."))
        return response

    def get_success_url(self):
        return reverse("suppliers:detail", args=[self.object.pk])


class SupplierDeleteView(RolePermissionRequiredMixin, DeleteView):
    model = Supplier
    permission_required = "suppliers.delete_supplier"
    template_name = "suppliers/supplier_confirm_delete.html"
    success_url = "/suppliers/"

    def form_valid(self, form):
        self.object = self.get_object()
        name = self.object.company_name
        self.object.delete()  # soft delete
        log_activity(
            self.request.user,
            AuditLogEntry.Action.DELETE,
            description=_("Moved supplier %(name)s to recycle bin") % {"name": name},
            request=self.request,
        )
        messages.success(self.request, _("Supplier moved to recycle bin."))
        from django.http import HttpResponseRedirect

        return HttpResponseRedirect(self.success_url)


class RecycleBinListView(RolePermissionRequiredMixin, ListView):
    model = Supplier
    permission_required = "suppliers.delete_supplier"
    template_name = "suppliers/recycle_bin.html"
    context_object_name = "suppliers"

    def get_queryset(self):
        return Supplier.all_objects.filter(is_deleted=True).order_by("-deleted_at")


def restore_supplier_view(request, pk):
    from django.shortcuts import get_object_or_404, redirect

    supplier = get_object_or_404(Supplier.all_objects, pk=pk, is_deleted=True)
    if not request.user.has_perm("suppliers.delete_supplier"):
        messages.error(request, _("You do not have permission to do that."))
        return redirect("suppliers:recycle_bin")
    supplier.restore()
    log_activity(
        request.user,
        AuditLogEntry.Action.RESTORE,
        target=supplier,
        description=_("Restored supplier %(name)s from recycle bin") % {"name": supplier.company_name},
        request=request,
    )
    messages.success(request, _("Supplier restored."))
    return redirect("suppliers:recycle_bin")
