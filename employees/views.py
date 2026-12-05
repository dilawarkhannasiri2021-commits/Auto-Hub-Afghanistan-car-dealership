from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry
from core.utils import log_activity

from .forms import AttendanceForm, EmployeeForm, EmployeeSearchForm
from .models import Employee


class EmployeeListView(RolePermissionRequiredMixin, ListView):
    model = Employee
    permission_required = "employees.view_employee"
    template_name = "employees/employee_list.html"
    context_object_name = "employees"
    paginate_by = 20

    def get_queryset(self):
        qs = Employee.objects.select_related("department").all()
        form = EmployeeSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            if q:
                qs = qs.filter(Q(full_name__icontains=q) | Q(phone__icontains=q) | Q(position__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["search_form"] = EmployeeSearchForm(self.request.GET or None)
        return ctx


class EmployeeDetailView(RolePermissionRequiredMixin, DetailView):
    model = Employee
    permission_required = "employees.view_employee"
    template_name = "employees/employee_detail.html"
    context_object_name = "employee"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["attendance_form"] = AttendanceForm()
        ctx["recent_attendance"] = self.object.attendance_records.all()[:30]
        return ctx


class EmployeeCreateView(RolePermissionRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    permission_required = "employees.add_employee"
    template_name = "employees/employee_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        log_activity(self.request.user, AuditLogEntry.Action.CREATE, target=self.object,
                     description=_("Added employee %(name)s") % {"name": self.object.full_name},
                     request=self.request)
        messages.success(self.request, _("Employee added."))
        return response

    def get_success_url(self):
        return reverse("employees:detail", args=[self.object.pk])


class EmployeeUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    permission_required = "employees.change_employee"
    template_name = "employees/employee_form.html"

    def get_success_url(self):
        return reverse("employees:detail", args=[self.object.pk])


def add_attendance_view(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if not request.user.has_perm("employees.change_employee"):
        messages.error(request, _("Permission denied."))
        return redirect("employees:detail", pk=pk)
    if request.method == "POST":
        form = AttendanceForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.employee = employee
            try:
                record.save()
                messages.success(request, _("Attendance recorded."))
            except Exception:
                messages.error(request, _("Attendance for this date already recorded."))
    return redirect("employees:detail", pk=pk)
