import copy
import io
import json
from unittest.mock import patch
from types import SimpleNamespace

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from advisory.models import AdvisoryGenerationJob, AdvisoryResult, AdvisoryVersion
from advisory.selection import advisory_state
from advisory.tests.test_uncertain_advisories import EVIDENCE, payload
from advisory.uncertainty import POLICY
from advisory.workflow import enqueue_for_case, generate_for_case
from diagnoses.models import DiagnosisCase
from users.models import User


class PersistentOutputTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user("persistent@example.invalid")
        self.case = DiagnosisCase.objects.create(farmer=self.farmer, crop="tomato", status="completed",
            predicted_class="Tomato_Early_blight", model_confidence=.6627026200294495,
            symptoms="Brown rings on lower leaves", growing_location_snapshot={"version": 1, "point": None, "name": ""})
        self.client.force_login(self.farmer)

    def old_version(self, number=1, policy="uncertain-evidence-v1"):
        return AdvisoryVersion.objects.create(diagnosis=self.case, version=number, language="en", status="succeeded",
            context_snapshot={"is_uncertain": True, "advisory_policy": policy},
            sections={key: "Not applicable to this result." for key in payload() if key != "citations"},
            content="The model prediction is uncertain because its confidence is below the advisory threshold.",
            is_generated=False)

    def worker(self, job):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), \
             patch("advisory.workflow.retrieve_evidence", return_value=EVIDENCE), \
             patch("advisory.services.genai.Client") as client:
            client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(payload()))
            output = io.StringIO()
            call_command("run_advisory_worker", once=True, job_id=str(job.pk), stdout=output)
            self.assertIn(POLICY, output.getvalue())

    def test_exact_policy_marked_fallback_is_replaced_by_a_new_completed_version(self):
        old = self.old_version()
        before = copy.deepcopy(dict(sections=old.sections, content=old.content, context=old.context_snapshot))
        response = self.client.get(reverse("case-guidance", args=[self.case.pk]))
        self.assertNotContains(response, "Not applicable to this result")
        self.assertNotContains(response, "Retrieved Material")
        self.assertContains(response, "guidance is being prepared")
        job = self.case.advisory_jobs.get()
        self.assertEqual(job.advisory_version.version, 2)
        self.assertEqual(self.client.get(reverse("advisory-status", args=[self.case.pk])).json()["status"], "pending")
        self.worker(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "succeeded")
        self.assertEqual(job.advisory_version.context_snapshot["executed_advisory_policy"], POLICY)
        for route, key in (("case-detail", "advisory_version"), ("case-guidance", "advisory")):
            response = self.client.get(reverse(route, args=[self.case.pk]))
            self.assertEqual(response.context[key].pk, job.advisory_version_id)
            self.assertContains(response, 'data-advisory-version="'+str(job.advisory_version_id)+'"')
            self.assertContains(response, payload()["prevention"])
            self.assertNotContains(response, "Not applicable to this result")
            self.assertNotContains(response, "Retrieved Material")
        old.refresh_from_db()
        self.assertEqual(before, dict(sections=old.sections, content=old.content, context=old.context_snapshot))

    def test_a_newer_obsolete_fallback_cannot_replace_available_grounded_guidance(self):
        good = AdvisoryVersion.objects.create(diagnosis=self.case, version=1, language="en", status="succeeded",
            is_generated=True, sections={k:v for k,v in payload().items() if k != "citations"},
            content="Saved evidence-grounded inspection guidance.", source_references=EVIDENCE)
        self.old_version(number=2)
        response = self.client.get(reverse("case-guidance", args=[self.case.pk]))
        self.assertEqual(response.context["advisory"].pk, good.pk)
        self.assertNotContains(response, "Not applicable to this result")
        self.assertTrue(response.context["advisory_pending"])

    def test_stale_worker_output_is_not_reported_ready_even_with_current_request_policy(self):
        job = enqueue_for_case(self.case, self.farmer)
        version = job.advisory_version
        version.status = "succeeded"
        version.sections = {"prevention": "Not applicable to this result."}
        version.save()
        job.status = "succeeded"
        job.save()
        state = self.client.get(reverse("advisory-status", args=[self.case.pk])).json()
        self.assertEqual(state["status"], "failed")
        self.assertIsNone(state["version_id"])
        response = self.client.post(reverse("generate-advisory", args=[self.case.pk]))
        self.assertEqual(response.status_code, 302)
        newer = self.case.advisory_jobs.order_by("-created_at").first()
        self.assertNotEqual(newer.pk, job.pk)
        self.assertEqual(newer.advisory_version.version, 2)
        job.refresh_from_db()
        self.assertEqual(job.status, "succeeded")  # History is not rewritten.

    def test_generation_is_attempted_at_zero_low_boundary_and_full_confidence(self):
        for confidence in (0.0, .01, .35, .6627026200294495, .70, 1.0):
            self.case.model_confidence = confidence
            self.case.save()
            with patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), \
                 patch("advisory.workflow.retrieve_evidence", return_value=EVIDENCE) as retrieve, \
                 patch("advisory.services.genai.Client") as client:
                client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(payload()))
                job = generate_for_case(self.case, self.farmer)
            self.assertEqual(job.status, "succeeded")
            self.assertEqual(retrieve.call_count, 2 if self.case.is_uncertain else 1)
            self.assertEqual(job.advisory_version.context_snapshot["confidence"], confidence)
            self.assertEqual(job.advisory_version.context_snapshot["generation_path"], "rag")

    def test_missing_evidence_for_healthy_result_fails_instead_of_claiming_retrieved_material(self):
        self.case.predicted_class = "Tomato_healthy"
        self.case.model_confidence = 1
        self.case.save()
        with patch("advisory.workflow.retrieve_evidence", return_value=[]):
            job = generate_for_case(self.case, self.farmer)
        self.assertEqual(job.status, "failed")
        self.assertFalse(job.advisory_version.content)
        response = self.client.get(reverse("case-guidance", args=[self.case.pk]))
        self.assertNotContains(response, "Retrieved Material")

    def test_crop_care_evidence_complements_symptom_results_without_duplicate_chunks(self):
        # Exercise the uncertain retrieval branch under the current boundary.
        self.case.model_confidence = .49
        self.case.save()
        care = {**EVIDENCE[0], "chunk_id": "crop-care", "text": "Rotate tomato crops and keep foliage dry."}
        with patch("advisory.workflow.retrieve_evidence", side_effect=[EVIDENCE, EVIDENCE+[care]]) as retrieve, \
             patch("advisory.workflow.generate_advisory_payload", return_value=(
                 "Evidence-grounded inspection and prevention", ["crop-care"],
                 {key:value for key,value in payload().items() if key != "citations"})) as generate:
            job = generate_for_case(self.case, self.farmer)
        self.assertEqual(job.status, "succeeded")
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual([item["chunk_id"] for item in generate.call_args.args[2]], [EVIDENCE[0]["chunk_id"],"crop-care"])
        self.assertEqual(job.advisory_version.source_references[0]["chunk_id"], "crop-care")

    def test_legacy_current_mirror_is_archived_before_new_generation(self):
        legacy = AdvisoryResult.objects.create(diagnosis=self.case, content="Historical legacy text.", is_generated=False)
        job = enqueue_for_case(self.case, self.farmer)
        self.assertEqual(job.advisory_version.version, 2)
        historical = self.case.advisory_versions.get(version=1)
        self.assertEqual(historical.content, legacy.content)
        self.worker(job)
        historical.refresh_from_db()
        self.assertEqual(historical.content, "Historical legacy text.")

    def test_targeted_worker_does_not_claim_an_unrelated_job(self):
        other_case = DiagnosisCase.objects.create(farmer=self.farmer, crop="tomato", status="completed",
            predicted_class="Tomato_Early_blight", model_confidence=.9)
        other = enqueue_for_case(other_case, self.farmer)
        selected = enqueue_for_case(self.case, self.farmer)
        self.worker(selected)
        other.refresh_from_db()
        self.assertEqual(other.status, "pending")
