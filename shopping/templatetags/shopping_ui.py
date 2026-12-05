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
