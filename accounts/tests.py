from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from study.models import Character


class LearnerLoginTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='learner', password='test-only-password')

    def test_dashboard_requires_login(self):
        for url in ['/', reverse('dashboard')]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse('login') + '?next='))

    def test_login_dashboard_and_logout(self):
        Character.objects.create(hanzi='山', pinyin='shān', definition='mountain', hsk_level=1, stroke_count=3)
        response = self.client.post(reverse('login'), {'username': 'learner', 'password': 'test-only-password'})
        self.assertRedirects(response, reverse('dashboard'))
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Welcome, learner.')
        self.assertEqual(response.context['character_count'], 1)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
        self.assertRedirects(self.client.get(reverse('dashboard')), '/login/?next=/dashboard/')

    def test_invalid_login(self):
        response = self.client.post(reverse('login'), {'username': 'learner', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].non_field_errors())
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_external_next_url_is_rejected(self):
        response = self.client.post(reverse('login') + '?next=https://example.com', {'username': 'learner', 'password': 'test-only-password'})
        self.assertRedirects(response, reverse('dashboard'))
