from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Sale, SalePayment


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = [
            "vehicle", "customer", "sale_date", "status", "payment_method",
            "vehicle_price", "discount_amount", "tax_amount", "commission_amount",
            "trade_in_value", "trade_in_vehicle", "down_payment", "notes",
        ]
        widgets = {
            "vehicle": forms.Select(attrs={"class": "form-select"}),
            "customer": forms.Select(attrs={"class": "form-select"}),
            "sale_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "vehicle_price": forms.NumberInput(attrs={"class": "form-control", "id": "id_vehicle_price"}),
            "discount_amount": forms.NumberInput(attrs={"class": "form-control", "id": "id_discount_amount"}),
            "tax_amount": forms.NumberInput(attrs={"class": "form-control", "id": "id_tax_amount"}),
            "commission_amount": forms.NumberInput(attrs={"class": "form-control", "id": "id_commission_amount"}),
            "trade_in_value": forms.NumberInput(attrs={"class": "form-control", "id": "id_trade_in_value"}),
            "trade_in_vehicle": forms.Select(attrs={"class": "form-select"}),
            "down_payment": forms.NumberInput(attrs={"class": "form-control", "id": "id_down_payment"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from vehicles.models import Vehicle
        # only allow available/reserved vehicles in a new sale
        self.fields["vehicle"].queryset = Vehicle.objects.filter(
            status__in=["available", "reserved"]
        )
        self.fields["trade_in_vehicle"].queryset = Vehicle.objects.none()
        self.fields["trade_in_vehicle"].required = False
        self.fields["down_payment"].required = False
        self.fields["sale_date"].initial = timezone.localdate()

    def clean(self):
        cleaned = super().clean()
        vehicle = cleaned.get("vehicle")
        vehicle_price = cleaned.get("vehicle_price")
        discount = cleaned.get("discount_amount", 0) or 0
        trade_in = cleaned.get("trade_in_value", 0) or 0
        tax = cleaned.get("tax_amount", 0) or 0
        commission = cleaned.get("commission_amount", 0) or 0
        payment_method = cleaned.get("payment_method")
        down_payment = cleaned.get("down_payment", 0) or 0

        if vehicle_price is not None and vehicle_price <= 0:
            self.add_error("vehicle_price", _("Selling price must be greater than zero."))

        if vehicle_price and discount and discount >= vehicle_price:
            self.add_error("discount_amount", _("Discount cannot exceed the vehicle price."))

        if vehicle and vehicle_price:
            min_price = vehicle.minimum_price
            effective_price = vehicle_price - discount - trade_in
            if min_price and effective_price < min_price:
                self.add_error(
                    "discount_amount",
                    _("Effective price (%(eff)s) is below the minimum allowed price (%(min)s).") % {
                        "eff": f"{effective_price:,.0f}", "min": f"{min_price:,.0f}"
                    }
                )

        if payment_method == Sale.PaymentMethod.INSTALLMENT:
            if not down_payment or down_payment <= 0:
                self.add_error("down_payment", _("Down payment is required for installment sales."))
            if vehicle_price is not None:
                total = vehicle_price - discount - trade_in + tax + commission
                if down_payment and down_payment >= total:
                    self.add_error("down_payment", _("Down payment cannot be equal to or greater than the total — use Cash payment instead."))

        return cleaned


class SalePaymentForm(forms.ModelForm):
    class Meta:
        model = SalePayment
        fields = ["method", "amount", "payment_date", "reference", "notes"]
        widgets = {
            "method": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "payment_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "reference": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.TextInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["payment_date"].initial = timezone.localdate()


class SaleSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": _("Search invoice #, vehicle, customer..."),
        }),
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", _("All statuses"))] + list(Sale.SaleStatus.choices),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    payment_method = forms.ChoiceField(
        required=False,
        choices=[("", _("All methods"))] + list(Sale.PaymentMethod.choices),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
