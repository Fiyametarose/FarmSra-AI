import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, IntegrityError, connection, connections
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from advisory.models import AdvisoryGenerationJob, AdvisoryVersion
from diagnoses.forms import CaseFollowUpForm
from diagnoses.models import CaseFollowUp, DiagnosisCase
from diagnoses.tests.fixtures import image_upload
from users.models import User


class FollowUpSubmissionTests(TransactionTestCase):
    def setUp(self):
        self.media = tempfile.TemporaryDirectory(prefix='farmsra-followup-submission-')
        self.settings_override = override_settings(MEDIA_ROOT=self.media.name)
        self.settings_override.enable()
        self.addCleanup(self.media.cleanup)
        self.addCleanup(self.settings_override.disable)
        self.farmer = User.objects.create_user('submission@example.test', 'password')
        self.other = User.objects.create_user('other-submission@example.test', 'password')
        self.expert = User.objects.create_user('submission-expert@example.test', 'password', role='expert')
        self.case = self.make_case(self.farmer)
        self.client.force_login(self.farmer)
        self.url = reverse('case-follow-up', args=[self.case.pk])
        self.token = uuid.uuid4()

    def make_case(self, owner):
        case = DiagnosisCase.objects.create(farmer=owner, crop='tomato', image='cases/original.jpg',
            symptoms='Original symptoms', status='completed', predicted_class='Tomato_Early_blight',
            model_confidence=.91, completed_at=timezone.now())
        AdvisoryVersion.objects.create(diagnosis=case, version=1, language='en', status='succeeded',
                                       content='Existing advisory', sections={})
        return case

    def data(self, token=None, **extra):
        return {'request_token': str(token or self.token), 'condition': 'improving',
                'symptoms': 'New leaves look better', 'actions_taken': 'Removed affected leaves',
                'observed_at': timezone.localtime().strftime('%Y-%m-%dT%H:%M'), **extra}

    def files(self):
        return {p.relative_to(self.media.name).as_posix() for p in Path(self.media.name).rglob('*') if p.is_file()}

    def assert_preserved(self):
        self.case.refresh_from_db()
        self.assertEqual((self.case.image.name, self.case.symptoms, self.case.predicted_class, self.case.model_confidence),
                         ('cases/original.jpg', 'Original symptoms', 'Tomato_Early_blight', .91))
        self.assertFalse(AdvisoryGenerationJob.objects.exists())
        self.assertFalse(self.case.reassessments.exists())
        self.assertEqual(self.case.advisory_versions.get().content, 'Existing advisory')

    def concurrent_posts(self, requests):
        barrier = Barrier(len(requests))
        validate = CaseFollowUpForm.is_valid

        def validate_together(form):
            valid = validate(form)
            barrier.wait(timeout=15)
            return valid

        def post_one(item):
            case, token, text = item
            try:
                client = Client()
                client.force_login(self.farmer)
                response = client.post(reverse('case-follow-up', args=[case.pk]),
                    self.data(token, symptoms=text, image=image_upload(name='observation.png')))
                return response.status_code, response.get('Location')
            finally:
                connections.close_all()

        # Force both actual HTTP requests past initial checks and validation
        # before either enters the transactional save on separate connections.
        with patch.object(CaseFollowUpForm, 'is_valid', validate_together):
            with ThreadPoolExecutor(max_workers=len(requests)) as pool:
                futures = [pool.submit(post_one, item) for item in requests]
                return [future.result(timeout=30) for future in futures]

    @patch('diagnoses.views.predict')
    @patch('diagnoses.views.request_reassessment')
    def test_concurrent_same_token_returns_existing_observation_and_one_photo(self, reassess, predict):
        results = self.concurrent_posts([(self.case, self.token, 'First payload'), (self.case, self.token, 'Other payload')])
        self.assertEqual([status for status, _ in results], [302, 302])
        self.assertEqual(results[0][1], results[1][1])
        item = self.case.follow_ups.get()
        self.assertEqual(item.request_token, self.token)
        self.assertIn(item.symptoms, {'First payload', 'Other payload'})
        self.assertEqual(self.files(), {item.image.name})
        self.assertIsNone(item.reassessment_requested_at)
        predict.assert_not_called()
        reassess.assert_not_called()
        self.assert_preserved()

    def test_concurrent_different_tokens_keep_both_observations_and_images(self):
        results = self.concurrent_posts([(self.case, self.token, 'First'), (self.case, uuid.uuid4(), 'Second')])
        self.assertEqual([status for status, _ in results], [302, 302])
        items = list(self.case.follow_ups.all())
        self.assertEqual({item.symptoms for item in items}, {'First', 'Second'})
        self.assertEqual(self.files(), {item.image.name for item in items})
        self.assert_preserved()

    def test_concurrent_global_token_conflict_across_cases_is_safe_and_scoped(self):
        second = self.make_case(self.farmer)
        results = self.concurrent_posts([(self.case, self.token, 'First case'), (second, self.token, 'Second case')])
        self.assertEqual(sorted(status for status, _ in results), [302, 400])
        item = CaseFollowUp.objects.get(request_token=self.token)
        self.assertEqual(self.files(), {item.image.name})
        self.assert_preserved()

    def test_repeated_token_does_not_replace_text_photo_or_history(self):
        self.assertEqual(self.client.post(self.url, self.data(image=image_upload(name='original-followup.png'))).status_code, 302)
        item = self.case.follow_ups.get()
        before = (item.pk, item.symptoms, item.image.name, item.observed_at)
        self.assertEqual(self.client.post(self.url, self.data(symptoms='Replacement', image=image_upload(name='duplicate.png'))).status_code, 302)
        item.refresh_from_db()
        self.assertEqual((item.pk, item.symptoms, item.image.name, item.observed_at), before)
        self.assertEqual(self.files(), {item.image.name})
        self.assert_preserved()

    def test_duplicate_during_model_form_validation_returns_existing(self):
        validate = CaseFollowUpForm.is_valid
        saved = []
        def save_winner_before_validation(form):
            saved.append(CaseFollowUp.objects.create(diagnosis=self.case, request_token=self.token,
                         condition='unchanged', symptoms='Already saved', observed_at=timezone.now()))
            return validate(form)
        with patch.object(CaseFollowUpForm, 'is_valid', save_winner_before_validation):
            response = self.client.post(self.url, self.data(image=image_upload()))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.case.follow_ups.get().pk, saved[0].pk)
        self.assertEqual(self.files(), set())

    def test_integrity_error_recovers_only_matching_owned_case(self):
        def competing_save(case, item):
            CaseFollowUp.objects.create(diagnosis=case, request_token=item.request_token, condition='unchanged',
                                        symptoms='Winning request', observed_at=item.observed_at)
            raise IntegrityError('duplicate token')
        with patch('diagnoses.views.save_follow_up_observation', side_effect=competing_save):
            response = self.client.post(self.url, self.data(image=image_upload()))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.case.follow_ups.get().symptoms, 'Winning request')
        self.assertEqual(self.files(), set())

    def test_partial_upload_failure_rolls_back_row_and_removes_file_then_allows_retry(self):
        original_save = FileSystemStorage._save
        def write_then_fail(storage, name, content):
            original_save(storage, name, content)
            raise OSError('Simulated interrupted upload')
        with patch.object(FileSystemStorage, '_save', write_then_fail):
            response = self.client.post(self.url, self.data(image=image_upload()))
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, 'New leaves look better', status_code=503)
        self.assertTrue(response.context['follow_up_form'].non_field_errors())
        self.assertFalse(self.case.follow_ups.exists())
        self.assertEqual(self.files(), set())
        self.assertEqual(self.client.post(self.url, self.data(image=image_upload())).status_code, 302)
        self.assertEqual(self.files(), {self.case.follow_ups.get().image.name})
        self.assert_preserved()

    def test_database_commit_failure_cleans_successfully_uploaded_image(self):
        with patch.object(connection, 'commit', side_effect=DatabaseError('Simulated commit failure')):
            response = self.client.post(self.url, self.data(image=image_upload()))
        self.assertEqual(response.status_code, 503)
        self.assertFalse(self.case.follow_ups.exists())
        self.assertEqual(self.files(), set())
        self.assert_preserved()

    def test_failed_database_update_does_not_delete_earlier_followup_image(self):
        self.client.post(self.url, self.data(image=image_upload()))
        earlier = self.case.follow_ups.get()
        save = CaseFollowUp.save
        def fail_image_update(item, *args, **kwargs):
            if kwargs.get('update_fields') == ['image']:
                raise IntegrityError('Simulated failed image reference update')
            return save(item, *args, **kwargs)
        with patch.object(CaseFollowUp, 'save', fail_image_update):
            response = self.client.post(self.url, self.data(uuid.uuid4(), image=image_upload()))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.case.follow_ups.get().pk, earlier.pk)
        self.assertEqual(self.files(), {earlier.image.name})
        self.assert_preserved()

    def test_invalid_image_or_token_writes_nothing(self):
        bad_image = SimpleUploadedFile('broken.png', b'not an image', content_type='image/png')
        response = self.client.post(self.url, self.data(image=bad_image))
        self.assertEqual(response.status_code, 400)
        self.assertIn('image', response.context['follow_up_form'].errors)
        self.assertEqual(self.client.post(self.url, self.data(token='invalid', image=image_upload())).status_code, 400)
        self.assertFalse(self.case.follow_ups.exists())
        self.assertEqual(self.files(), set())

    def test_unauthorized_requests_cannot_reuse_token_or_upload_images(self):
        self.client.post(self.url, self.data(image=image_upload()))
        item = self.case.follow_ups.get()
        for user, status in ((self.other, 404), (self.expert, 403), (None, 302)):
            self.client.logout()
            if user:
                self.client.force_login(user)
            self.assertEqual(self.client.post(self.url, self.data(image=image_upload())).status_code, status)
        self.assertEqual(self.case.follow_ups.get().pk, item.pk)
        self.assertEqual(self.files(), {item.image.name})
        self.assert_preserved()

    def test_other_farmers_token_is_not_returned_for_an_owned_case(self):
        other_case = self.make_case(self.other)
        other_item = CaseFollowUp.objects.create(diagnosis=other_case, request_token=self.token,
            condition='unchanged', symptoms='Private other farmer text', observed_at=timezone.now())
        response = self.client.post(self.url, self.data(image=image_upload()))
        self.assertEqual(response.status_code, 400)
        self.assertNotContains(response, 'Private other farmer text', status_code=400)
        self.assertEqual(CaseFollowUp.objects.get(request_token=self.token).pk, other_item.pk)
        self.assertFalse(self.case.follow_ups.exists())
        self.assertEqual(self.files(), set())
