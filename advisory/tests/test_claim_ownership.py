from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections
from django.test import TransactionTestCase
from django.utils import timezone

from diagnoses.models import DiagnosisCase
from advisory.models import AdvisoryGenerationJob, AdvisoryResult, AdvisoryVersion
from advisory.workflow import claim_next_job, enqueue_for_case, execute_job, fail_claimed_job


class ClaimOwnershipTests(TransactionTestCase):
    def setUp(self):
        self.farmer = get_user_model().objects.create_user('claim@example.test', 'password')
        self.case = DiagnosisCase.objects.create(
            farmer=self.farmer, crop='tomato', image='cases/claim.jpg', status='completed',
            predicted_class='Tomato_Early_blight', model_confidence=.9,
        )
        enqueue_for_case(self.case, self.farmer)
        # The old worker has a real, now-expired claim, rather than a fabricated
        # in-memory timestamp. A separate connection performs every reclaim.
        with patch('advisory.workflow.timezone.now', return_value=timezone.now()-timedelta(hours=1)):
            self.old = claim_next_job()
        self.old_claim = self.old.claimed_at

    def reclaim(self):
        def another_worker():
            try:
                return claim_next_job()
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(another_worker).result(timeout=10)

    def assert_owned_by(self, new):
        job = AdvisoryGenerationJob.objects.get(pk=self.old.pk)
        version = AdvisoryVersion.objects.get(pk=job.advisory_version_id)
        self.assertEqual(job.claimed_at, new.claimed_at)
        self.assertEqual(job.status, 'running')
        self.assertEqual(job.stage, 'retrieving')
        self.assertEqual(version.status, 'running')
        self.assertEqual(version.started_at, new.claimed_at)
        self.assertIsNone(version.completed_at)
        self.assertFalse(version.content)
        self.assertFalse(AdvisoryResult.objects.exists())

    def test_expired_claim_can_be_reclaimed_but_active_claim_cannot(self):
        new = self.reclaim()
        self.assertEqual(new.pk, self.old.pk)
        self.assertNotEqual(new.claimed_at, self.old_claim)
        self.assertEqual(new.attempt_count, 2)
        self.assertIsNone(self.reclaim())
        self.assert_owned_by(new)

    def test_stale_worker_cannot_adopt_reclaimed_claim_on_entry(self):
        new = self.reclaim()
        retrieve = Mock()
        execute_job(self.old, retrieve_func=retrieve)
        retrieve.assert_not_called()
        self.assert_owned_by(new)

    def test_reclaim_during_retrieval_blocks_old_stage_and_generation(self):
        new = []
        def retrieve(*args, **kwargs):
            new.append(self.reclaim())
            return [{'chunk_id': 'evidence'}]
        generate = Mock()
        execute_job(self.old, retrieve_func=retrieve, generate_func=generate)
        generate.assert_not_called()
        self.assert_owned_by(new[0])

    def test_reclaim_during_generation_blocks_old_success(self):
        new = []
        def generate(*args):
            new.append(self.reclaim())
            return 'Old result', ['evidence'], {'diagnosis_summary': 'Old result'}
        execute_job(self.old, retrieve_func=lambda *a, **k: [{'chunk_id': 'evidence'}], generate_func=generate)
        self.assert_owned_by(new[0])

    def test_previous_worker_exception_does_not_fail_reclaimed_job(self):
        new = []
        def old_execution(job):
            new.append(self.reclaim())
            # Even if a worker's job object was refreshed, the command must use
            # the immutable claim captured before invoking its execution.
            job.refresh_from_db()
            raise RuntimeError('Old worker failed')
        with patch('advisory.management.commands.run_advisory_worker.claim_next_job', return_value=self.old), \
             patch('advisory.management.commands.run_advisory_worker.execute_job', side_effect=old_execution), \
             patch('advisory.management.commands.run_advisory_worker.traceback.print_exc'):
            call_command('run_advisory_worker', once=True, stdout=StringIO(), stderr=StringIO())
        self.assert_owned_by(new[0])

    def test_current_owner_failure_updates_job_and_version_together(self):
        self.assertTrue(fail_claimed_job(self.old.pk, self.old_claim))
        job = AdvisoryGenerationJob.objects.get(pk=self.old.pk)
        version = job.advisory_version
        self.assertEqual(job.status, 'failed')
        self.assertEqual(job.error_code, 'worker_error')
        self.assertEqual(version.status, 'failed')
        self.assertEqual(job.completed_at, version.completed_at)
        self.assertFalse(fail_claimed_job(job.pk, self.old_claim))

    def test_new_owner_can_complete_after_stale_failure_is_ignored(self):
        new = self.reclaim()
        self.assertFalse(fail_claimed_job(self.old.pk, self.old_claim))
        result = execute_job(new, retrieve_func=lambda *a, **k: [])
        self.assertEqual(result.status, 'failed')
        self.assertEqual(result.error_code, 'evidence_unavailable')
        self.assertEqual(result.advisory_version.status, 'failed')

    def test_current_owner_success_survives_old_failure(self):
        new = self.reclaim()
        result = execute_job(new, retrieve_func=lambda *a, **k: [{'chunk_id': 'evidence'}],
                             generate_func=lambda *a: ('New result', ['evidence'], {'diagnosis_summary': 'New result'}))
        self.assertEqual(result.status, 'succeeded')
        self.assertFalse(fail_claimed_job(self.old.pk, self.old_claim))
        self.assertEqual(AdvisoryResult.objects.get(diagnosis=self.case).content, 'New result')
