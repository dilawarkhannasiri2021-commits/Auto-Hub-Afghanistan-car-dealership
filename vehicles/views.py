from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry
from core.utils import log_activity

from .forms import (
    ServiceRecordForm,
    VehicleDocumentForm,
    VehicleForm,
    VehicleImageFormSet,
    VehicleSearchForm,
)
from .models import Vehicle


class VehicleListView(RolePermissionRequiredMixin, ListView):
    model = Vehicle
    permission_required = "vehicles.view_vehicle"
    template_name = "vehicles/vehicle_list.html"
    context_object_name = "vehicles"
    paginate_by = 20

    def get_queryset(self):
        qs = Vehicle.objects.select_related("supplier").all()
        form = VehicleSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            status = form.cleaned_data.get("status")
            brand = form.cleaned_data.get("brand")
            if q:
                qs = qs.filter(
                    Q(stock_number__icontains=q)
                    | Q(vin__icontains=q)
                    | Q(brand__icontains=q)
                    | Q(model_name__icontains=q)
                    | Q(plate_number__icontains=q)
                )
            if status:
                qs = qs.filter(status=status)
            if brand:
                qs = qs.filter(brand__icontains=brand)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = VehicleSearchForm(self.request.GET or None)
        context["status_counts"] = {
            choice_value: Vehicle.objects.filter(status=choice_value).count()
            for choice_value, _label in Vehicle.Status.choices
        }
        return context


class VehicleDetailView(RolePermissionRequiredMixin, DetailView):
    model = Vehicle
    permission_required = "vehicles.view_vehicle"
    template_name = "vehicles/vehicle_detail.html"
    context_object_name = "vehicle"

    def get_queryset(self):
        return Vehicle.objects.select_related("supplier").prefetch_related(
            "images", "documents", "service_records"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["service_form"] = ServiceRecordForm()
        context["document_form"] = VehicleDocumentForm()
        context["status_choices"] = Vehicle.Status.choices
        return context


class VehicleCreateView(RolePermissionRequiredMixin, CreateView):
    model = Vehicle
    form_class = VehicleForm
    permission_required = "vehicles.add_vehicle"
    template_name = "vehicles/vehicle_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context["image_formset"] = VehicleImageFormSet(self.request.POST, self.request.FILES)
        else:
            context["image_formset"] = VehicleImageFormSet()
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        image_formset = context["image_formset"]
        form.instance.created_by = self.request.user

        if not image_formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form))

        response = super().form_valid(form)
        image_formset.instance = self.object
        image_formset.save()

        log_activity(
            self.request.user,
            AuditLogEntry.Action.CREATE,
            target=self.object,
            description=_("Added vehicle %(stock)s") % {"stock": self.object.stock_number},
            request=self.request,
        )
        messages.success(self.request, _("Vehicle added to inventory."))
        return response

    def get_success_url(self):
        return reverse("vehicles:detail", args=[self.object.pk])


class VehicleUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = Vehicle
    form_class = VehicleForm
    permission_required = "vehicles.change_vehicle"
    template_name = "vehicles/vehicle_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context["image_formset"] = VehicleImageFormSet(
                self.request.POST, self.request.FILES, instance=self.object
            )
        else:
            context["image_formset"] = VehicleImageFormSet(instance=self.object)
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        image_formset = context["image_formset"]

        if not image_formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form))

        response = super().form_valid(form)
        image_formset.instance = self.object
        image_formset.save()

        log_activity(
            self.request.user,
            AuditLogEntry.Action.UPDATE,
            target=self.object,
            description=_("Updated vehicle %(stock)s") % {"stock": self.object.stock_number},
            request=self.request,
        )
        messages.success(self.request, _("Vehicle updated."))
        return response

    def get_success_url(self):
        return reverse("vehicles:detail", args=[self.object.pk])


