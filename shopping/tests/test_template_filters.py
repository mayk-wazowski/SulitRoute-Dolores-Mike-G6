from decimal import Decimal

from django.test import SimpleTestCase

from shopping.templatetags.shopping_ui import category_icon, peso


class TemplateFilterTests(SimpleTestCase):
    def test_peso_adds_sign_commas_and_two_decimals(self):
        self.assertEqual(peso(Decimal('1500')), '₱1,500.00')
        self.assertEqual(peso(Decimal('24.75')), '₱24.75')
        self.assertEqual(peso(Decimal('-143.5')), '-₱143.50')

    def test_peso_leaves_non_numbers_alone(self):
        self.assertEqual(peso(''), '')
        self.assertIsNone(peso(None))

    def test_category_icon_falls_back_to_bag(self):
        self.assertEqual(category_icon('meat'), 'c-fish')
        self.assertEqual(category_icon('other'), 'c-bag')
