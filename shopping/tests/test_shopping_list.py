from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from shopping.models import ShoppingItem, ShoppingList

PASSWORD = 'Sulit-Test-Pass-123'


def make_user(username, role='shopper'):
    user = User.objects.create_user(username=username, password=PASSWORD, email=f'{username}@example.com')
    Profile.objects.create(user=user, role=role)
    return user


class ShoppingListTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user('alice')
        cls.bob = make_user('bob')
        cls.admin = make_user('boss', role='admin')
        cls.alice_list = ShoppingList.objects.create(owner=cls.alice, name='Weekly groceries', budget=Decimal('1500.00'))
        cls.rice = ShoppingItem.objects.create(
            shopping_list=cls.alice_list, name='Rice', quantity=Decimal('2'), unit='kg',
            estimated_price=Decimal('55.00'),
        )

    def login(self, user):
        self.client.login(username=user.username, password=PASSWORD)


class CreateListTests(ShoppingListTestCase):
    def test_valid_list_is_saved_for_logged_in_user(self):
        self.login(self.bob)
        response = self.client.post(reverse('shopping:list_create'), {
            'name': 'Fiesta party', 'budget': '3000.00', 'notes': '',
        })
        new_list = ShoppingList.objects.get(owner=self.bob, name='Fiesta party')
        self.assertRedirects(response, new_list.get_absolute_url())
        self.assertEqual(new_list.budget, Decimal('3000.00'))

    def test_invalid_budget_is_rejected(self):
        self.login(self.bob)
        response = self.client.post(reverse('shopping:list_create'), {'name': 'Cheap list', 'budget': '0'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ShoppingList.objects.filter(name='Cheap list').exists())
        self.assertContains(response, 'Please fix the errors below.')

    def test_blank_name_is_rejected(self):
        self.login(self.bob)
        self.client.post(reverse('shopping:list_create'), {'name': '   ', 'budget': '500'})
        self.assertFalse(ShoppingList.objects.filter(owner=self.bob).exists())

    def test_duplicate_list_name_for_same_user_is_rejected(self):
        self.login(self.alice)
        response = self.client.post(reverse('shopping:list_create'), {
            'name': 'weekly GROCERIES', 'budget': '200',
        })
        self.assertContains(response, 'You already have a list with this name.')
        self.assertEqual(ShoppingList.objects.filter(owner=self.alice).count(), 1)

    def test_past_shopping_date_is_rejected(self):
        self.login(self.bob)
        yesterday = timezone.localdate() - timedelta(days=1)
        self.client.post(reverse('shopping:list_create'), {
            'name': 'Old trip', 'budget': '500', 'shopping_date': yesterday.isoformat(),
        })
        self.assertFalse(ShoppingList.objects.filter(name='Old trip').exists())


class ItemTests(ShoppingListTestCase):
    def test_valid_item_is_added_and_total_updates(self):
        self.login(self.alice)
        response = self.client.post(reverse('shopping:item_add', args=[self.alice_list.pk]), {
            'name': 'Eggs', 'category': 'dairy', 'quantity': '1', 'unit': 'dozen', 'estimated_price': '96.00',
        })
        self.assertRedirects(response, self.alice_list.get_absolute_url())
        self.alice_list.refresh_from_db()
        self.assertEqual(self.alice_list.estimated_total, Decimal('206.00'))

    def test_negative_price_and_zero_quantity_are_rejected(self):
        self.login(self.alice)
        response = self.client.post(reverse('shopping:item_add', args=[self.alice_list.pk]), {
            'name': 'Sugar', 'category': 'other', 'quantity': '0', 'unit': 'kg', 'estimated_price': '-5',
        })
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ShoppingItem.objects.filter(name='Sugar').exists())

    def test_duplicate_item_on_same_list_is_rejected(self):
        self.login(self.alice)
        self.client.post(reverse('shopping:item_add', args=[self.alice_list.pk]), {
            'name': 'rice', 'category': 'grains', 'quantity': '1', 'unit': 'kg', 'estimated_price': '50',
        })
        self.assertEqual(self.alice_list.items.count(), 1)

    def test_database_blocks_negative_price(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ShoppingItem.objects.create(
                shopping_list=self.alice_list, name='Bad', quantity=1, estimated_price=Decimal('-1'),
            )


class AccessControlTests(ShoppingListTestCase):
    def test_login_required_for_list_pages(self):
        for url in [
            reverse('shopping:list_index'),
            reverse('shopping:list_create'),
            reverse('shopping:list_detail', args=[self.alice_list.pk]),
        ]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(reverse('accounts:login'), response.url)

    def test_user_cannot_view_another_users_list(self):
        self.login(self.bob)
        response = self.client.get(reverse('shopping:list_detail', args=[self.alice_list.pk]))
        self.assertEqual(response.status_code, 404)

    def test_user_cannot_edit_another_users_list(self):
        self.login(self.bob)
        response = self.client.post(reverse('shopping:list_edit', args=[self.alice_list.pk]), {
            'name': 'Hacked', 'budget': '1',
        })
        self.assertEqual(response.status_code, 404)
        self.alice_list.refresh_from_db()
        self.assertEqual(self.alice_list.name, 'Weekly groceries')

    def test_user_cannot_delete_another_users_item(self):
        self.login(self.bob)
        response = self.client.post(reverse('shopping:item_delete', args=[self.alice_list.pk, self.rice.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(ShoppingItem.objects.filter(pk=self.rice.pk).exists())

    def test_nonexistent_list_returns_custom_404(self):
        self.login(self.alice)
        response = self.client.get(reverse('shopping:list_detail', args=[99999]))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_admin_can_view_but_not_edit_shopper_list(self):
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse('shopping:list_detail', args=[self.alice_list.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('shopping:admin_list_index')).status_code, 200)
        response = self.client.post(reverse('shopping:list_delete', args=[self.alice_list.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(ShoppingList.objects.filter(pk=self.alice_list.pk).exists())

    def test_shopper_cannot_open_admin_overview(self):
        self.login(self.alice)
        response = self.client.get(reverse('shopping:admin_list_index'))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, '403.html')


class DeleteTests(ShoppingListTestCase):
    def test_get_shows_confirmation_and_does_not_delete(self):
        self.login(self.alice)
        response = self.client.get(reverse('shopping:list_delete', args=[self.alice_list.pk]))
        self.assertContains(response, 'Are you sure?')
        self.assertTrue(ShoppingList.objects.filter(pk=self.alice_list.pk).exists())

    def test_post_deletes_list_and_its_items(self):
        self.login(self.alice)
        response = self.client.post(reverse('shopping:list_delete', args=[self.alice_list.pk]))
        self.assertRedirects(response, reverse('shopping:list_index'))
        self.assertFalse(ShoppingList.objects.filter(pk=self.alice_list.pk).exists())
        self.assertFalse(ShoppingItem.objects.filter(pk=self.rice.pk).exists())

    def test_toggle_rejects_get(self):
        self.login(self.alice)
        response = self.client.get(reverse('shopping:item_toggle', args=[self.alice_list.pk, self.rice.pk]))
        self.assertEqual(response.status_code, 405)
