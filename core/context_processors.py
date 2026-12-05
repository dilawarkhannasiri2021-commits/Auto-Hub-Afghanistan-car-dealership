"""
Makes the dealership's CompanyProfile (name, logo, currency settings,
theme) available in every template as `company`, without every view
needing to fetch and pass it manually. Used by the base layout for the
sidebar logo/name and by invoice templates for letterhead info.
"""
from .utils import get_company_profile


def company_profile(request):
    return {"company": get_company_profile()}
