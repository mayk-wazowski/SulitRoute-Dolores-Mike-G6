"""Compare what a shopping list would cost at each sample store.

Items are matched to products by name keywords (English and common Tagalog
words), then each store's price is multiplied by how many product units
the item needs. All prices are sample data.
"""
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from .models import Product, Store, StorePrice

STOPWORDS = {'in', 'of', 'the', 'and', 'with', 'g', 'kg', 'ml', 'l', 'pc', 'pcs', 's', 'x', 'per'}

# Tagalog / Cebuano and alternate words -> the English keyword used in product names.
SYNONYMS = {
    'bigas': 'rice', 'itlog': 'egg', 'manok': 'chicken', 'baboy': 'pork', 'isda': 'fish',
    'sibuyas': 'onion', 'bawang': 'garlic', 'kamatis': 'tomato', 'saging': 'banana',
    'asukal': 'sugar', 'asin': 'salt', 'toyo': 'soy', 'suka': 'vinegar', 'mantika': 'oil',
    'gatas': 'milk', 'tinapay': 'bread', 'sabon': 'soap', 'kape': 'coffee', 'tubig': 'water',
    'sardinas': 'sardine', 'ketchup': 'catsup', 'noodle': 'noodle', 'pansit': 'pancit',
    'repolyo': 'cabbage', 'patatas': 'potato', 'karot': 'carrot', 'milkfish': 'bangus',
    'soda': 'coke', 'cola': 'coke', 'detergent': 'detergent', 'dishwashing': 'dishwashing',
}

WEIGHT = {'g': Decimal('1'), 'kg': Decimal('1000')}
VOLUME = {'ml': Decimal('1'), 'l': Decimal('1000')}


def keywords(text):
    words = set()
    for word in re.split(r'[^a-z0-9]+', text.lower()):
        if not word or word in STOPWORDS or any(ch.isdigit() for ch in word):
            continue
        if word.endswith('oes'):
            word = word[:-2]
        elif len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
            word = word[:-1]
        words.add(SYNONYMS.get(word, word))
    return words


def best_product(item, products):
    """The product whose name shares the most keywords with the item, or None."""
    item_words = keywords(item.name)
    best, best_score = None, 0
    for product, words in products:
        overlap = len(item_words & words)
        if not overlap:
            continue
        score = overlap + (0.25 if product.category == item.category else 0)
        if score > best_score:
            best, best_score = product, score
    return best


def _size(product):
    """(kind, amount in base units) from the product size, e.g. ('weight', 5000) for '5 kg'."""
    text = product.size.lower().replace(' ', '')
    if text == 'perkg':
        return 'weight', WEIGHT['kg']
    match = re.match(r'([\d.]+)(kg|g|ml|l|pcs)$', text)
    if not match:
        return None, None
    amount, unit = Decimal(match.group(1)), match.group(2)
    if unit in WEIGHT:
        return 'weight', amount * WEIGHT[unit]
    if unit in VOLUME:
        return 'volume', amount * VOLUME[unit]
    return 'count', amount


def units_needed(item, product):
    """How many of the product the item quantity equals (e.g. 12 eggs = 1 dozen)."""
    kind, amount = _size(product)
    unit = item.unit.lower()
    if kind == 'weight' and unit in WEIGHT:
        return item.quantity * WEIGHT[unit] / amount
    if kind == 'volume' and unit in VOLUME:
        return item.quantity * VOLUME[unit] / amount
    if kind == 'count' and unit == 'pc':
        return item.quantity / amount
    return item.quantity


@dataclass
class Line:
    item: object
    product: object
    units: Decimal
    price: Decimal = None
    cost: Decimal = None
    reason: str = ''


@dataclass
class StoreTotal:
    store: object
    lines: list = field(default_factory=list)
    total: Decimal = Decimal('0.00')
    missing: int = 0
    savings: Decimal = Decimal('0.00')
    fits_budget: bool = False


def compare_list(shopping_list):
    """Return (ranked store totals, unmatched items). Cheapest complete store first."""
    products = [(p, keywords(p.name)) for p in Product.objects.all()]
    items = list(shopping_list.items.all())
    matched, unmatched = [], []
    for item in items:
        product = best_product(item, products)
        if product:
            matched.append((item, product, units_needed(item, product)))
        else:
            unmatched.append(item)

    prices = {
        (p.store_id, p.product_id): p
        for p in StorePrice.objects.filter(product__in={m[1] for m in matched})
    }
    results = []
    for store in Store.objects.all():
        result = StoreTotal(store=store)
        for item, product, units in matched:
            line = Line(item=item, product=product, units=units)
            price = prices.get((store.id, product.id))
            if price is None:
                line.reason = 'Not sold here'
            elif not price.in_stock:
                line.reason = 'Out of stock'
            else:
                line.price = price.price
                line.cost = (price.price * units).quantize(Decimal('0.01'), ROUND_HALF_UP)
                result.total += line.cost
            if line.cost is None:
                result.missing += 1
            result.lines.append(line)
        result.fits_budget = result.total <= shopping_list.budget
        results.append(result)

    results.sort(key=lambda r: (r.missing, r.total))
    if results:
        same_coverage = [r for r in results if r.missing == results[0].missing]
        priciest = max(r.total for r in same_coverage)
        for r in same_coverage:
            r.savings = priciest - r.total
    return results, unmatched
