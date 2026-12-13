from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from shopping.models import ShoppingItem, ShoppingList
from shopping.tests.test_shopping_list import PASSWORD, make_user

from .compare import compare_list, keywords
from .models import Product


class CompareStoresTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('load_sample_stores', stdout=StringIO())
        cls.alice = make_user('alice')
        cls.bob = make_user('bob')
        cls.lst = ShoppingList.objects.create(owner=cls.alice, name='Groceries', budget=Decimal('1500'))
        for name, cat, qty, unit in [
            ('Eggs (medium)', 'dairy', '12', 'pc'),
            ('555 Sardines in Tomato Sauce 155g', 'canned', '4', 'pc'),
            ('Manok', 'meat', '1.5', 'kg'),
            ('Unicorn steak', 'other', '1', 'pc'),
        ]:
            ShoppingItem.objects.create(
                shopping_list=cls.lst, name=name, category=cat, quantity=Decimal(qty),
                unit=unit, estimated_price=Decimal('10'),
            )

    def test_keywords_handle_plurals_and_tagalog(self):
        self.assertIn('egg', keywords('Eggs'))
        self.assertIn('chicken', keywords('manok'))
        self.assertIn('tomato', keywords('Tomatoes'))

    def test_items_match_products_and_quantities_convert(self):
        results, unmatched = compare_list(self.lst)
        self.assertEqual([i.name for i in unmatched], ['Unicorn steak'])
        lines = {l.item.name: l for l in results[0].lines}
        self.assertEqual(lines['Eggs (medium)'].product.slug, 'fresh-eggs-medium')
        self.assertEqual(lines['Eggs (medium)'].units, Decimal('1'))  # 12 pcs = 1 dozen
        self.assertEqual(lines['Manok'].product.slug, 'whole-chicken')
        self.assertEqual(
            lines['555 Sardines in Tomato Sauce 155g'].product.slug, '555-sardines-in-tomato-sauce-155g'
        )

    def test_stores_are_ranked_cheapest_first_with_savings(self):
        results, _ = compare_list(self.lst)
        self.assertEqual(len(results), 8)
        keys = [(r.missing, r.total) for r in results]
        self.assertEqual(keys, sorted(keys))
        best = results[0]
        same = [r for r in results if r.missing == best.missing]
        self.assertEqual(best.savings, max(r.total for r in same) - best.total)
        self.assertGreater(best.total, 0)
        self.assertTrue(best.fits_budget)

    def test_owner_sees_compare_page(self):
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.get(reverse('shopping:list_compare', args=[self.lst.pk]))
        self.assertContains(response, 'Cheapest')
        self.assertContains(response, 'Sample prices')
        self.assertContains(response, 'Unicorn steak')
        detail = self.client.get(reverse('shopping:list_detail', args=[self.lst.pk]))
        self.assertContains(detail, reverse('shopping:list_compare', args=[self.lst.pk]))

    def test_other_users_and_guests_cannot_compare(self):
        url = reverse('shopping:list_compare', args=[self.lst.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username='bob', password=PASSWORD)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_empty_list_shows_hint(self):
        empty = ShoppingList.objects.create(owner=self.alice, name='Empty', budget=Decimal('100'))
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.get(reverse('shopping:list_compare', args=[empty.pk]))
        self.assertContains(response, 'Nothing to compare yet')
