from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry
from core.utils import log_activity

from .forms import ExpenseForm, ExpenseSearchForm
from .models import Expense


class ExpenseListView(RolePermissionRequiredMixin, ListView):
    model = Expense
    permission_required = "expenses.view_expense"
    template_name = "expenses/expense_list.html"
    context_object_name = "expenses"
    paginate_by = 25

    def get_queryset(self):
        qs = Expense.objects.all()
        form = ExpenseSearchForm(self.request.GET or None)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            cat = form.cleaned_data.get("category")
            if q:
                qs = qs.filter(Q(title__icontains=q) | Q(paid_to__icontains=q))
            if cat:
                qs = qs.filter(category=cat)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["search_form"] = ExpenseSearchForm(self.request.GET or None)
        ctx["total_expenses"] = Expense.objects.aggregate(t=Sum("amount"))["t"] or 0
        ctx["by_category"] = (
            Expense.objects.values("category")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        return ctx


class ExpenseCreateView(RolePermissionRequiredMixin, CreateView):
    model = Expense
    form_class = ExpenseForm
    permission_required = "expenses.add_expense"
    template_name = "expenses/expense_form.html"

    def form_valid(self, form):
        form.instance.recorded_by = self.request.user
        response = super().form_valid(form)
        log_activity(self.request.user, AuditLogEntry.Action.CREATE, target=self.object,
                     description=_("Expense: %(title)s %(amount)s ؋") % {
                         "title": self.object.title, "amount": self.object.amount},
                     request=self.request)
        messages.success(self.request, _("Expense recorded."))
        return response

    def get_success_url(self):
        return reverse("expenses:list")


class ExpenseUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = Expense
    form_class = ExpenseForm
    permission_required = "expenses.change_expense"
    template_name = "expenses/expense_form.html"

    def get_success_url(self):
        return reverse("expenses:list")


class ExpenseDeleteView(RolePermissionRequiredMixin, DeleteView):
    model = Expense
    permission_required = "expenses.delete_expense"
    template_name = "expenses/expense_confirm_delete.html"
    success_url = "/expenses/"

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.delete()
        messages.success(self.request, _("Expense deleted."))
        from django.http import HttpResponseRedirect
        return HttpResponseRedirect(self.success_url)
