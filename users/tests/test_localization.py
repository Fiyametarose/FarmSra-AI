import gettext
import re
import uuid
from unittest.mock import patch

import polib
from django import forms
from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone, translation

from advisory.models import AdvisoryVersion, RecommendationAction
from crops.models import Crop, Farm
from diagnoses.models import CaseFollowUp, DiagnosisCase
from expert_reviews.models import ExpertMessage, ExpertProfile, ExpertReferral
from notifications.models import Notification
from scripts.maintenance.audit_interface_messages import APPS, audit, source_messages
from users.models import User
from weather.coordinates import save_coordinates
from weather.models import AdministrativeArea
from weather.tests.test_dashboard import observation


class TranslationCatalogTests(SimpleTestCase):
    def test_active_python_and_template_messages_are_translated(self):
        result = audit()
        self.assertGreater(result['source_messages'], 700)
        for language in ('sw', 'am'):
            self.assertEqual(result['languages'][language]['missing'], [])
        messages = {entry['msgid']: entry for entry in source_messages()}
        self.assertIn("You're all caught up! New case updates and expert reviews will appear here.", messages)
        self.assertEqual(messages['%(count)s archived crop is preserved.']['plural'], '%(count)s archived crops are preserved.')

    def test_compiled_catalogs_match_po_and_preserve_placeholders(self):
        placeholders = lambda text: sorted(re.findall(r'%\([^)]+\)[sdf]', text))
        for language in ('sw', 'am'):
            path = settings.BASE_DIR / 'locale' / language / 'LC_MESSAGES' / 'django.po'
            po = polib.pofile(str(path))
            with path.with_suffix('.mo').open('rb') as source:
                compiled = gettext.GNUTranslations(source)
            for entry in po:
                if entry.obsolete or not entry.msgid:
                    continue
                self.assertTrue(entry.translated(), (language, entry.msgid))
                values = list(entry.msgstr_plural.values()) if entry.msgid_plural else [entry.msgstr]
                for value in values:
                    self.assertNotIn('\ufffd', value)
                    self.assertNotIn('????', value)
                    self.assertEqual(placeholders(entry.msgid), placeholders(value), (language, entry.msgid))
                if entry.msgid_plural:
                    for count in (1, 2, 12):
                        self.assertIn(compiled.ngettext(entry.msgid, entry.msgid_plural, count), values)
                elif not entry.msgctxt:
                    self.assertEqual(compiled.gettext(entry.msgid), entry.msgstr)

    def test_all_interface_templates_compile(self):
        for app in APPS:
            for path in (settings.BASE_DIR / app).rglob('*.html'):
                name = path.as_posix().split('/templates/')[-1]
                get_template(name)

    def test_status_and_species_labels_follow_current_language_without_changing_values(self):
        for language in ('en', 'sw', 'am'):
            with translation.override(language):
                for choices in (DiagnosisCase.Crop, DiagnosisCase.Status, Crop.Species, Crop.Status, User.Role, User.Language,
                                ExpertReferral.State, ExpertReferral.RecipientChoice, Notification.EventType, RecommendationAction.Status):
                    for value, label in choices.choices:
                        english = next(str(item.label) for item in choices if item.value == value) if language == 'en' else None
                        self.assertTrue(str(label))
                        if english:
                            self.assertEqual(str(label), english)
                self.assertEqual(DiagnosisCase.Status.COMPLETED.value, 'completed')
                self.assertEqual(str(DiagnosisCase.Status.COMPLETED.label), translation.gettext('Completed'))
                self.assertEqual(str(ExpertReferral.State.REQUESTED.label), translation.gettext('Awaiting Assignment'))
                if language != 'en':
                    self.assertNotEqual(str(DiagnosisCase.Status.COMPLETED.label), 'Completed')
                    self.assertNotEqual(str(ExpertReferral.State.REQUESTED.label), 'Awaiting Assignment')
                    self.assertNotEqual(str(RecommendationAction.Status.NOT_STARTED.label), 'Not Started')

    def test_framework_validation_and_password_plural_messages_are_localized(self):
        for language in ('sw', 'am'):
            with translation.override(language):
                for field, bad, english in ((forms.CharField(), '', 'This field is required.'),
                    (forms.EmailField(), 'invalid', 'Enter a valid email address.'),
                    (forms.UUIDField(), 'invalid', 'Enter a valid UUID.'),
                    (forms.DateField(), 'invalid', 'Enter a valid date.'),
                    (forms.DateTimeField(), 'invalid', 'Enter a valid date/time.')):
                    with self.assertRaises(forms.ValidationError) as caught:
                        field.clean(bad)
                    self.assertNotEqual(caught.exception.messages[0], english)
                with self.assertRaises(forms.ValidationError) as caught:
                    forms.CharField(max_length=2).clean('long')
                self.assertNotIn('Ensure this value', caught.exception.messages[0])
                self.assertIn('2', caught.exception.messages[0])
                self.assertIn('4', caught.exception.messages[0])
                from django.contrib.auth.password_validation import MinimumLengthValidator
                self.assertNotIn('Your password', MinimumLengthValidator(8).get_help_text())

    def test_amharic_calendar_labels_and_relative_age_keep_dates_unchanged(self):
        from django.utils.dateformat import format as date_format
        from django.utils.timesince import timesince
        with translation.override('am'):
            now = timezone.now()
            text = date_format(now, 'd M Y')
            self.assertIn(str(now.year), text)
            self.assertRegex(text, '[\u1200-\u137f]')
            self.assertNotIn('minute', timesince(now-timezone.timedelta(minutes=2), now))
            self.assertNotEqual(translation.gettext('Registered Farm'), 'Registered Farm')


class LocalizedInterfaceTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user('locale-farmer@example.test', 'password', first_name='Asha')
        self.expert = User.objects.create_user('locale-expert@example.test', 'password', role='expert', first_name='Abebe')
        ExpertProfile.objects.create(user=self.expert, specialization='Stored specialization', service_areas='Mekelle', availability='available')
        self.root = AdministrativeArea.objects.create(pk='iso3166:ET', country_code='ET', level=0, name='Ethiopia', source='https://example.test')
        self.area = AdministrativeArea.objects.create(pk='test:tigray', country_code='ET', level=1, parent=self.root, name='Tigray', division_name='Region', source='https://example.test')
        self.farm = Farm.objects.create(farmer=self.farmer, name='Hidase farm', location='Hidase, Adi Haki, Mekelle, Tigray, Ethiopia', country='ET', admin_area=self.area)
        save_coordinates(self.farm, 13.49, 39.47, 'map_confirmed', 'farm')
        self.crop = Crop.objects.create(farmer=self.farmer, farm=self.farm, growing_location_mode='farm', name='Stored crop name', species='tomato')
        self.case = DiagnosisCase.objects.create(farmer=self.farmer, registered_crop=self.crop, crop='tomato', image='test.jpg',
            status='completed', predicted_class='Tomato_Early_blight', model_confidence=.9, completed_at=timezone.now())
        DiagnosisCase.objects.create(farmer=self.farmer, crop='potato', image='pending.jpg', status='pending')
        for version, language in enumerate(('en', 'sw', 'am'), 1):
            AdvisoryVersion.objects.create(diagnosis=self.case, version=version, language=language, status='succeeded', content='Stored advisory', sections={})
        self.referral = ExpertReferral.objects.create(diagnosis=self.case, state='assigned', assigned_expert=self.expert, recipient_choice='specific', selected_expert=self.expert)
        self.message = ExpertMessage.objects.create(referral=self.referral, sender=self.farmer, body='Stored message must remain unchanged')
        RecommendationAction.objects.create(farmer=self.farmer, advisory_version=self.case.advisory_versions.first(),
            section_key='monitoring', recommendation='Stored recommendation unchanged')
        CaseFollowUp.objects.create(diagnosis=self.case, condition='improving', symptoms='Stored observation', observed_at=timezone.now(), request_token=uuid.uuid4())
        Notification.objects.create(recipient=self.farmer, event_type='new_message', event_key='localization', metadata={'referral_id': str(self.referral.pk)})

    def localized_get(self, user, language, route, args=None):
        self.client.force_login(user)
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
        response = self.client.get(reverse(route, args=args))
        self.assertEqual(response.status_code, 200, (language, route))
        self.assertContains(response, 'lang="' + language + '"')
        self.assertNotContains(response, '\ufffd')
        return response

    @patch('weather.views.get_weather_by_coords')
    def test_farmer_page_matrix_preserves_saved_names_and_content(self, weather):
        weather.return_value = observation(timezone.now())
        routes = [(name, None) for name in ('dashboard', 'settings-account', 'settings-preferences', 'settings-notifications', 'farm-list', 'farm-add', 'crop-list', 'crop-add', 'select-crop', 'history', 'agricultural-experts', 'notifications:inbox')]
        routes += [('farm-edit', [self.farm.pk]), ('crop-edit', [self.crop.pk]), ('crop-detail', [self.crop.pk]),
                   ('case-upload', ['tomato']), ('case-detail', [self.case.pk]), ('case-guidance', [self.case.pk])]
        for language in ('en', 'sw', 'am'):
            for route, args in routes:
                with self.subTest(language=language, route=route):
                    self.localized_get(self.farmer, language, route, args)
            response = self.client.get(reverse('weather:widget'))
            with translation.override(language):
                self.assertContains(response, translation.gettext('Humidity'))
                self.assertContains(response, translation.gettext('Current conditions'))
                detail = self.client.get(reverse('crop-detail', args=[self.crop.pk]))
                self.assertContains(detail, translation.gettext('Crop Details'))
                self.assertContains(detail, translation.gettext('Active'))
                if language != 'en':
                    self.assertNotContains(detail, '>Species:')
                    self.assertNotContains(detail, '>Crop Details<')
            self.assertContains(response, self.farm.location)
        self.message.refresh_from_db()
        self.assertEqual(self.message.body, 'Stored message must remain unchanged')
        self.crop.refresh_from_db()
        self.assertEqual(self.crop.name, 'Stored crop name')
        self.case.refresh_from_db()
        self.assertEqual(self.case.predicted_class, 'Tomato_Early_blight')

    def test_expert_pages_and_referral_statuses(self):
        for language in ('en', 'sw', 'am'):
            for route, args in [('expert-dashboard', None), ('expert-assigned-cases', None), ('expert-history', None),
                ('expert-settings', None), ('expert-settings-preferences', None), ('expert-settings-notifications', None), ('expert-case-detail', [self.referral.pk])]:
                response = self.localized_get(self.expert, language, route, args)
                if route == 'expert-case-detail':
                    self.assertContains(response, self.message.body)
                    with translation.override(language):
                        self.assertEqual(response.context['referral'].get_recipient_choice_display(), translation.gettext('Specific expert'))
                        self.assertContains(response, translation.gettext('Not Started'))
                    self.assertContains(response, 'Abebe')
            for state, msgid in [('requested', 'Awaiting Assignment'), ('reviewed', 'Review Completed')]:
                self.referral.state = state
                self.referral.save(update_fields=['state'])
                response = self.localized_get(self.farmer, language, 'agricultural-experts')
                with translation.override(language):
                    self.assertContains(response, translation.gettext(msgid))
                    if language != 'en':
                        self.assertNotContains(response, msgid)
            self.referral.state = 'assigned'
            self.referral.save(update_fields=['state'])

    def test_consultation_and_followup_validation_messages_in_three_languages(self):
        for language in ('en', 'sw', 'am'):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
            for user in (self.farmer, self.expert):
                self.client.force_login(user)
                response = self.client.post(reverse('expert-send-message', args=[self.referral.pk]), {'body': 'x' * 2001})
                self.assertEqual(response.status_code, 400)
                if language != 'en':
                    self.assertNotContains(response, 'Ensure this value', status_code=400)
            self.client.force_login(self.expert)
            response = self.client.post(reverse('expert-submit-review', args=[self.referral.pk]), {})
            self.assertEqual(response.status_code, 400)
            if language != 'en':
                self.assertNotContains(response, 'This field is required.', status_code=400)
            self.client.force_login(self.farmer)
            response = self.client.post(reverse('case-follow-up', args=[self.case.pk]), {'request_token': str(uuid.uuid4())})
            self.assertEqual(response.status_code, 400)
            with translation.override(language):
                self.assertContains(response, translation.gettext('Select the crop condition'), status_code=400)

    def test_location_json_names_unchanged_and_labels_translated(self):
        for language in ('en', 'sw', 'am'):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
            result = self.client.get(reverse('weather:areas'), {'parent': self.root.pk, 'centers': '0'}).json()
            self.assertEqual(result['options'][0]['name'], 'Tigray')
            with translation.override(language):
                self.assertEqual(result['options'][0]['division_label'], translation.gettext('Region'))
                response = self.client.get(reverse('weather:areas'), {'page': 'invalid'})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()['error'], translation.gettext('Invalid page.'))

    def test_language_switch_persists_cookie_and_preference(self):
        self.client.force_login(self.farmer)
        for language in ('sw', 'am', 'en'):
            response = self.client.post(reverse('set_language'), {'language': language, 'next': reverse('dashboard')}, follow=True)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'lang="' + language + '"')
            self.farmer.refresh_from_db()
            self.assertEqual(self.farmer.preferred_language, language)

    def test_language_switch_after_validation_returns_to_gettable_case_page(self):
        for user, route, target in ((self.farmer, 'expert-send-message', reverse('case-detail', args=[self.case.pk])),
                                   (self.expert, 'expert-send-message', reverse('expert-case-detail', args=[self.referral.pk])),
                                   (self.expert, 'expert-submit-review', reverse('expert-case-detail', args=[self.referral.pk]))):
            self.client.force_login(user)
            response = self.client.post(reverse(route, args=[self.referral.pk]), {})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.context['language_switch_url'], target)
            self.assertContains(response, 'name="next" type="hidden" value="' + target + '"', status_code=400)
            switched = self.client.post(reverse('set_language'), {'language': 'am', 'next': target}, follow=True)
            self.assertEqual(switched.status_code, 200)
            self.assertContains(switched, 'lang="am"')

    def test_public_forms_use_localized_labels_and_validation(self):
        self.client.logout()
        for language in ('en', 'sw', 'am'):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
            for route in ('login', 'register'):
                response = self.client.post(reverse(route), {'email': 'invalid'})
                self.assertEqual(response.status_code, 200)
                if language != 'en':
                    self.assertNotContains(response, 'This field is required.')
                    self.assertNotContains(response, 'Enter a valid email address.')

    def test_known_diagnostic_failures_are_translated_only_at_display_time(self):
        self.case.status = 'failed'
        self.case.failure_message = 'The tomato model is unavailable.'
        self.case.save(update_fields=['status', 'failure_message'])
        for language in ('en', 'sw', 'am'):
            response = self.localized_get(self.farmer, language, 'case-detail', [self.case.pk])
            with translation.override(language):
                self.assertContains(response, translation.gettext(self.case.failure_message))
            if language != 'en':
                self.assertNotContains(response, 'The tomato model is unavailable.')
        self.case.refresh_from_db()
        self.assertEqual(self.case.failure_message, 'The tomato model is unavailable.')
        self.assertEqual(self.case.predicted_class, 'Tomato_Early_blight')
