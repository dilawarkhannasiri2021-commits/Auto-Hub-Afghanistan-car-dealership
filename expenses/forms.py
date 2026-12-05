from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        exclude = ["is_deleted", "deleted_at", "recorded_by"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "expense_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "paid_to": forms.TextInput(attrs={"class": "form-control"}),
            "reference": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["expense_date"].initial = timezone.localdate()


class ExpenseSearchForm(forms.Form):
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": _("Search...")}))
    category = forms.ChoiceField(
        required=False,
        choices=[("", _("All categories"))] + list(Expense.Category.choices),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
