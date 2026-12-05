from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.contrib.auth.views import (
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, ListView, UpdateView

from core.mixins import RolePermissionRequiredMixin
from core.models import AuditLogEntry
from core.utils import log_activity

from .forms import LoginForm, ProfileForm, StaffCreationForm
from .models import User


class LoginView(DjangoLoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        # "Remember me" controls session lifetime: unchecked -> session
        # cookie expires when the browser closes (the offline-desktop-app
        # default makes this less critical, but still respected for the
        # browser-dev workflow).
        if not form.cleaned_data.get("remember_me"):
            self.request.session.set_expiry(0)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.LOGIN,
            description=_("User logged in"),
            request=self.request,
        )
        return response

    def get_success_url(self):
        return reverse_lazy("dashboard:home")


@login_required
def logout_view(request):
    log_activity(
        request.user,
        AuditLogEntry.Action.LOGOUT,
        description=_("User logged out"),
        request=request,
    )
    auth_logout(request)
    return redirect("accounts:login")


@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _("Profile updated successfully."))
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})


def _style_form_fields(form):
    for field in form.fields.values():
        existing = field.widget.attrs.get("class", "")
        field.widget.attrs["class"] = (existing + " form-control").strip()
    return form


@login_required
def change_password_view(request):
    if request.method == "POST":
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            user.must_change_password = False
            user.save(update_fields=["must_change_password"])
            from django.contrib.auth import update_session_auth_hash

            update_session_auth_hash(request, user)
            messages.success(request, _("Password changed successfully."))
            return redirect("dashboard:home")
    else:
        form = PasswordChangeForm(user=request.user)
    _style_form_fields(form)
    return render(request, "accounts/change_password.html", {"form": form})


class StaffListView(RolePermissionRequiredMixin, ListView):
    model = User
    permission_required = "accounts.view_user"
    template_name = "accounts/staff_list.html"
    context_object_name = "staff_members"
    paginate_by = 25

    def get_queryset(self):
        return User.objects.all().order_by("first_name", "last_name")


class StaffCreateView(RolePermissionRequiredMixin, CreateView):
    model = User
    form_class = StaffCreationForm
    permission_required = "accounts.add_user"
    template_name = "accounts/staff_form.html"
    success_url = reverse_lazy("accounts:staff_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.CREATE,
            target=self.object,
            description=_("Created staff account: %(username)s")
            % {"username": self.object.username},
            request=self.request,
        )
        messages.success(self.request, _("Staff account created."))
        return response


class StaffUpdateView(RolePermissionRequiredMixin, UpdateView):
    model = User
    fields = ["first_name", "last_name", "email", "phone", "role", "is_active_employee"]
    permission_required = "accounts.change_user"
    template_name = "accounts/staff_form.html"
    success_url = reverse_lazy("accounts:staff_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_activity(
            self.request.user,
            AuditLogEntry.Action.UPDATE,
            target=self.object,
            description=_("Updated staff account: %(username)s")
            % {"username": self.object.username},
            request=self.request,
        )
        return response


class AutoHubPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.html"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class AutoHubPasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class AutoHubPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class AutoHubPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"
