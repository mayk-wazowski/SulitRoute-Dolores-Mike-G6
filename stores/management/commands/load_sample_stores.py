import json
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from stores.models import Product, Store, StorePrice, StoreRoute

DEFAULT_DIR = Path(__file__).resolve().parents[2] / 'sample_data'


class Command(BaseCommand):
    help = (
        'Load the sample stores, products, prices and routes from stores/sample_data/. '
        'Safe to run more than once: existing rows are updated, not duplicated.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--data-dir', default=str(DEFAULT_DIR), help='Folder with the sample JSON files.')
        parser.add_argument(
            '--clear', action='store_true',
            help='Delete all stores, products, prices and routes before loading.',
        )

    def handle(self, *args, **options):
        data_dir = Path(options['data_dir'])
        store_files = sorted((data_dir / 'stores').glob('*.json'))
        if not store_files:
            raise CommandError(f'No store files found in {data_dir / "stores"}')

        with transaction.atomic():
            if options['clear']:
                StoreRoute.objects.all().delete()
                StorePrice.objects.all().delete()
                Store.objects.all().delete()
                Product.objects.all().delete()

            products = self._load_products(data_dir / 'products.json')
            price_count = 0
            stores = {}
            for path in store_files:
                store, count = self._load_store(path, products)
                stores[store.slug] = store
                price_count += count
            route_count = self._load_routes(data_dir / 'routes.json', stores)

        self.stdout.write(self.style.SUCCESS(
            f'Loaded {len(products)} products, {len(stores)} stores, '
            f'{price_count} prices and {route_count} routes (sample data).'
        ))

    def _read(self, path):
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            raise CommandError(f'Missing file: {path}')
        except json.JSONDecodeError as exc:
            raise CommandError(f'Invalid JSON in {path}: {exc}')

    def _load_products(self, path):
        products = {}
        for row in self._read(path)['products']:
            product, _ = Product.objects.update_or_create(
                slug=row['slug'],
                defaults={
                    'name': row['name'], 'category': row['category'],
                    'unit': row['unit'], 'size': row.get('size', ''),
                },
            )
            products[product.slug] = product
        return products

    def _load_store(self, path, products):
        data = self._read(path)
        info = data['store']
        store, _ = Store.objects.update_or_create(
            slug=info['slug'],
            defaults={
                'chain': info['chain'], 'name': info['name'], 'address': info['address'],
                'city': info['city'], 'latitude': Decimal(str(info['latitude'])),
                'longitude': Decimal(str(info['longitude'])),
                'opening_hours': info.get('opening_hours', ''),
                'is_sample': data.get('sample_data', True),
            },
        )
        for row in data['prices']:
            product = products.get(row['product'])
            if product is None:
                raise CommandError(f'{path.name}: unknown product "{row["product"]}"')
            StorePrice.objects.update_or_create(
                store=store, product=product,
                defaults={
                    'price': Decimal(row['price']), 'in_stock': row.get('in_stock', True),
                    'price_date': data['price_date'],
                },
            )
        return store, len(data['prices'])

    def _load_routes(self, path, stores):
        rows = self._read(path)['routes']
        for row in rows:
            try:
                a, b = stores[row['from_store']], stores[row['to_store']]
            except KeyError as exc:
                raise CommandError(f'routes.json: unknown store {exc}')
            StoreRoute.objects.update_or_create(
                from_store=a, to_store=b,
                defaults={
                    'distance_km': Decimal(row['distance_km']),
                    'travel_minutes': row['travel_minutes'],
                    'jeepney_fare': Decimal(row['jeepney_fare']),
                    'taxi_fare': Decimal(row['taxi_fare']),
                    'notes': row.get('notes', ''),
                },
            )
        return len(rows)
