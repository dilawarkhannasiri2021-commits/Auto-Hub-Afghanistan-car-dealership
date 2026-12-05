from django import forms
from django.utils.translation import gettext_lazy as _

from core.models import District

from .models import Customer, CustomerDocument


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        exclude = ["created_by", "is_deleted", "deleted_at"]
        widgets = {
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "father_name": forms.TextInput(attrs={"class": "form-control"}),
            "tazkira_number": forms.TextInput(attrs={"class": "form-control ah-mono"}),
            "passport_number": forms.TextInput(attrs={"class": "form-control ah-mono"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "whatsapp": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "province": forms.Select(attrs={"class": "form-select", "id": "id_province"}),
            "district": forms.Select(attrs={"class": "form-select", "id": "id_district"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "occupation": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Narrow districts to the selected province so the dropdown isn't
        # 400+ unrelated districts -- handled via JS for live cascading,
        # but the initial queryset here keeps the form valid on submit
        # even with JS disabled.
        if "province" in self.data:
            try:
                province_id = int(self.data.get("province"))
                self.fields["district"].queryset = District.objects.filter(province_id=province_id)
            except (TypeError, ValueError):
                self.fields["district"].queryset = District.objects.none()
        elif self.instance.pk and self.instance.province_id:
            self.fields["district"].queryset = District.objects.filter(province=self.instance.province_id)
        else:
            self.fields["district"].queryset = District.objects.none()

    def clean(self):
        cleaned = super().clean()
        tazkira = cleaned.get("tazkira_number")
        passport = cleaned.get("passport_number")
        if not tazkira and not passport:
            # Soft validation: warn via non-field error but still block save,
            # since dealership compliance needs at least one ID on file --
            # if this proves too strict in practice it's a one-line change
            # to a messages.warning() instead.
            raise forms.ValidationError(
                _("Please provide either a Tazkira number or a Passport number.")
            )
        return cleaned


class CustomerDocumentForm(forms.ModelForm):
    class Meta:
        model = CustomerDocument
        fields = ["title", "file"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class CustomerSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": _("Search name, phone, Tazkira..."),
        }),
    )
