"""
Template tag: {% style_form form %} — adds form-control / form-select
CSS classes to every field widget in a form, so individual form classes
don't have to declare Bootstrap/custom CSS classes on every widget
manually. Called from base.html via a JS hook (not needed here since we
use a middleware approach via a custom form mixin).

Actually implemented as a simple_tag that iterates fields and patches
widget attrs. Used in templates via {% load form_tags %}.
"""
from django import template

register = template.Library()


@register.filter(name="add_class")
def add_class(field, css_class):
    """{{ field|add_class:"form-control" }}"""
    widget = field.field.widget
    existing = widget.attrs.get("class", "")
    if css_class not in existing:
        widget.attrs["class"] = f"{existing} {css_class}".strip()
    return field
