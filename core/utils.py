"""
Shared utility functions used across all AutoHub apps.
Keeping these centralized avoids every app reinventing audit logging,
company-profile access, and currency formatting.
"""
from django.contrib.contenttypes.models import ContentType

from .models import AuditLogEntry, CompanyProfile


def log_activity(user, action, target=None, description="", request=None):
    """
    Record an audit log entry. Call this from views/services whenever a
    meaningful business action happens (vehicle status change, sale
    finalized, payment recorded, login, etc).

    Usage:
        log_activity(request.user, AuditLogEntry.Action.CREATE, target=vehicle,
                     description=f"Added vehicle {vehicle.stock_number}",
                     request=request)
    """
    ip_address = None
    if request is not None:
        ip_address = request.META.get("REMOTE_ADDR")

    entry = AuditLogEntry(
        user=user if user and user.is_authenticated else None,
        action=action,
        description=description,
        ip_address=ip_address,
    )
    if target is not None:
        entry.content_type = ContentType.objects.get_for_model(target)
        entry.object_id = target.pk
    entry.save()
    return entry


_company_profile_cache = None


def get_company_profile():
    """
    Returns the singleton CompanyProfile row, creating it with sensible
    defaults on first access. Cached at module level for the process
    lifetime; call invalidate_company_profile_cache() after saving changes
    in the settings views.
    """
    global _company_profile_cache
    if _company_profile_cache is None:
        _company_profile_cache, _ = CompanyProfile.objects.get_or_create(pk=1)
    return _company_profile_cache


def invalidate_company_profile_cache():
    global _company_profile_cache
    _company_profile_cache = None


def format_currency(amount, currency=None):
    """
    Format a decimal amount using the dealership's configured currency.
    AFN is formatted as '123,456 AFN' ; USD as '$123,456.00'.
    """
    profile = get_company_profile()
    currency = currency or profile.base_currency
    if amount is None:
        amount = 0

    if currency == CompanyProfile.Currency.USD:
        return f"USD {amount:,.2f}"
    return f"AFN {amount:,.0f}"


def convert_to_usd(afn_amount):
    profile = get_company_profile()
    rate = profile.usd_exchange_rate or 1
    if not rate:
        return afn_amount
    return afn_amount / rate
