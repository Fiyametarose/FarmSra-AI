from django.contrib.auth.password_validation import password_validators_help_text_html
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

from users.forms import FarmerRegistrationForm
from users.models import User


class FarmerRegistrationUITests(TestCase):
    def payload(self, **changes):
        data = dict(full_name='Amina Farmer', email='signup@example.invalid',
                    password1='Strong-QA-leaf-739!', password2='Strong-QA-leaf-739!',
                    preferred_language='en', terms_accepted='on')
        data.update(changes)
        return data

    def test_success_preserves_farmer_only_security_and_password_hashing(self):
        response = self.client.post(reverse('register'), self.payload(role='expert', is_staff=True))
        self.assertRedirects(response, reverse('farm-add'), fetch_redirect_response=False)
        user = User.objects.get(email='signup@example.invalid')
        self.assertEqual(user.role, User.Role.FARMER)
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password(self.payload()['password1']))
        self.assertNotEqual(user.password, self.payload()['password1'])

    def test_layout_has_accessible_consent_and_password_controls(self):
        response = self.client.get(reverse('register'))
        self.assertContains(response, 'aria-controls="id_password1"')
        self.assertContains(response, 'autocomplete="new-password"', count=2)
        self.assertContains(response, '<label for="id_terms_accepted">')
        self.assertNotIn('checked', str(response.context['form']['terms_accepted']))
        self.assertTrue(response.context['form'].fields['terms_accepted'].required)
        self.assertContains(response, 'id="password-requirements"')

    def test_help_comes_from_configured_django_validators(self):
        with translation.override('en'):
            self.assertEqual(FarmerRegistrationForm().fields['password1'].help_text,
                             password_validators_help_text_html())

    def test_invalid_email_retains_non_password_values(self):
        response = self.client.post(reverse('register'), self.payload(email='not-an-email'))
        self.assertIn('email', response.context['form'].errors)
        self.assertContains(response, 'value="not-an-email"')
        self.assertContains(response, 'value="Amina Farmer"')
        self.assertNotContains(response, self.payload()['password1'])
        self.assertFalse(User.objects.exists())

    def test_duplicate_email_is_case_insensitive_and_retained(self):
        User.objects.create_user(email='signup@example.invalid')
        response = self.client.post(reverse('register'), self.payload(email='SIGNUP@example.invalid'))
        self.assertIn('email', response.context['form'].errors)
        self.assertContains(response, 'value="SIGNUP@example.invalid"')
        self.assertEqual(User.objects.count(), 1)

    def test_weak_passwords_are_rejected_without_records(self):
        for password in ('123', 'password', '123456789012'):
            with self.subTest(password=password):
                response = self.client.post(reverse('register'), self.payload(password1=password, password2=password))
                self.assertIn('password2', response.context['form'].errors)

                self.assertFalse(User.objects.exists())

    def test_password_mismatch_has_field_error_and_no_password_echo(self):
        response = self.client.post(reverse('register'), self.payload(password2='Different-QA-859!'))
        self.assertIn('password2', response.context['form'].errors)
        self.assertContains(response, 'id="registration-password2-errors"')
        self.assertNotContains(response, 'Different-QA-859!')
        self.assertFalse(User.objects.exists())

    def test_missing_consent_has_clear_error_without_creation(self):
        response = self.client.post(reverse('register'), self.payload(terms_accepted=''))
        self.assertIn('terms_accepted', response.context['form'].errors)
        self.assertContains(response, 'Please confirm that you understand the limits of AI results.')
        self.assertFalse(User.objects.exists())

    def test_three_languages_default_selection_and_validation(self):
        for language in ('en', 'sw', 'am'):
            with self.subTest(language=language), translation.override(language):
                self.client.cookies['django_language'] = language
                response = self.client.get(reverse('register'))
                self.assertEqual(response.context['form']['preferred_language'].value(), language)
                self.assertContains(response, translation.gettext('Show password'))
                response = self.client.post(reverse('register'), self.payload(
                    preferred_language=language, terms_accepted='', password2='different'))
                self.assertEqual(response.context['form']['preferred_language'].value(), language)
                self.assertContains(response, translation.gettext('Please confirm that you understand the limits of AI results.'))
                self.assertIn('password2', response.context['form'].errors)
                weak = self.client.post(reverse('register'), self.payload(
                    preferred_language=language, password1='123', password2='123'))
                if language != 'en':
                    self.assertNotIn('This password', ' '.join(weak.context['form'].errors['password2']))

    def test_selected_language_is_saved_and_cookie_set(self):
        for language in ('en', 'sw', 'am'):
            self.client.logout()
            response = self.client.post(reverse('register'), self.payload(
                email=language+'@example.invalid', preferred_language=language))
            self.assertEqual(response.status_code, 302)
            self.assertEqual(User.objects.get(email=language+'@example.invalid').preferred_language, language)
            self.assertEqual(response.cookies['django_language'].value, language)
