from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from shopping.models import ShoppingList

from .models import Profile

PASSWORD = 'Sulit-Test-Pass-123'


class AccountTests(TestCase):
    def test_register_creates_user_with_shopper_profile(self):
        response = self.client.post(reverse('accounts:register'), {
            'username': 'carla', 'first_name': 'Carla', 'last_name': 'Reyes',
            'email': 'carla@example.com', 'password1': PASSWORD, 'password2': PASSWORD,
        })
        self.assertRedirects(response, reverse('accounts:dashboard'), fetch_redirect_response=False)
        self.assertEqual(Profile.objects.get(user__username='carla').role, 'shopper')

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user('first', 'taken@example.com', PASSWORD)
        self.client.post(reverse('accounts:register'), {
            'username': 'second', 'first_name': 'S', 'last_name': 'T',
            'email': 'TAKEN@example.com', 'password1': PASSWORD, 'password2': PASSWORD,
        })
        self.assertFalse(User.objects.filter(username='second').exists())

    def test_profile_requires_login(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_shopper_cannot_open_admin_dashboard(self):
        user = User.objects.create_user('dan', 'dan@example.com', PASSWORD)
        Profile.objects.create(user=user, role='shopper')
        self.client.login(username='dan', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('accounts:admin_dashboard')).status_code, 403)

    def test_logout_rejects_get(self):
        user = User.objects.create_user('eve', 'eve@example.com', PASSWORD)
        Profile.objects.create(user=user)
        self.client.login(username='eve', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)

    def test_unknown_url_shows_custom_404(self):
        response = self.client.get('/this-page-does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertNotContains(response, 'Traceback', status_code=404)


class SeedDemoCommandTests(TestCase):
    def test_seed_demo_creates_one_account_per_role_and_a_sample_list(self):
        call_command('seed_demo', password=PASSWORD, stdout=StringIO())
        call_command('seed_demo', password=PASSWORD, stdout=StringIO())  # safe to re-run
        self.assertEqual(Profile.objects.get(user__username='demo_shopper').role, 'shopper')
        self.assertEqual(Profile.objects.get(user__username='demo_admin').role, 'admin')
        self.assertTrue(self.client.login(username='demo_shopper', password=PASSWORD))
        self.assertEqual(ShoppingList.objects.filter(owner__username='demo_shopper').count(), 1)
        self.assertEqual(ShoppingList.objects.get(owner__username='demo_shopper').items.count(), 6)
