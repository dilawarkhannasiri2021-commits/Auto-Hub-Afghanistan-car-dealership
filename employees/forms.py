from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Employee, AttendanceRecord, Department


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        exclude = ["is_deleted", "deleted_at"]
        widgets = {
            "user": forms.Select(attrs={"class": "form-select"}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "father_name": forms.TextInput(attrs={"class": "form-control"}),
            "national_id": forms.TextInput(attrs={"class": "form-control ah-mono"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "position": forms.TextInput(attrs={"class": "form-control"}),
            "hire_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "salary": forms.NumberInput(attrs={"class": "form-control"}),
            "employment_status": forms.Select(attrs={"class": "form-select"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = AttendanceRecord
        fields = ["date", "status", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.TextInput(attrs={"class": "form-control"}),
        }


class EmployeeSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": _("Search name, phone...")}),
    )
