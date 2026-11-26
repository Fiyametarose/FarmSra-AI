"""File storage must not outlive a failed photo-reassessment transaction."""
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from django.core.files.storage import FileSystemStorage
from django.db import DatabaseError, IntegrityError, connection, connections, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from diagnoses.followups import request_reassessment
from diagnoses.models import CaseFollowUp, DiagnosisCase
from diagnoses.tests.fixtures import image_upload
from users.models import User


class ReassessmentStorageTests(TransactionTestCase):
    def setUp(self):
        media = tempfile.TemporaryDirectory(prefix='farmsra-reassessment-')
        self.media = Path(media.name)
        self.addCleanup(media.cleanup)
        self.enterContext(override_settings(MEDIA_ROOT=media.name))
        self.owner = User.objects.create_user('reassessment-storage@example.test')
        self.case = DiagnosisCase.objects.create(farmer=self.owner, crop='tomato', image=image_upload(),
            status='completed', predicted_class='Tomato_Early_blight', model_confidence=.91,
            growing_location_snapshot={'version': 1, 'name': 'Recorded growing location', 'point': None})
        self.follow_up = CaseFollowUp.objects.create(diagnosis=self.case, condition='worsening',
            symptoms='New observations', image=image_upload(name='observation.png'),
            request_token=uuid.uuid4(), observed_at=timezone.now())
        self.original_files = self.files()
        self.original_bytes = {name: (self.media / name).read_bytes() for name in self.original_files}

    def files(self):
        return {path.relative_to(self.media).as_posix() for path in self.media.rglob('*') if path.is_file()}

    def assert_rolled_back(self):
        self.assertFalse(self.case.reassessments.exists())
        self.follow_up.refresh_from_db()
        self.assertIsNone(self.follow_up.reassessment_id)
        self.assertIsNone(self.follow_up.reassessment_requested_at)
        self.assertEqual(self.files(), self.original_files)
        for name, data in self.original_bytes.items():
            self.assertEqual((self.media / name).read_bytes(), data)

    def test_failed_child_insert_writes_no_image(self):
        save = DiagnosisCase.save
        def fail_child(case, *args, **kwargs):
            if case.parent_case_id:
                raise IntegrityError('Simulated child insert failure')
            return save(case, *args, **kwargs)
        with patch.object(DiagnosisCase, 'save', fail_child), self.assertRaises(IntegrityError):
            request_reassessment(self.follow_up.pk, self.owner)
        self.assert_rolled_back()

    def test_failed_image_reference_update_cleans_only_the_new_image(self):
        save = DiagnosisCase.save
        def fail_image(case, *args, **kwargs):
            if kwargs.get('update_fields') == ['image']:
                raise DatabaseError('Simulated image reference failure')
            return save(case, *args, **kwargs)
        with patch.object(DiagnosisCase, 'save', fail_image), self.assertRaises(DatabaseError):
            request_reassessment(self.follow_up.pk, self.owner)
        self.assert_rolled_back()

    def test_failed_followup_link_rolls_back_child_and_removes_new_image(self):
        with patch.object(CaseFollowUp, 'save', side_effect=DatabaseError('Simulated link failure')):
            with self.assertRaises(DatabaseError):
                request_reassessment(self.follow_up.pk, self.owner)
        self.assert_rolled_back()
        # A retried request can complete normally after rollback.
        _, child, _ = request_reassessment(self.follow_up.pk, self.owner)
        self.assertTrue((self.media / child.image.name).exists())

    def test_failed_commit_removes_new_image_and_preserves_history(self):
        with patch.object(connection, 'commit', side_effect=DatabaseError('Simulated commit failure')):
            with self.assertRaises(DatabaseError):
                request_reassessment(self.follow_up.pk, self.owner)
        self.assert_rolled_back()

    def test_partial_storage_write_failure_removes_partial_file(self):
        save = FileSystemStorage._save
        def partial_write(storage, name, data):
            save(storage, name, data)
            raise OSError('Simulated interrupted write')
        with patch.object(FileSystemStorage, '_save', partial_write), self.assertRaises(OSError):
            request_reassessment(self.follow_up.pk, self.owner)
        self.assert_rolled_back()

    def test_lost_commit_acknowledgement_does_not_delete_referenced_image(self):
        commit = connection.commit
        def committed_then_failed():
            commit()
            raise DatabaseError('Simulated lost commit acknowledgement')
        with patch.object(connection, 'commit', side_effect=committed_then_failed):
            with self.assertRaises(DatabaseError):
                request_reassessment(self.follow_up.pk, self.owner)
        self.follow_up.refresh_from_db()
        child = self.follow_up.reassessment
        self.assertIsNotNone(child)
        self.assertEqual(self.files(), self.original_files | {child.image.name})
        self.assertEqual((self.media / child.image.name).read_bytes(), self.original_bytes[self.follow_up.image.name])
        self.assertEqual(request_reassessment(self.follow_up.pk, self.owner)[1].pk, child.pk)

    def test_repeated_success_preserves_existing_images_and_pending_pipeline(self):
        _, child, job = request_reassessment(self.follow_up.pk, self.owner)
        _, repeated, repeated_job = request_reassessment(self.follow_up.pk, self.owner)
        self.assertEqual(repeated.pk, child.pk)
        self.assertIsNone(job)
        self.assertIsNone(repeated_job)
        self.assertEqual(child.status, 'pending')
        self.assertEqual(child.growing_location_snapshot, self.case.growing_location_snapshot)
        self.assertEqual(self.files(), self.original_files | {child.image.name})
        self.assertNotEqual(child.image.name, self.follow_up.image.name)
        self.case.refresh_from_db()
        self.assertEqual((self.case.predicted_class, self.case.model_confidence), ('Tomato_Early_blight', .91))

    def test_concurrent_repeated_requests_create_one_child_and_one_copy(self):
        barrier = Barrier(2)
        def request():
            try:
                barrier.wait(timeout=10)
                return request_reassessment(self.follow_up.pk, self.owner)[1].pk
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(request) for _ in range(2)]
            ids = [future.result(timeout=20) for future in futures]
        self.assertEqual(ids[0], ids[1])
        child = self.case.reassessments.get()
        self.assertEqual(self.files(), self.original_files | {child.image.name})

    def test_nested_transaction_is_rejected_before_any_copy(self):
        # File cleanup must enclose the real commit, not just an inner savepoint.
        with transaction.atomic(), self.assertRaises(RuntimeError):
            request_reassessment(self.follow_up.pk, self.owner)
        self.assert_rolled_back()
