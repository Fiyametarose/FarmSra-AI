import uuid
from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from advisory.models import AdvisoryGenerationJob, AdvisoryVersion, RecommendationAction
from diagnoses.models import CaseFollowUp, DiagnosisCase
from diagnoses.tests.fixtures import image_upload
from expert_reviews.forms import ExpertMessageForm
from expert_reviews.models import ExpertMessage, ExpertReferral, ExpertReview
from notifications.models import Notification
from users.models import User
from weather.models import WeatherSnapshot
from weather.services import persist_weather_snapshot


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class ConsultationValidationTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user('validation-farmer@example.test', 'password')
        self.other = User.objects.create_user('validation-other@example.test', 'password')
        self.expert = User.objects.create_user('validation-expert@example.test', 'password', role='expert')
        self.unassigned = User.objects.create_user('validation-unassigned@example.test', 'password', role='expert')
        self.case = DiagnosisCase.objects.create(farmer=self.farmer, crop='tomato', image=image_upload(),
            status='completed', predicted_class='Tomato_Early_blight', model_confidence=.91,
            symptoms='Saved crop symptoms', completed_at=timezone.now())
        self.child = DiagnosisCase.objects.create(farmer=self.farmer, crop='tomato', image='child.jpg',
            parent_case=self.case, status='completed', predicted_class='Tomato_Late_blight', model_confidence=.85)
        for number, language in enumerate(('en', 'sw', 'am'), 1):
            AdvisoryVersion.objects.create(diagnosis=self.case, version=number, language=language,
                status='succeeded', content='Saved advisory history', sections={})
        self.action = RecommendationAction.objects.create(farmer=self.farmer,
            advisory_version=self.case.advisory_versions.first(), section_key='monitoring', recommendation='Saved action history')
        self.follow_up = CaseFollowUp.objects.create(diagnosis=self.case, condition='improving',
            symptoms='Saved follow-up symptoms', actions_taken='Saved farmer actions', image=image_upload(name='observation.png'),
            observed_at=timezone.now(), request_token=uuid.uuid4(), reassessment=self.child)
        persist_weather_snapshot(self.case, dict(location_name='Saved weather location', location_source='explicit',
            latitude=1, longitude=2, provider='Open-Meteo', observed_at=timezone.now(), temperature=23))
        self.referral = ExpertReferral.objects.create(diagnosis=self.case, assigned_expert=self.expert, state='assigned')
        self.old_message = ExpertMessage.objects.create(referral=self.referral, sender=self.farmer, body='Existing farmer message')
        ExpertMessage.objects.create(referral=self.referral, sender=self.expert, body='Existing expert message')
        prior = ExpertReferral.objects.create(diagnosis=self.case, assigned_expert=self.expert, state='revoked', revoked_at=timezone.now())
        self.prior_review = ExpertReview.objects.create(referral=prior, expert=self.expert, outcome='inconclusive', findings='Preserved earlier review')
        self.private_case = DiagnosisCase.objects.create(farmer=self.other, crop='maize', image='private.jpg',
            symptoms='PRIVATE_OTHER_FARMER', status='completed')
        self.message_url = reverse('expert-send-message', args=[self.referral.pk])
        self.review_url = reverse('expert-submit-review', args=[self.referral.pk])
        self.message_count = ExpertMessage.objects.count()

    def assert_no_partial_submission(self):
        self.assertEqual(ExpertMessage.objects.count(), self.message_count)
        self.assertEqual(ExpertReview.objects.count(), 1)
        self.assertFalse(Notification.objects.exists())
        self.assertFalse(AdvisoryGenerationJob.objects.exists())
        self.referral.refresh_from_db()
        self.assertEqual(self.referral.state, 'assigned')
        self.follow_up.refresh_from_db()
        self.assertTrue(self.follow_up.image.storage.exists(self.follow_up.image.name))
        self.assertEqual(self.follow_up.symptoms, 'Saved follow-up symptoms')
        self.prior_review.refresh_from_db()
        self.assertEqual(self.prior_review.findings, 'Preserved earlier review')

    def assert_complete_expert_context(self, response, status=400):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.context['referral'].pk, self.referral.pk)
        self.assertEqual(list(response.context['follow_ups']), [self.follow_up])
        self.assertEqual([item.pk for item in response.context['assessments']], [self.case.pk, self.child.pk])
        self.assertEqual(response.context['advisory_versions'].count(), 3)
        self.assertEqual(list(response.context['action_progress']), [self.action])
        self.assertEqual(response.context['weather_observations'].count(), 1)
        for text in ('Saved follow-up symptoms', 'Saved farmer actions', 'Saved advisory history',
                     'Saved action history', 'Saved weather location', 'Existing farmer message', 'Existing expert message'):
            self.assertContains(response, text, status_code=status)
        self.assertNotContains(response, 'PRIVATE_OTHER_FARMER', status_code=status)
        self.assertNotContains(response, self.farmer.email, status_code=status)
        self.assertNotContains(response, self.other.email, status_code=status)

    def test_normal_expert_page_and_invalid_message_use_same_context(self):
        self.client.force_login(self.expert)
        normal = self.client.get(reverse('expert-case-detail', args=[self.referral.pk]))
        self.assert_complete_expert_context(normal, 200)
        text = '<script>consultationAttack()</script>' + 'x' * 2001
        failed = self.client.post(self.message_url, {'body': text})
        self.assert_complete_expert_context(failed)
        self.assertEqual(failed.context['message_form']['body'].value(), text)
        self.assertContains(failed, str(escape(text)), status_code=400)
        self.assertNotContains(failed, '<script>consultationAttack()', status_code=400)
        self.assertContains(failed, 'id_body_error', status_code=400)
        self.assertContains(failed, 'aria-invalid="true"', status_code=400)
        self.assert_no_partial_submission()

    def test_invalid_farmer_message_retains_body_and_complete_owned_case(self):
        self.client.force_login(self.farmer)
        text = 'Farmer draft to preserve ' + 'x' * 2001
        response = self.client.post(self.message_url, {'body': text})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.context['message_form']['body'].value(), text)
        self.assertEqual(response.context['case'].pk, self.case.pk)
        self.assertEqual(response.context['active_referral'].pk, self.referral.pk)
        self.assertEqual(response.context['follow_ups'], [self.follow_up])
        self.assertEqual([item.pk for item in response.context['assessments']], [self.case.pk, self.child.pk])
        self.assertEqual(response.context['advisory_versions'].count(), 3)
        self.assertEqual(len(response.context['weather_snapshots']), 1)
        for value in (text, 'Existing farmer message', 'Existing expert message', 'Saved follow-up symptoms',
                      'Saved advisory history', 'Preserved earlier review'):
            self.assertContains(response, value, status_code=400)
        self.assertNotContains(response, 'id="case-weather"', status_code=400)
        self.assertContains(response, 'id_body_error', status_code=400)
        self.assertNotContains(response, 'PRIVATE_OTHER_FARMER', status_code=400)
        self.assert_no_partial_submission()

    def test_missing_and_whitespace_messages_are_field_errors_for_both_participants(self):
        for user in (self.farmer, self.expert):
            self.client.force_login(user)
            for data in ({}, {'body': '   '}):
                with self.subTest(user=user.pk, data=data):
                    response = self.client.post(self.message_url, data)
                    self.assertEqual(response.status_code, 400)
                    self.assertIn('body', response.context['message_form'].errors)
                    self.assertContains(response, 'id_body_error', status_code=400)
                    self.assertContains(response, 'Existing farmer message', status_code=400)
        self.assert_no_partial_submission()

    def test_invalid_review_retains_findings_next_steps_and_all_history(self):
        self.client.force_login(self.expert)
        findings = '<script>consultationAttack()</script> My draft findings'
        steps = 'Preserve these next steps & notes'
        for outcome in ('', 'not-an-outcome'):
            response = self.client.post(self.review_url, {'outcome': outcome, 'findings': findings, 'next_steps': steps})
            self.assert_complete_expert_context(response)
            self.assertIn('outcome', response.context['review_form'].errors)
            self.assertContains(response, 'review-outcome-errors', status_code=400)
            self.assertEqual(response.context['review_form']['findings'].value(), findings)
            self.assertEqual(response.context['review_form']['next_steps'].value(), steps)
            self.assertContains(response, str(escape(findings)), status_code=400)
            self.assertContains(response, str(escape(steps)), status_code=400)
            self.assertNotContains(response, '<script>consultationAttack()', status_code=400)
        self.assert_no_partial_submission()

    def test_missing_review_findings_preserves_selected_outcome_and_notes(self):
        self.client.force_login(self.expert)
        for findings in (None, '   '):
            data = {'outcome': 'alternative', 'next_steps': 'Draft next steps'}
            if findings is not None:
                data['findings'] = findings
            response = self.client.post(self.review_url, data)
            self.assert_complete_expert_context(response)
            self.assertIn('findings', response.context['review_form'].errors)
            self.assertContains(response, '<option value="alternative" selected>', status_code=400)
            self.assertContains(response, 'Draft next steps', status_code=400)
            self.assertContains(response, 'review-findings-errors', status_code=400)
        self.assert_no_partial_submission()

    def test_empty_review_shows_each_required_field_error(self):
        self.client.force_login(self.expert)
        response = self.client.post(self.review_url, {})
        self.assert_complete_expert_context(response)
        self.assertEqual(set(response.context['review_form'].errors), {'outcome', 'findings'})
        self.assertContains(response, 'review-outcome-errors', status_code=400)
        self.assertContains(response, 'review-findings-errors', status_code=400)
        self.assert_no_partial_submission()

    def test_valid_messages_after_failed_attempts_create_one_message_and_notification_each(self):
        for user, recipient in ((self.farmer, self.expert), (self.expert, self.farmer)):
            self.client.force_login(user)
            self.assertEqual(self.client.post(self.message_url, {}).status_code, 400)
            count = ExpertMessage.objects.count()
            notices = Notification.objects.count()
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(self.message_url, {'body': 'Valid message from ' + user.role})
            self.assertEqual(response.status_code, 302)
            self.assertEqual(ExpertMessage.objects.count(), count + 1)
            self.assertEqual(Notification.objects.count(), notices + 1)
            self.assertEqual(Notification.objects.first().recipient_id, recipient.pk)
            self.assertEqual(mail.outbox[-1].to, [recipient.email])
            self.client.get(response['Location'])
            self.assertEqual(ExpertMessage.objects.count(), count + 1)
        self.assertEqual(len(mail.outbox), 2)

    def test_valid_review_after_failure_is_final_and_notifies_once(self):
        self.client.force_login(self.expert)
        self.assertEqual(self.client.post(self.review_url, {}).status_code, 400)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.review_url, {'outcome': 'agrees', 'findings': 'Valid expert finding', 'next_steps': 'Continue monitoring'})
        self.assertEqual(response.status_code, 302)
        self.referral.refresh_from_db()
        self.assertEqual(self.referral.state, 'reviewed')
        self.assertEqual(self.referral.review.findings, 'Valid expert finding')
        self.assertEqual(self.referral.review.next_steps, 'Continue monitoring')
        self.assertEqual(Notification.objects.filter(event_type='expert_reviewed', recipient=self.farmer).count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        response = self.client.post(self.review_url, {'outcome': 'alternative', 'findings': 'Replacement'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(ExpertReview.objects.filter(referral=self.referral).count(), 1)

    def test_invalid_messages_after_review_keep_completed_review_visible(self):
        self.referral.state = 'reviewed'
        self.referral.save(update_fields=['state'])
        ExpertReview.objects.create(referral=self.referral, expert=self.expert, outcome='agrees', findings='Completed expert finding')
        for user in (self.farmer, self.expert):
            self.client.force_login(user)
            response = self.client.post(self.message_url, {})
            self.assertEqual(response.status_code, 400)
            self.assertContains(response, 'Completed expert finding', status_code=400)
            self.assertContains(response, 'Saved follow-up symptoms', status_code=400)
        self.assertEqual(ExpertMessage.objects.count(), self.message_count)
        self.assertEqual(ExpertReview.objects.filter(referral=self.referral).count(), 1)

    def test_unauthorized_submissions_return_no_private_case_context(self):
        for user in (self.other, self.unassigned, self.farmer, None):
            self.client.logout()
            if user:
                self.client.force_login(user)
            urls = [self.review_url] if user == self.farmer else [self.message_url, self.review_url]
            for url in urls:
                response = self.client.post(url, {})
                self.assertIn(response.status_code, (302, 403, 404))
                self.assertNotContains(response, 'Saved crop symptoms', status_code=response.status_code)
                self.assertNotContains(response, 'Existing farmer message', status_code=response.status_code)
        self.assert_no_partial_submission()

    def test_revoked_or_unassigned_consultations_deny_before_showing_errors(self):
        for state in ('revoked', 'requested'):
            self.referral.state = state
            self.referral.save(update_fields=['state'])
            for user in (self.farmer, self.expert):
                self.client.force_login(user)
                for url in (self.message_url, self.review_url):
                    response = self.client.post(url, {})
                    self.assertEqual(response.status_code, 403)
                    self.assertNotContains(response, 'Saved crop symptoms', status_code=403)
                    self.assertNotContains(response, 'Existing farmer message', status_code=403)
        self.assertEqual(ExpertMessage.objects.count(), self.message_count)
        self.assertFalse(Notification.objects.exists())

    def test_revocation_during_message_validation_is_rechecked_for_both_senders(self):
        validate = ExpertMessageForm.is_valid
        def revoke(form):
            result = validate(form)
            ExpertReferral.objects.filter(pk=self.referral.pk).update(state='revoked')
            return result
        for user in (self.farmer, self.expert):
            ExpertReferral.objects.filter(pk=self.referral.pk).update(state='assigned')
            self.client.force_login(user)
            with patch.object(ExpertMessageForm, 'is_valid', revoke):
                response = self.client.post(self.message_url, {})
            self.assertEqual(response.status_code, 403)
            self.assertNotContains(response, 'Existing farmer message', status_code=403)
        self.assertEqual(ExpertMessage.objects.count(), self.message_count)
        self.assertFalse(Notification.objects.exists())

    def test_reassignment_during_invalid_expert_message_does_not_render_old_expert_context(self):
        validate = ExpertMessageForm.is_valid
        def reassign(form):
            result = validate(form)
            ExpertReferral.objects.filter(pk=self.referral.pk).update(assigned_expert=self.unassigned)
            return result
        self.client.force_login(self.expert)
        with patch.object(ExpertMessageForm, 'is_valid', reassign):
            response = self.client.post(self.message_url, {})
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, 'Existing farmer message', status_code=404)
        self.assertEqual(ExpertMessage.objects.count(), self.message_count)

    def test_validation_pages_render_in_existing_supported_languages(self):
        for language in ('en', 'sw', 'am'):
            self.client.cookies['django_language'] = language
            for user, url in ((self.farmer, self.message_url), (self.expert, self.message_url), (self.expert, self.review_url)):
                self.client.force_login(user)
                response = self.client.post(url, {})
                self.assertEqual(response.status_code, 400)
                self.assertContains(response, 'lang="' + language + '"', status_code=400)
                self.assertContains(response, 'errorlist', status_code=400)
                self.assertContains(response, 'Saved follow-up symptoms', status_code=400)
        self.assert_no_partial_submission()