class VehicleDeleteView(RolePermissionRequiredMixin, DeleteView):
    """Soft delete -- see core.models.SoftDeleteModel. Moves the vehicle
    to the recycle bin rather than destroying the record."""

    model = Vehicle
    permission_required = "vehicles.delete_vehicle"
    template_name = "vehicles/vehicle_confirm_delete.html"
    success_url = "/vehicles/"

    def form_valid(self, form):
        self.object = self.get_object()
        stock = self.object.stock_number
        self.object.delete()  # soft delete (default, hard=False)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.DELETE,
            description=_("Moved vehicle %(stock)s to recycle bin") % {"stock": stock},
            request=self.request,
        )
        messages.success(self.request, _("Vehicle moved to recycle bin."))
        from django.http import HttpResponseRedirect

        return HttpResponseRedirect(self.success_url)


def change_status_view(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    if not request.user.has_perm("vehicles.change_vehicle"):
        messages.error(request, _("You do not have permission to change vehicle status."))
        return redirect("vehicles:detail", pk=pk)

    if request.method == "POST":
        new_status = request.POST.get("status")
        valid_statuses = dict(Vehicle.Status.choices)
        if new_status in valid_statuses:
            old_status = vehicle.get_status_display()
            vehicle.status = new_status
            vehicle.save(update_fields=["status", "updated_at"])
            log_activity(
                request.user,
                AuditLogEntry.Action.STATUS_CHANGE,
                target=vehicle,
                description=_("%(stock)s: %(old)s -> %(new)s")
                % {"stock": vehicle.stock_number, "old": old_status, "new": vehicle.get_status_display()},
                request=request,
            )
            messages.success(request, _("Status updated to %(status)s.") % {"status": vehicle.get_status_display()})
        else:
            messages.error(request, _("Invalid status."))
    return redirect("vehicles:detail", pk=pk)


def add_service_record_view(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    if not request.user.has_perm("vehicles.change_vehicle"):
        messages.error(request, _("You do not have permission to do that."))
        return redirect("vehicles:detail", pk=pk)

    if request.method == "POST":
        form = ServiceRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.vehicle = vehicle
            record.save()
            log_activity(
                request.user,
                AuditLogEntry.Action.CREATE,
                target=vehicle,
                description=_("Added service record for %(stock)s") % {"stock": vehicle.stock_number},
                request=request,
            )
            messages.success(request, _("Service record added."))
        else:
            messages.error(request, _("Could not save service record: %(errors)s") % {"errors": form.errors})
    return redirect("vehicles:detail", pk=pk)


def add_document_view(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    if not request.user.has_perm("vehicles.change_vehicle"):
        messages.error(request, _("You do not have permission to do that."))
        return redirect("vehicles:detail", pk=pk)

    if request.method == "POST":
        form = VehicleDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.vehicle = vehicle
            document.save()
            messages.success(request, _("Document uploaded."))
        else:
            messages.error(request, _("Could not upload document."))
    return redirect("vehicles:detail", pk=pk)


class RecycleBinListView(RolePermissionRequiredMixin, ListView):
    """Recycle bin: shows soft-deleted vehicles, with a restore action."""

    model = Vehicle
    permission_required = "vehicles.delete_vehicle"
    template_name = "vehicles/recycle_bin.html"
    context_object_name = "vehicles"

    def get_queryset(self):
        return Vehicle.all_objects.filter(is_deleted=True).order_by("-deleted_at")


def restore_vehicle_view(request, pk):
    vehicle = get_object_or_404(Vehicle.all_objects, pk=pk, is_deleted=True)
    if not request.user.has_perm("vehicles.delete_vehicle"):
        messages.error(request, _("You do not have permission to do that."))
        return redirect("vehicles:recycle_bin")
    vehicle.restore()
    log_activity(
        request.user,
        AuditLogEntry.Action.RESTORE,
        target=vehicle,
        description=_("Restored vehicle %(stock)s from recycle bin") % {"stock": vehicle.stock_number},
        request=request,
    )
    messages.success(request, _("Vehicle restored."))
    return redirect("vehicles:recycle_bin")
