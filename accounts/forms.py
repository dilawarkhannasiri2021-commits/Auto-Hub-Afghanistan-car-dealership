from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.translation import gettext_lazy as _

from .models import User


class LoginForm(AuthenticationForm):
    """Standard login form + a 'remember me' checkbox that controls
    session expiry in the view (see accounts/views.py)."""

    remember_me = forms.BooleanField(
        label=_("Remember me"), required=False, initial=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "placeholder": _("Username"), "autofocus": True}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "form-control", "placeholder": _("Password")}
        )
        self.fields["remember_me"].widget.attrs.update({"class": "form-check-input"})


class StaffCreationForm(UserCreationForm):
    """Used by Admin/Manager to create new employee logins, with role
    assignment built in (separate from the public registration flow,
    which this project intentionally does not have -- dealership accounts
    are provisioned by an admin, not self-signup)."""

    role = forms.ChoiceField(choices=User.Role.choices, label=_("Role"))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email", "phone", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        user.must_change_password = True
        if commit:
            user.save()
            from django.contrib.auth.models import Group

            group_name = dict(User.Role.choices).get(user.role)
            if group_name:
                group, _created = Group.objects.get_or_create(name=group_name)
                user.groups.add(group)
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "profile_picture"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "profile_picture": forms.FileInput(attrs={"class": "form-control"}),
        }
