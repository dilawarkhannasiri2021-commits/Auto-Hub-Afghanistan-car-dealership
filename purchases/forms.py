from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .models import Purchase, PurchaseDocument


class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        exclude = ["purchase_number", "total_cost", "is_deleted", "deleted_at", "created_by"]
        widgets = {
            "vehicle": forms.Select(attrs={"class": "form-select"}),
            "supplier": forms.Select(attrs={"class": "form-select"}),
            "purchase_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "purchase_price": forms.NumberInput(attrs={"class": "form-control"}),
            "extra_costs": forms.NumberInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["purchase_date"].initial = timezone.localdate()


class PurchaseDocumentForm(forms.ModelForm):
    class Meta:
        model = PurchaseDocument
        fields = ["title", "file"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class PurchaseSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": _("Search purchase #, vehicle...")}),
    )
