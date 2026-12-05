from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry, District
from core.utils import log_activity

from .forms import CustomerDocumentForm, CustomerForm, CustomerSearchForm
from .models import Customer


class CustomerListView(RolePermissionRequiredMixin, ListView):
    model = Customer
    permission_required = "customers.view_customer"
    template_name = "customers/customer_list.html"
    context_object_name = "customers"
    paginate_by = 20

    def get_queryset(self):
        qs = Customer.objects.select_related("province", "district").all()
        form = CustomerSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            if q:
                qs = qs.filter(
                    Q(full_name__icontains=q)
                    | Q(phone__icontains=q)
                    | Q(tazkira_number__icontains=q)
                    | Q(passport_number__icontains=q)
                )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = CustomerSearchForm(self.request.GET or None)
        return context


class CustomerDetailView(RolePermissionRequiredMixin, DetailView):
    model = Customer
    permission_required = "customers.view_customer"
    template_name = "customers/customer_detail.html"
    context_object_name = "customer"

    def get_queryset(self):
        return Customer.objects.select_related("province", "district").prefetch_related("documents")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["document_form"] = CustomerDocumentForm()
        # TODO(module:sales): real purchase history once Sale model exists
        context["purchase_history"] = []
        # TODO(module:installments): real installment history
        context["installment_history"] = []
        return context


class CustomerCreateView(RolePermissionRequiredMixin, CreateView):
    model = Customer
    form_class = CustomerForm
    permission_required = "customers.add_customer"
    template_name = "customers/customer_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.CREATE,
            target=self.object,
            description=_("Added customer %(name)s") % {"name": self.object.full_name},
            request=self.request,
        )
        messages.success(self.request, _("Customer added."))
        return response

    def get_success_url(self):
        return reverse("customers:detail", args=[self.object.pk])


class CustomerUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = Customer
    form_class = CustomerForm
    permission_required = "customers.change_customer"
    template_name = "customers/customer_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.UPDATE,
            target=self.object,
            description=_("Updated customer %(name)s") % {"name": self.object.full_name},
            request=self.request,
        )
        messages.success(self.request, _("Customer updated."))
        return response

    def get_success_url(self):
        return reverse("customers:detail", args=[self.object.pk])


class CustomerDeleteView(RolePermissionRequiredMixin, DeleteView):
    model = Customer
    permission_required = "customers.delete_customer"
    template_name = "customers/customer_confirm_delete.html"
    success_url = "/customers/"

    def form_valid(self, form):
        self.object = self.get_object()
        name = self.object.full_name
        self.object.delete()  # soft delete
        log_activity(
            self.request.user,
            AuditLogEntry.Action.DELETE,
            description=_("Moved customer %(name)s to recycle bin") % {"name": name},
            request=self.request,
        )
        messages.success(self.request, _("Customer moved to recycle bin."))
        from django.http import HttpResponseRedirect

        return HttpResponseRedirect(self.success_url)


def add_document_view(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if not request.user.has_perm("customers.change_customer"):
        messages.error(request, _("You do not have permission to do that."))
        return redirect("customers:detail", pk=pk)

    if request.method == "POST":
        form = CustomerDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.customer = customer
            document.save()
            messages.success(request, _("Document uploaded."))
        else:
            messages.error(request, _("Could not upload document."))
    return redirect("customers:detail", pk=pk)


def districts_for_province(request):
    """AJAX endpoint powering the cascading province -> district select
    on the customer form."""
    province_id = request.GET.get("province")
    districts = District.objects.filter(province_id=province_id).values("id", "name_en") if province_id else []
    return JsonResponse({"districts": list(districts)})


class RecycleBinListView(RolePermissionRequiredMixin, ListView):
    model = Customer
    permission_required = "customers.delete_customer"
    template_name = "customers/recycle_bin.html"
    context_object_name = "customers"

    def get_queryset(self):
        return Customer.all_objects.filter(is_deleted=True).order_by("-deleted_at")


def restore_customer_view(request, pk):
    customer = get_object_or_404(Customer.all_objects, pk=pk, is_deleted=True)
    if not request.user.has_perm("customers.delete_customer"):
        messages.error(request, _("You do not have permission to do that."))
        return redirect("customers:recycle_bin")
    customer.restore()
    log_activity(
        request.user,
        AuditLogEntry.Action.RESTORE,
        target=customer,
        description=_("Restored customer %(name)s from recycle bin") % {"name": customer.full_name},
        request=request,
    )
    messages.success(request, _("Customer restored."))
    return redirect("customers:recycle_bin")
