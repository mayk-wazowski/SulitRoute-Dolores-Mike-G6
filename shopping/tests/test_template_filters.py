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


class ItemPictureTests(SimpleTestCase):
    def picture(self, name, category='other'):
        from types import SimpleNamespace
        from shopping.templatetags.shopping_ui import item_picture
        return item_picture(SimpleNamespace(name=name, category=category))

    def test_picture_matches_item_name(self):
        self.assertEqual(self.picture('Eggs (medium)', 'dairy'), 'img/groceries/egg.svg')
        self.assertEqual(self.picture('Pancit canton', 'grains'), 'img/groceries/noodles.svg')
        self.assertEqual(self.picture('555 Sardines in Tomato Sauce 155g', 'canned'), 'img/groceries/canned.svg')

    def test_picture_falls_back_to_category_then_bag(self):
        self.assertEqual(self.picture('Something new', 'dairy'), 'img/groceries/milk.svg')
        self.assertEqual(self.picture('Something new'), 'img/groceries/bag.svg')

    def test_every_picture_file_exists(self):
        from pathlib import Path
        from django.conf import settings
        from shopping.templatetags.shopping_ui import CATEGORY_PICTURES, ITEM_PICTURE_KEYWORDS
        folder = Path(settings.BASE_DIR) / 'static' / 'img' / 'groceries'
        names = {p for _, p in ITEM_PICTURE_KEYWORDS} | set(CATEGORY_PICTURES.values()) | {'bag'}
        for name in names:
            self.assertTrue((folder / f'{name}.svg').exists(), name)
