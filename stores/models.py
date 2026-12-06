from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from shopping.models import ShoppingItem


class Store(models.Model):
    """A grocery store branch that SulitRoute compares prices across."""

    chain = models.CharField(max_length=60)
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=60)
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        validators=[MinValueValidator(Decimal('-90')), MaxValueValidator(Decimal('90'))],
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        validators=[MinValueValidator(Decimal('-180')), MaxValueValidator(Decimal('180'))],
    )
    opening_hours = models.CharField(max_length=60, blank=True)
    is_sample = models.BooleanField(
        default=True, help_text='True when the data is sample data, not live store data.'
    )

    class Meta:
        ordering = ['chain', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """A grocery product that stores sell, e.g. '555 Sardines in Tomato Sauce 155g'."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    category = models.CharField(
        max_length=20, choices=ShoppingItem.CATEGORY_CHOICES, default='other'
    )
    unit = models.CharField(max_length=10, choices=ShoppingItem.UNIT_CHOICES, default='pc')
    size = models.CharField(max_length=30, blank=True, help_text='e.g. 155g, 1L, 12 pcs')

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return self.name


class StorePrice(models.Model):
    """The price of one product at one store."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='prices')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='prices')
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))]
    )
    in_stock = models.BooleanField(default=True)
    price_date = models.DateField(help_text='Date the price was recorded.')

    class Meta:
        ordering = ['product__name', 'price']
        constraints = [
            models.UniqueConstraint(fields=['store', 'product'], name='unique_store_product_price'),
            models.CheckConstraint(condition=Q(price__gt=0), name='store_price_positive'),
        ]

    def __str__(self):
        return f'{self.product} @ {self.store}: PHP {self.price}'


class StoreRoute(models.Model):
    """Travel between two stores. One row covers both directions."""

    from_store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='routes_from')
    to_store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='routes_to')
    distance_km = models.DecimalField(
        max_digits=6, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))]
    )
    travel_minutes = models.PositiveIntegerField(help_text='Estimated travel time by car or taxi.')
    jeepney_fare = models.DecimalField(max_digits=7, decimal_places=2)
    taxi_fare = models.DecimalField(max_digits=7, decimal_places=2)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['from_store__name', 'to_store__name']
        constraints = [
            models.UniqueConstraint(fields=['from_store', 'to_store'], name='unique_store_route'),
            models.CheckConstraint(
                condition=~Q(from_store=models.F('to_store')), name='store_route_not_self'
            ),
        ]

    def __str__(self):
        return f'{self.from_store} <-> {self.to_store} ({self.distance_km} km)'

    @classmethod
    def between(cls, store_a, store_b):
        """Return the route linking two stores in either direction, or None."""
        return cls.objects.filter(
            Q(from_store=store_a, to_store=store_b) | Q(from_store=store_b, to_store=store_a)
        ).first()
