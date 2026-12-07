import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from shopping.models import ShoppingItem, ShoppingList

DEMO_ACCOUNTS = [
    # username, first name, last name, email, role
    ('demo_shopper', 'Juan', 'Shopper', 'demo.shopper@example.com', 'shopper'),
    ('demo_admin', 'Ana', 'Admin', 'demo.admin@example.com', 'admin'),
]

DEMO_ITEMS = [
    # name, category, quantity, unit, price per unit
    ('Rice (well-milled)', 'grains', Decimal('5'), 'kg', Decimal('52.00')),
    ('Eggs (medium)', 'dairy', Decimal('12'), 'pc', Decimal('8.50')),
    ('555 Sardines in Tomato Sauce 155g', 'canned', Decimal('4'), 'pc', Decimal('24.75')),
    ('Bananas (lakatan)', 'produce', Decimal('1'), 'kg', Decimal('90.00')),
    ('Chicken (whole)', 'meat', Decimal('1.5'), 'kg', Decimal('190.00')),
    ('Dishwashing liquid 250ml', 'household', Decimal('1'), 'pc', Decimal('45.00')),
]


class Command(BaseCommand):
    help = (
        'Create one test account per role (demo_shopper, demo_admin) and a sample '
        'shopping list. Safe to run more than once. The password comes from the '
        'DEMO_PASSWORD environment variable (test passwords only).'
    )

    def add_arguments(self, parser):
        parser.add_argument('--password', help='Password for the demo accounts (overrides DEMO_PASSWORD).')

    def handle(self, *args, **options):
        password = options['password'] or os.getenv('DEMO_PASSWORD') or 'SulitDemo-2026'

        with transaction.atomic():
            users = {}
            for username, first, last, email, role in DEMO_ACCOUNTS:
                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={'first_name': first, 'last_name': last, 'email': email},
                )
                user.set_password(password)
                user.save()
                Profile.objects.update_or_create(user=user, defaults={'role': role})
                users[role] = user
                self.stdout.write(f'{"Created" if created else "Updated"} {username} ({role})')

            shopping_list, _ = ShoppingList.objects.get_or_create(
                owner=users['shopper'],
                name='Weekly groceries',
                defaults={
                    'budget': Decimal('1500.00'),
                    'shopping_date': timezone.localdate() + timedelta(days=3),
                    'notes': 'Sample list for the demo account.',
                },
            )
            for name, category, quantity, unit, price in DEMO_ITEMS:
                ShoppingItem.objects.get_or_create(
                    shopping_list=shopping_list,
                    name=name,
                    defaults={
                        'category': category, 'quantity': quantity,
                        'unit': unit, 'estimated_price': price,
                    },
                )

        self.stdout.write(self.style.SUCCESS(
            f'Demo data ready: 2 accounts and "{shopping_list.name}" '
            f'with {shopping_list.items.count()} items.'
        ))
