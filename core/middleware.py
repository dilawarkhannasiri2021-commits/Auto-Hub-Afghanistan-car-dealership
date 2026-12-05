"""
Global login-required gate.

Rather than decorating every single view with @login_required (easy to
forget on one view and accidentally leave a page public), this enforces
"must be logged in" project-wide, with a short exemption list for the
login page itself, password reset, static/media, and Django admin's own
login screen. This is the same pattern used in the Tailor Management
System and PharmaPro conversions -- centralizing the auth gate here means
new apps/views are protected by default with zero extra code, and a
forgotten @login_required on one view can never become a security hole.
"""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import resolve


class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.exempt_prefixes = tuple(
            getattr(settings, "LOGIN_EXEMPT_URL_PREFIXES", [])
        )

    def __call__(self, request):
        path = request.path

        if request.user.is_authenticated or path.startswith(self.exempt_prefixes):
            return self.get_response(request)

        login_url = "/accounts/login/"
        next_param = f"?next={path}" if path != "/" else ""
        return redirect(f"{login_url}{next_param}")
