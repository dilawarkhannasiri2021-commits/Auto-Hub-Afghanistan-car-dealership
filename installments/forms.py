from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Installment


class GenerateScheduleForm(forms.Form):
    num_installments = forms.IntegerField(
        label=_("Number of installments"),
        min_value=1, max_value=60,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    start_date = forms.DateField(
        label=_("First payment date"),
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )


class InstallmentPaymentForm(forms.Form):
    amount = forms.DecimalField(
        label=_("Amount paid (AFN)"),
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    reference = forms.CharField(
        label=_("Reference"),
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
