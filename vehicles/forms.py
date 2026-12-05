from django import forms
from django.utils.translation import gettext_lazy as _

from .models import ServiceRecord, Vehicle, VehicleDocument, VehicleImage

NUMERIC_WIDGET = forms.NumberInput(attrs={"class": "form-control"})


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        exclude = ["created_by", "is_deleted", "deleted_at", "qr_code_token", "stock_number"]
        widgets = {
            "vin": forms.TextInput(attrs={"class": "form-control ah-mono", "maxlength": 17}),
            "engine_number": forms.TextInput(attrs={"class": "form-control ah-mono"}),
            "chassis_number": forms.TextInput(attrs={"class": "form-control ah-mono"}),
            "plate_number": forms.TextInput(attrs={"class": "form-control"}),
            "brand": forms.TextInput(attrs={"class": "form-control"}),
            "model_name": forms.TextInput(attrs={"class": "form-control"}),
            "trim": forms.TextInput(attrs={"class": "form-control"}),
            "year": forms.NumberInput(attrs={"class": "form-control"}),
            "color": forms.TextInput(attrs={"class": "form-control"}),
            "mileage_km": NUMERIC_WIDGET,
            "fuel_type": forms.Select(attrs={"class": "form-select"}),
            "transmission": forms.Select(attrs={"class": "form-select"}),
            "body_type": forms.Select(attrs={"class": "form-select"}),
            "drive_type": forms.Select(attrs={"class": "form-select"}),
            "doors": NUMERIC_WIDGET,
            "seats": NUMERIC_WIDGET,
            "supplier": forms.Select(attrs={"class": "form-select"}),
            "purchase_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "import_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "import_country": forms.TextInput(attrs={"class": "form-control"}),
            "purchase_cost": NUMERIC_WIDGET,
            "transport_cost": NUMERIC_WIDGET,
            "customs_cost": NUMERIC_WIDGET,
            "repair_cost": NUMERIC_WIDGET,
            "accessories_cost": NUMERIC_WIDGET,
            "other_cost": NUMERIC_WIDGET,
            "selling_price": NUMERIC_WIDGET,
            "minimum_price": NUMERIC_WIDGET,
            "status": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }

    def clean_vin(self):
        vin = self.cleaned_data["vin"].strip().upper()
        if len(vin) != 17:
            raise forms.ValidationError(_("VIN must be exactly 17 characters."))
        qs = Vehicle.objects.filter(vin=vin)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(_("A vehicle with this VIN already exists."))
        return vin

    def clean(self):
        cleaned = super().clean()
        selling_price = cleaned.get("selling_price")
        minimum_price = cleaned.get("minimum_price")
        if selling_price is not None and minimum_price is not None and minimum_price > selling_price:
            self.add_error(
                "minimum_price",
                _("Minimum price cannot be higher than the selling price."),
            )
        return cleaned


class VehicleImageForm(forms.ModelForm):
    class Meta:
        model = VehicleImage
        fields = ["image", "is_primary", "caption"]
        widgets = {
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "caption": forms.TextInput(attrs={"class": "form-control"}),
        }


VehicleImageFormSet = forms.inlineformset_factory(
    Vehicle, VehicleImage, form=VehicleImageForm, extra=3, can_delete=True
)


class VehicleDocumentForm(forms.ModelForm):
    class Meta:
        model = VehicleDocument
        fields = ["title", "file"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class ServiceRecordForm(forms.ModelForm):
    class Meta:
        model = ServiceRecord
        fields = ["service_date", "description", "cost", "performed_by"]
        widgets = {
            "service_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "cost": NUMERIC_WIDGET,
            "performed_by": forms.TextInput(attrs={"class": "form-control"}),
        }


class VehicleSearchForm(forms.Form):
    """Powers the 'Search Everywhere' style filter bar on the vehicle list."""

    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": _("Search stock #, VIN, brand, model..."),
        }),
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", _("All statuses"))] + list(Vehicle.Status.choices),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    brand = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": _("Brand")}),
    )
