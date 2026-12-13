from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()

CATEGORY_TINTS = {
    'produce': 'green',
    'beverages': 'green',
    'dairy': 'blue',
    'canned': 'blue',
    'household': 'blue',
    'grains': 'purple',
    'snacks': 'purple',
    'meat': 'orange',
    'condiments': 'orange',
}


@register.filter
def category_tint(category):
    """CSS tint class for an item category."""
    return f"tint-{CATEGORY_TINTS.get(category, 'blue')}"


@register.filter
def bought_count(items):
    """How many items are already in the cart."""
    return sum(1 for item in items if item.is_bought)


@register.filter
def to_buy_total(items):
    """Estimated cost of the items not bought yet."""
    return sum((item.subtotal for item in items if not item.is_bought), 0)


CATEGORY_ICONS = {
    'produce': 'leaf',
    'meat': 'fish',
    'dairy': 'egg',
    'grains': 'wheat',
    'canned': 'can',
    'condiments': 'bottle',
    'beverages': 'cup',
    'snacks': 'cookie',
    'household': 'spray',
}


@register.filter
def category_icon(category):
    """SVG symbol id for an item category (see partials/icons.html)."""
    return f"c-{CATEGORY_ICONS.get(category, 'bag')}"


@register.filter
def peso(value):
    """Format a number as pesos with thousands separators, e.g. ₱1,500.00."""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    sign = '-' if amount < 0 else ''
    return f"{sign}₱{abs(amount):,.2f}"


@register.filter
def aisle_total(items):
    """Estimated cost of a group of items."""
    return sum((item.subtotal for item in items), 0)
