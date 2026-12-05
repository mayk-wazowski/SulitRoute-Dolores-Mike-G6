from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.urls import reverse


class ShoppingList(models.Model):
    """A shopper's grocery list with a spending budget."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='shopping_lists'
    )
    name = models.CharField(max_length=100)
    budget = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('1.00')), MaxValueValidator(Decimal('1000000.00'))],
    )
    shopping_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                Lower('name'), 'owner', name='unique_list_name_per_owner',
                violation_error_message='You already have a list with this name.',
            ),
            models.CheckConstraint(
                condition=Q(budget__gte=Decimal('1.00')), name='list_budget_at_least_one_peso',
            ),
        ]

    def __str__(self):
        return f'{self.name} ({self.owner.username})'

    def get_absolute_url(self):
        return reverse('shopping:list_detail', args=[self.pk])

    @property
    def estimated_total(self):
        return sum((item.subtotal for item in self.items.all()), Decimal('0.00'))

    @property
    def remaining(self):
        return self.budget - self.estimated_total

    @property
    def over_by(self):
        return max(self.estimated_total - self.budget, Decimal('0.00'))

    @property
    def is_over_budget(self):
        return self.estimated_total > self.budget

    @property
    def budget_used_percent(self):
        if not self.budget:
            return 0
        return int(min(self.estimated_total / self.budget * 100, 100))

    @property
    def budget_status(self):
        """'ok', 'warn' (80% or more used) or 'over'."""
        if self.is_over_budget:
            return 'over'
        if self.budget_used_percent >= 80:
            return 'warn'
        return 'ok'


class ShoppingItem(models.Model):
    """One grocery item on a shopping list."""

    UNIT_CHOICES = [
        ('pc', 'piece'),
        ('pack', 'pack'),
        ('kg', 'kg'),
        ('g', 'g'),
        ('L', 'liter'),
        ('mL', 'mL'),
        ('dozen', 'dozen'),
        ('can', 'can'),
        ('bottle', 'bottle'),
        ('sack', 'sack'),
    ]
    CATEGORY_CHOICES = [
        ('produce', 'Fruits & vegetables'),
        ('meat', 'Meat & seafood'),
        ('dairy', 'Dairy & eggs'),
        ('grains', 'Rice, bread & grains'),
        ('canned', 'Canned & packaged'),
        ('condiments', 'Condiments & spices'),
        ('beverages', 'Beverages'),
        ('snacks', 'Snacks'),
        ('household', 'Household & personal care'),
        ('other', 'Other'),
    ]

    shopping_list = models.ForeignKey(
        ShoppingList, on_delete=models.CASCADE, related_name='items'
    )
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    quantity = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('1'),
        validators=[MinValueValidator(Decimal('0.01')), MaxValueValidator(Decimal('9999.00'))],
    )
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='pc')
    estimated_price = models.DecimalField(
        'estimated price per unit', max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('1000000.00'))],
    )
    is_bought = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_bought', 'category', 'name']
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name='item_quantity_positive'),
            models.CheckConstraint(
                condition=Q(estimated_price__gte=0), name='item_price_not_negative',
            ),
        ]

    def __str__(self):
        return f'{self.name} x {self.quantity} {self.unit}'

    @property
    def subtotal(self):
        return (self.quantity * self.estimated_price).quantize(Decimal('0.01'))
