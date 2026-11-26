"""The provisional presentation boundary never gates evidence-based generation."""
import copy

from django.test import TestCase, override_settings
from django.urls import reverse

from advisory.models import AdvisoryVersion
from advisory.tests import test_uncertain_advisories as fixtures


@override_settings(DIAGNOSIS_CONFIDENCE_THRESHOLD=0.50)
class ConfidenceThresholdTests(TestCase):
    setUp = fixtures.UncertainAdvisoryTests.setUp
    generate = fixtures.UncertainAdvisoryTests.generate

    def test_all_requested_scores_generate_in_each_interface_language(self):
        for probability in (.30, .49, .50, .663, .70, .90):
            for language in ('en', 'sw', 'am'):
                with self.subTest(probability=probability, language=language):
                    self.case.model_confidence = probability
                    self.case.save()
                    job, retrieval, gemini = self.generate(language, fixtures.payload(language))
                    self.assertEqual(job.status, 'succeeded')
                    self.assertTrue(retrieval.called)
                    self.assertTrue(gemini.return_value.models.generate_content.called)
                    context = job.advisory_version.context_snapshot
                    self.assertEqual(context['confidence_threshold'], .50)
                    self.assertEqual(context['is_uncertain'], probability < .50)
                    self.assertEqual(context['advisory_mode'], 'uncertain' if probability < .50 else 'disease')
                    self.assertEqual(context['confidence'], probability)
                    self.assertFalse(context.get('weather'))
                    self.assertEqual(len(job.advisory_version.sections), 8)
                    prompt = gemini.return_value.models.generate_content.call_args.kwargs['contents']
                    self.assertIn('50.0%', prompt)
                    self.assertNotIn('"confidence_threshold": "70.0%"', prompt)
                    self.assertEqual('UNCERTAIN IMAGE RESULT' in prompt, probability < .50)
                    response = self.client.get(reverse('case-detail', args=[self.case.pk]), HTTP_ACCEPT_LANGUAGE=language)
                    self.assertEqual(response.status_code, 200)
                    self.case.refresh_from_db()
                    self.assertEqual(self.case.model_confidence, probability)

    def test_new_threshold_version_preserves_historical_content_and_context(self):
        self.case.model_confidence = .663
        self.case.save()
        with override_settings(DIAGNOSIS_CONFIDENCE_THRESHOLD=.70):
            old_job, _, _ = self.generate()
        old = old_job.advisory_version
        before = copy.deepcopy((old.content, old.sections, old.context_snapshot, old.source_references))
        new_job, retrieval, gemini = self.generate()
        self.assertNotEqual(new_job.advisory_version_id, old.pk)
        self.assertEqual(new_job.status, 'succeeded')
        self.assertTrue(retrieval.called)
        self.assertTrue(gemini.return_value.models.generate_content.called)
        old.refresh_from_db()
        self.assertEqual((old.content, old.sections, old.context_snapshot, old.source_references), before)
        self.assertTrue(old.context_snapshot['is_uncertain'])
        self.assertFalse(new_job.advisory_version.context_snapshot['is_uncertain'])
        self.assertEqual(AdvisoryVersion.objects.filter(diagnosis=self.case).count(), 2)
