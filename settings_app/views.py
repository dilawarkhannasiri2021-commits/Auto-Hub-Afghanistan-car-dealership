from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView

from core.mixins import RolePermissionRequiredMixin
from core.models import CompanyProfile
from core.utils import get_company_profile, invalidate_company_profile_cache


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        exclude = ["updated_at"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "logo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "stamp": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "whatsapp": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "base_currency": forms.Select(attrs={"class": "form-select"}),
            "usd_exchange_rate": forms.NumberInput(attrs={"class": "form-control"}),
            "enable_usd_display": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "tax_rate_percent": forms.NumberInput(attrs={"class": "form-control"}),
            "invoice_footer_note": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "default_theme": forms.Select(attrs={"class": "form-select"}),
        }


class SettingsIndexView(RolePermissionRequiredMixin, TemplateView):
    permission_required = "core.change_companyprofile"
    template_name = "settings_app/index.html"

    def get(self, request, *args, **kwargs):
        profile = get_company_profile()
        form = CompanyProfileForm(instance=profile)
        return render(request, self.template_name, {"form": form, "profile": profile})

    def post(self, request, *args, **kwargs):
        profile = get_company_profile()
        form = CompanyProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            invalidate_company_profile_cache()
            messages.success(request, _("Settings saved successfully."))
            return redirect("settings_app:index")
        return render(request, self.template_name, {"form": form, "profile": profile})
