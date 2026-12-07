from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Product, Store, StorePrice, StoreRoute


class LoadSampleStoresTests(TestCase):
    def load(self, *args):
        call_command('load_sample_stores', *args, stdout=StringIO())

    def test_loads_every_store_product_and_route(self):
        self.load()
        self.assertEqual(Store.objects.count(), 8)
        self.assertEqual(Product.objects.count(), 40)
        self.assertEqual(StoreRoute.objects.count(), 28)  # every pair of 8 stores
        self.assertGreater(StorePrice.objects.count(), 280)
        self.assertTrue(Store.objects.filter(is_sample=False).count() == 0)

    def test_running_twice_does_not_duplicate(self):
        self.load()
        counts = (Store.objects.count(), StorePrice.objects.count(), StoreRoute.objects.count())
        self.load()
        self.assertEqual(
            counts, (Store.objects.count(), StorePrice.objects.count(), StoreRoute.objects.count())
        )

    def test_every_store_has_a_route_to_every_other_store(self):
        self.load()
        stores = list(Store.objects.all())
        for a in stores:
            for b in stores:
                if a != b:
                    self.assertIsNotNone(StoreRoute.between(a, b), f'{a} -> {b}')

    def test_prices_differ_between_stores(self):
        self.load()
        rice = Product.objects.get(slug='regular-milled-rice-1kg')
        prices = set(rice.prices.values_list('price', flat=True))
        self.assertGreater(len(prices), 1)
        self.assertTrue(all(p > Decimal('0') for p in prices))


class StoreModelTests(TestCase):
    def setUp(self):
        self.a = Store.objects.create(
            chain='Test', name='Store A', slug='store-a', address='x', city='Cebu City',
            latitude=Decimal('10.3'), longitude=Decimal('123.9'),
        )
        self.b = Store.objects.create(
            chain='Test', name='Store B', slug='store-b', address='y', city='Cebu City',
            latitude=Decimal('10.31'), longitude=Decimal('123.91'),
        )

    def test_route_to_itself_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            StoreRoute.objects.create(
                from_store=self.a, to_store=self.a, distance_km=1, travel_minutes=5,
                jeepney_fare=13, taxi_fare=60,
            )

    def test_same_product_cannot_have_two_prices_at_one_store(self):
        product = Product.objects.create(name='Salt', slug='salt', category='condiments')
        StorePrice.objects.create(store=self.a, product=product, price=25, price_date='2026-12-01')
        with self.assertRaises(IntegrityError), transaction.atomic():
            StorePrice.objects.create(store=self.a, product=product, price=26, price_date='2026-12-01')
