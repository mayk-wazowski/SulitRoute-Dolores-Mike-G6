from decimal import Decimal, InvalidOperation
import re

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


# Item pictures (static/img/groceries). The first keyword that starts a word in
# the item name wins; otherwise the item's category picks the picture.
ITEM_PICTURE_KEYWORDS = [
    ('eggplant', 'greens'), ('corned', 'canned'),
    ('sardine', 'canned'), ('tuna', 'canned'), ('spam', 'canned'), ('luncheon', 'canned'), ('canned', 'canned'),
    ('egg', 'egg'), ('itlog', 'egg'),
    ('chicken', 'chicken'), ('manok', 'chicken'),
    ('bacon', 'bacon'),
    ('pork', 'meat'), ('beef', 'meat'), ('meat', 'meat'), ('liempo', 'meat'), ('lechon', 'meat'),
    ('longganisa', 'meat'), ('hotdog', 'meat'), ('ham', 'meat'), ('baboy', 'meat'),
    ('shrimp', 'shrimp'), ('hipon', 'shrimp'),
    ('fish', 'fish'), ('tilapia', 'fish'), ('bangus', 'fish'), ('galunggong', 'fish'), ('isda', 'fish'),
    ('rice', 'rice'), ('bigas', 'rice'),
    ('pandesal', 'bread'), ('bread', 'bread'), ('tinapay', 'bread'), ('loaf', 'loaf'),
    ('pancit', 'noodles'), ('noodle', 'noodles'), ('canton', 'noodles'), ('ramen', 'noodles'), ('miswa', 'noodles'),
    ('spaghetti', 'pasta'), ('pasta', 'pasta'), ('macaroni', 'pasta'),
    ('milk', 'milk'), ('gatas', 'milk'), ('cheese', 'cheese'), ('butter', 'butter'), ('margarine', 'butter'),
    ('banana', 'banana'), ('saging', 'banana'), ('pineapple', 'pineapple'), ('apple', 'apple'),
    ('mango', 'mango'), ('coconut', 'coconut'), ('buko', 'coconut'),
    ('tomato', 'tomato'), ('kamatis', 'tomato'), ('onion', 'onion'), ('sibuyas', 'onion'),
    ('garlic', 'garlic'), ('bawang', 'garlic'), ('potato', 'potato'), ('patatas', 'potato'),
    ('carrot', 'carrot'), ('corn', 'corn'), ('mais', 'corn'), ('cucumber', 'cucumber'),
    ('chili', 'chili'), ('sili', 'chili'),
    ('cabbage', 'greens'), ('lettuce', 'greens'), ('pechay', 'greens'), ('kangkong', 'greens'),
    ('malunggay', 'greens'), ('vegetable', 'greens'), ('gulay', 'greens'),
    ('salt', 'salt'), ('asin', 'salt'), ('sugar', 'salt'), ('asukal', 'salt'), ('pepper', 'salt'),
    ('soy', 'bottle'), ('toyo', 'bottle'), ('vinegar', 'bottle'), ('suka', 'bottle'), ('sauce', 'bottle'),
    ('ketchup', 'bottle'), ('oil', 'bottle'), ('mantika', 'bottle'), ('patis', 'bottle'),
    ('coffee', 'coffee'), ('kape', 'coffee'), ('tea', 'coffee'), ('juice', 'juice'),
    ('soda', 'drink'), ('drink', 'drink'), ('cola', 'drink'), ('coke', 'drink'), ('water', 'drink'),
    ('ice', 'ice'),
    ('chip', 'chips'), ('chicharon', 'chips'), ('popcorn', 'chips'),
    ('cookie', 'cookie'), ('biscuit', 'cookie'), ('cracker', 'cookie'),
    ('candy', 'candy'), ('chocolate', 'candy'),
    ('dishwash', 'soap'), ('soap', 'soap'), ('detergent', 'soap'), ('sabon', 'soap'),
    ('shampoo', 'shampoo'), ('lotion', 'shampoo'), ('conditioner', 'shampoo'),
    ('tissue', 'tissue'), ('toilet', 'tissue'), ('sponge', 'sponge'),
    ('toothbrush', 'toothbrush'), ('toothpaste', 'toothbrush'),
]

CATEGORY_PICTURES = {
    'produce': 'greens',
    'meat': 'meat',
    'dairy': 'milk',
    'grains': 'rice',
    'canned': 'canned',
    'condiments': 'bottle',
    'beverages': 'drink',
    'snacks': 'cookie',
    'household': 'soap',
}


@register.filter
def item_picture(item):
    """Static path of the grocery picture for a shopping item."""
    words = re.findall(r'[a-z]+', (getattr(item, 'name', '') or '').lower())
    for keyword, picture in ITEM_PICTURE_KEYWORDS:
        if any(word.startswith(keyword) for word in words):
            return f'img/groceries/{picture}.svg'
    picture = CATEGORY_PICTURES.get(getattr(item, 'category', ''), 'bag')
    return f'img/groceries/{picture}.svg'


@register.filter
def subtract(value, amount):
    """value - amount for Decimal money values."""
    try:
        return Decimal(str(value)) - Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        return ''
