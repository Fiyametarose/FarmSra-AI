import os
import uuid
import json
from unittest.mock import patch, MagicMock
from django.core.exceptions import PermissionDenied
from django.test import TestCase, override_settings
from django.urls import reverse
from users.models import User
from crops.models import Crop
from diagnoses.models import DiagnosisCase
from advisory.models import AdvisoryGenerationJob, AdvisoryResult, AdvisoryVersion
from advisory.services import retrieve_evidence, generate_advisory
from advisory.context import build_case_context, retrieval_query_texts
from advisory.management.commands.ingest_knowledge import parse_frontmatter
from advisory.workflow import claim_next_job, execute_job, generate_for_case

COMPLETE_RESPONSE = {
    "diagnosis_summary": "Gen exp", "symptoms_to_inspect": "Inspect lesions.",
    "possible_causes": "Possible infection.", "immediate_actions": "Remove debris.",
    "prevention": "Use sanitation.", "weather_context": "Weather is not available.",
    "monitoring": "Monitor regularly.", "treatment_considerations": "Evidence is limited.",
    "expert_consultation": "Consult an expert if decline continues.",
}

class AdvisoryTests(TestCase):
    def setUp(self):
        self.farmer1 = User.objects.create_user(email="f1@example.com", password="pwd", role="farmer")
        self.expert = User.objects.create_user(email="ex@example.com", password="pwd", role="expert")
        self.crop1 = Crop.objects.create(farmer=self.farmer1, name="My Tomato", species="tomato")

        self.case_normal = DiagnosisCase.objects.create(
            farmer=self.farmer1, crop="tomato", registered_crop=self.crop1,
            status="completed", predicted_class="Tomato_Early_blight", model_confidence=0.85
        )
        self.case_healthy_tom = DiagnosisCase.objects.create(
            farmer=self.farmer1, crop="tomato", registered_crop=self.crop1,
            status="completed", predicted_class="Tomato_healthy", model_confidence=0.99
        )
        self.case_low_conf = DiagnosisCase.objects.create(
            farmer=self.farmer1, crop="tomato", registered_crop=self.crop1,
            status="completed", predicted_class="Tomato_Late_blight", model_confidence=0.49
        )
        self.case_spider_mite = DiagnosisCase.objects.create(
            farmer=self.farmer1, crop="tomato", registered_crop=self.crop1,
            status="completed", predicted_class="Tomato_Spider_mites_Two_spotted_spider_mite", model_confidence=0.90
        )
        self.case_unfinished = DiagnosisCase.objects.create(
            farmer=self.farmer1, crop="tomato", registered_crop=self.crop1, status="analyzing"
        )
        self.case_failed = DiagnosisCase.objects.create(
            farmer=self.farmer1, crop="tomato", registered_crop=self.crop1, status="failed"
        )

    def test_unauthorized_and_roles(self):
        self.client.login(email="ex@example.com", password="pwd")
        url = reverse('generate-advisory', args=[self.case_normal.id])
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, 403)

    def test_unfinished_and_failed_cases(self):
        self.client.login(email="f1@example.com", password="pwd")
        for case in [self.case_unfinished, self.case_failed]:
            resp = self.client.post(reverse('generate-advisory', args=[case.id]))
            self.assertRedirects(resp, reverse('case-detail', args=[case.id]))
            self.assertFalse(AdvisoryResult.objects.filter(diagnosis=case).exists())

    @patch("advisory.workflow.retrieve_evidence", return_value=[{"chunk_id": "care", "text": "Inspect leaves."}])
    @patch("advisory.workflow.generate_advisory_payload", return_value=("Healthy visual match; inspect the crop.", ["care"], COMPLETE_RESPONSE))
    def test_healthy_cases_receive_safe_advisory(self, generate, retrieve):
        self.client.login(email="f1@example.com", password="pwd")
        for case in [self.case_healthy_tom]:
            resp = self.client.post(reverse('generate-advisory', args=[case.id]))
            generate_for_case(case, self.farmer1)
            self.assertRedirects(resp, reverse('case-detail', args=[case.id]))
            self.assertTrue(AdvisoryResult.objects.filter(diagnosis=case).exists())
            self.assertIn("Healthy visual match", case.advisory.content)
            self.assertTrue(case.advisory.is_generated)
        self.assertEqual(retrieve.call_count, 2)

    @patch("advisory.workflow.retrieve_evidence", return_value=[{"chunk_id": "care", "text": "Inspect leaves."}])
    @patch("advisory.workflow.generate_advisory_payload", return_value=("Inspect the crop before pest-specific advice.", ["care"], COMPLETE_RESPONSE))
    def test_spider_mites_receive_safe_advisory(self, generate, retrieve):
        self.client.login(email="f1@example.com", password="pwd")
        for case in [self.case_spider_mite]:
            resp = self.client.post(reverse('generate-advisory', args=[case.id]))
            generate_for_case(case, self.farmer1)
            self.assertRedirects(resp, reverse('case-detail', args=[case.id]))
            self.assertTrue(AdvisoryResult.objects.filter(diagnosis=case).exists())
            self.assertTrue(case.advisory.is_generated)
        self.assertEqual(retrieve.call_count, 2)

    @patch('advisory.workflow.retrieve_evidence')
    def test_missing_gemini_records_retryable_failure(self, mock_retrieve):
        mock_retrieve.return_value = [
            {"title": "Test Title", "publisher": "Test Pub", "url": "https://test", "text": "Test passage.", "chunk_id": "1"}
        ]
        self.client.login(email="f1@example.com", password="pwd")

        with patch.dict(os.environ, clear=True):
            resp = self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
            execute_job(claim_next_job())

        self.assertRedirects(resp, reverse('case-detail', args=[self.case_normal.id]))
        self.assertFalse(AdvisoryResult.objects.filter(diagnosis=self.case_normal).exists())
        self.assertEqual(self.case_normal.advisory_jobs.get().status, AdvisoryGenerationJob.Status.FAILED)

    @patch('advisory.workflow.retrieve_evidence', return_value=None)
    def test_chroma_failure_does_not_save_advisory(self, mock_retrieve):
        self.client.login(email="f1@example.com", password="pwd")
        response = self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
        execute_job(claim_next_job())
        self.assertRedirects(response, reverse('case-detail', args=[self.case_normal.id]))
        self.assertFalse(AdvisoryResult.objects.filter(diagnosis=self.case_normal).exists())

    @patch('advisory.workflow.retrieve_evidence')
    def test_duplicate_generation_context_reuses_job(self, mock_retrieve):
        mock_retrieve.return_value = [
            {"title": "Test", "publisher": "Extension", "url": "https://test",
             "text": "Evidence", "chunk_id": "1"}
        ]
        self.client.login(email="f1@example.com", password="pwd")
        with patch.dict(os.environ, clear=True):
            self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
            self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
        self.assertEqual(AdvisoryGenerationJob.objects.filter(diagnosis=self.case_normal).count(), 1)
        self.assertEqual(AdvisoryVersion.objects.filter(diagnosis=self.case_normal).count(), 1)

    @patch('advisory.workflow.retrieve_evidence')
    @patch('advisory.services.genai.Client')
    def test_successful_gemini_generation(self, mock_genai, mock_retrieve):
        mock_retrieve.return_value = [
            {"title": "Test Title", "publisher": "Test Pub", "url": "https://test", "text": "Test passage.", "chunk_id": "1"}
        ]
        mock_client = MagicMock()
        mock_genai.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = json.dumps({**COMPLETE_RESPONSE, "citations": ["1"]})
        mock_client.models.generate_content.return_value = mock_response

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            self.client.login(email="f1@example.com", password="pwd")
            resp = self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
            execute_job(claim_next_job())

        advisory = AdvisoryResult.objects.get(diagnosis=self.case_normal)
        self.assertTrue(advisory.is_generated)
        self.assertIn("Gen exp", advisory.content)

    @patch('advisory.workflow.retrieve_evidence')
    @patch('advisory.services.genai.Client')
    def test_fabricated_citations_record_retryable_failure(self, mock_genai, mock_retrieve):
        mock_retrieve.return_value = [
            {"title": "Test Title", "publisher": "Test Pub", "url": "https://test", "text": "Test passage.", "chunk_id": "1"}
        ]
        mock_client = MagicMock()
        mock_genai.return_value = mock_client
        mock_response = MagicMock()
        # Invalid citation ID '99'
        mock_response.text = json.dumps({**COMPLETE_RESPONSE, "citations": ["99"]})
        mock_client.models.generate_content.return_value = mock_response

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            self.client.login(email="f1@example.com", password="pwd")
            resp = self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
            execute_job(claim_next_job())

        self.assertFalse(AdvisoryResult.objects.filter(diagnosis=self.case_normal).exists())
        self.assertEqual(self.case_normal.advisory_jobs.get().status, AdvisoryGenerationJob.Status.FAILED)

    def test_duplicate_requests_redirect(self):
        AdvisoryResult.objects.create(diagnosis=self.case_normal, is_generated=False, content="Existing")
        self.client.login(email="f1@example.com", password="pwd")
        resp = self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
        self.assertRedirects(resp, reverse('case-detail', args=[self.case_normal.id]))

    def test_eligible_case_page_posts_automatic_advisory_once(self):
        self.client.login(email="f1@example.com", password="pwd")
        response = self.client.get(reverse("case-detail", args=[self.case_normal.id]))
        self.assertContains(response, 'id="case-advisory-form"')
        self.assertContains(response, reverse("advisory-status", args=[self.case_normal.id]))
        self.assertNotContains(response, "document.write")

    def test_healthy_case_page_has_automatic_safety_advisory(self):
        self.client.login(email="f1@example.com", password="pwd")
        response = self.client.get(reverse("case-detail", args=[self.case_healthy_tom.id]))
        self.assertContains(response, reverse("advisory-status", args=[self.case_healthy_tom.id]))

    @patch('weather.services.get_weather_by_coords', return_value=None)
    def test_recent_healthy_and_uncertain_cases_still_capture_weather_first(self, weather):
        from django.utils import timezone
        for case in (self.case_healthy_tom, self.case_low_conf):
            case.completed_at = timezone.now()
            case.location = "Nakuru"
            case.growing_location_snapshot = {'version':1, 'name':'Nakuru', 'country':'KE',
                'point':{'lat':-.28,'lon':36.06,'name':'Nakuru','precision':'administrative','coordinate_source':'administrative_area'}}
            case.save(update_fields=["completed_at", "location", "growing_location_snapshot"])
        self.client.login(email="f1@example.com", password="pwd")
        for case in (self.case_healthy_tom, self.case_low_conf):
            response = self.client.get(reverse("case-detail", args=[case.id]))
            self.assertContains(response, 'id="case-weather"')
            self.assertContains(response, 'data-weather-refresh')
            self.assertContains(response, reverse("advisory-status", args=[case.id]))

    def test_context_history_is_farmer_scoped_and_weather_is_optional(self):
        other = User.objects.create_user(email="other@example.com", password="pwd", role="farmer")
        DiagnosisCase.objects.create(
            farmer=other, crop="tomato", image="cases/other.jpg", status="completed",
            predicted_class="Tomato_Other_farmer_only", model_confidence=0.9,
        )
        context = build_case_context(self.farmer1, self.case_normal)
        self.assertTrue(context["missing"]["weather"])
        self.assertNotIn("Tomato_Other_farmer_only", [item["predicted_class"] for item in context["history"]])

    def test_late_weather_is_not_historical_diagnosis_weather(self):
        from weather.coordinates import save_coordinates
        save_coordinates(self.farmer1, 1, 2, 'map_confirmed', 'farm')
        from datetime import timedelta
        from django.utils import timezone
        from weather.models import WeatherContext
        self.case_normal.completed_at = timezone.now() - timedelta(days=2)
        self.case_normal.save(update_fields=["completed_at"])
        WeatherContext.objects.create(
            diagnosis=self.case_normal, location_name="Plot", location_source="explicit",
            latitude=1, longitude=2, provider="Open-Meteo", observed_at=timezone.now(),
            temperature=20, humidity=80, precipitation=3, wind_speed=5, condition="Rain",
        )
        context = build_case_context(self.farmer1, self.case_normal)
        self.assertEqual(context["weather"]["timing"], "later_observation")
        self.assertFalse(context["weather"]["is_historical_context"])
        query_parts = retrieval_query_texts(context)
        self.assertIn("not diagnosis-time", " ".join(query_parts))
        with patch("advisory.services.get_chroma_collection") as collection:
            collection.return_value.query.return_value = {
                "documents": [[]], "metadatas": [[]], "ids": [[]],
            }
            retrieve_evidence("tomato", self.case_normal.predicted_class, query_parts)
        query = collection.return_value.query.call_args.kwargs["query_texts"][0]
        self.assertLessEqual(len(query), 200)
        for value in ("Tomato_Early_blight", "Rain", "20C", "RH 80%", "rain 3mm"):
            self.assertIn(value, query)

    @patch('advisory.services.genai.Client')
    def test_unsupported_chemical_claim_is_rejected(self, mock_genai):
        response = MagicMock()
        response.text = json.dumps({
            **COMPLETE_RESPONSE, "treatment_considerations": "Apply a fungicide spray.",
            "citations": ["chunk-1"],
        })
        mock_genai.return_value.models.generate_content.return_value = response
        evidence = [{"chunk_id": "chunk-1", "title": "Source", "publisher": "Extension",
                     "url": "https://example.test", "text": "Use clean seed and rotate crops."}]
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            content, citations = generate_advisory("tomato", "Tomato_Bacterial_spot", evidence)
        self.assertIsNone(content)
        self.assertIsNone(citations)

    @patch('advisory.services.genai.Client')
    def test_evidence_grounded_fungicide_term_is_allowed(self, mock_genai):
        response = MagicMock()
        response.text = json.dumps({
            **COMPLETE_RESPONSE,
            "treatment_considerations": "A fungicide may protect healthy tissue; verify the local label.",
            "citations": ["chunk-1"],
        })
        mock_genai.return_value.models.generate_content.return_value = response
        evidence = [{"chunk_id": "chunk-1", "title": "Source", "publisher": "Extension",
                     "url": "https://example.test", "text": "A fungicide may protect healthy tissue."}]
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            content, citations = generate_advisory("maize", "Gray leaf spot", evidence)
        self.assertIn("fungicide", content)
        self.assertEqual(citations, ["chunk-1"])

    @patch('advisory.services.genai.Client')
    def test_generic_fungicide_evidence_cannot_bypass_operational_safety(self, mock_genai):
        evidence = [{
            "chunk_id": "chunk-1", "title": "Source", "publisher": "Extension",
            "url": "https://example.test", "text": "A fungicide may protect healthy tissue.",
        }]
        unsafe_claims = [
            "Apply BrandShield fungicide every 7 days.",
            "Apply BrandShield every 7 days.",
            "Apply azoxystrobin every 7 days.",
            "Use a fungicide containing copper hydroxide.",
            "Mix fungicide at 20 ml per litre.",
            "Use a 2% fungicide concentration weekly.",
        ]
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            for claim in unsafe_claims:
                response = MagicMock()
                response.text = json.dumps({
                    **COMPLETE_RESPONSE, "treatment_considerations": claim,
                    "citations": ["chunk-1"],
                })
                mock_genai.return_value.models.generate_content.return_value = response
                content, citations = generate_advisory("tomato", "Tomato_Bacterial_spot", evidence)
                self.assertIsNone(content, claim)
                self.assertIsNone(citations, claim)

    def test_new_interface_translation_is_compiled(self):
        from django.utils.translation import activate, deactivate, gettext
        message = "Grounded guidance retrieval starts automatically. Use the button below to retry if retrieval does not complete."
        try:
            activate("sw")
            self.assertIn("kiotomatiki", gettext(message))
            activate("am")
            self.assertIn("በራስ-ሰር", gettext(message))
        finally:
            deactivate()

    def test_context_rejects_another_farmer(self):
        other = User.objects.create_user(email="context-other@example.com", password="pwd", role="farmer")
        with self.assertRaises(PermissionDenied):
            build_case_context(other, self.case_normal)

    def test_retrieval_query_includes_symptoms_and_weather_when_available(self):
        from weather.coordinates import save_coordinates
        save_coordinates(self.farmer1, 1, 2, 'map_confirmed', 'farm')
        self.case_normal.symptoms = "Dark concentric spots"
        self.case_normal.save(update_fields=["symptoms"])
        from weather.models import WeatherContext
        from django.utils import timezone
        WeatherContext.objects.create(
            diagnosis=self.case_normal, location_name="Plot", location_source="explicit",
            latitude=1, longitude=2, provider="Open-Meteo", observed_at=timezone.now(),
            temperature=20, humidity=80, precipitation=3, wind_speed=5, condition="Rain",
        )
        query = " ".join(retrieval_query_texts(build_case_context(self.farmer1, self.case_normal)))
        self.assertIn("Dark concentric spots", query)
        self.assertIn("Rain", query)

        context = build_case_context(self.farmer1, self.case_normal)
        self.assertNotIn("farmer_id", context)
        self.assertNotIn("case_id", context)
        self.assertEqual(context["weather"]["provider"], "Open-Meteo")
        self.assertEqual(context["weather"]["location_source"], "explicit")
        self.assertIn("observed_at", context["weather"])

    @override_settings(RAG_EDUCATIONAL_PROTOTYPE_MODE=False)
    @patch("advisory.services.get_chroma_collection")
    def test_retrieval_keeps_crop_and_condition_filters(self, mock_collection):
        mock_collection.return_value.query.return_value = {
            "documents": [[]], "metadatas": [[]], "ids": [[]],
        }
        retrieve_evidence(
            "tomato",
            "Tomato_Early_blight",
            query_texts=["Dark spots", "Rain"],
        )
        where = mock_collection.return_value.query.call_args.kwargs["where"]
        self.assertEqual(where, {
            "$and": [
                {"crop": {"$eq": "tomato"}},
                {"condition": {"$eq": "Tomato_Early_blight"}},
            ]
        })

    @patch("advisory.services.get_chroma_collection")
    def test_long_symptoms_cannot_remove_weather_from_chroma_query(self, mock_collection):
        mock_collection.return_value.query.return_value = {
            "documents": [[]], "metadatas": [[]], "ids": [[]],
        }
        context = {
            "crop": "tomato",
            "predicted_class": "Tomato_Early_blight",
            "symptoms": "x" * 1000,
            "weather": {
                "condition": "Heavy rain",
                "temperature": 19,
                "humidity": 95,
                "precipitation": 12,
            },
        }
        retrieve_evidence(
            "tomato",
            "Tomato_Early_blight",
            query_texts=retrieval_query_texts(context),
        )
        query = mock_collection.return_value.query.call_args.kwargs["query_texts"][0]
        self.assertLessEqual(len(query), 200)
        self.assertIn("Weather:", query)
        self.assertIn("Heavy rain", query)
        self.assertIn("19C", query)
        self.assertIn("RH 95%", query)
        self.assertIn("rain 12mm", query)
        self.assertLessEqual(len(query), 200)
        self.assertIn("Heavy rain", query)

    @patch('advisory.workflow.retrieve_evidence')
    @patch('advisory.services.genai.Client')
    def test_generated_citations_saved_evidence(self, mock_genai, mock_retrieve):
        mock_retrieve.return_value = [
            {"title": "Test Title", "publisher": "Test Pub", "url": "https://test", "text": "Test passage.", "chunk_id": "1", "source_id": "src1"}
        ]
        mock_client = MagicMock()
        mock_genai.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = json.dumps({**COMPLETE_RESPONSE, "citations": ["1"]})
        mock_client.models.generate_content.return_value = mock_response

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            self.client.login(email="f1@example.com", password="pwd")
            self.client.post(reverse('generate-advisory', args=[self.case_normal.id]))
            execute_job(claim_next_job())

        advisory = AdvisoryResult.objects.get(diagnosis=self.case_normal)
        self.assertTrue(advisory.is_generated)
        # Check that retrieved_sources contains the exact cited chunk
        self.assertEqual(len(advisory.retrieved_sources), 1)
        self.assertEqual(advisory.retrieved_sources[0]['chunk_id'], "1")

import tempfile
import shutil
from pathlib import Path
from django.core.management import call_command
from advisory.management.commands.ingest_knowledge import Command

class IngestionTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_all_supported_disease_documents_match_model_metadata(self):
        from django.conf import settings
        expected = {
            "tomato": {
                "Tomato_Bacterial_spot", "Tomato_Early_blight", "Tomato_Late_blight",
                "Tomato_Leaf_Mold", "Tomato_Septoria_leaf_spot", "Tomato__Target_Spot",
                "Tomato__Tomato_YellowLeaf__Curl_Virus", "Tomato__Tomato_mosaic_virus",
            },
            "potato": {"Potato___Early_blight", "Potato___Late_blight"},
            "maize": {
                "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
                "Corn_(maize)___Common_rust_", "Corn_(maize)___Northern_Leaf_Blight",
            },
        }
        found = {crop: set() for crop in expected}
        for path in (Path(settings.BASE_DIR) / "advisory" / "sources").glob("*.md"):
            metadata, body = parse_frontmatter(path.read_text(encoding="utf-8"))
            self.assertTrue(body, path.name)
            self.assertTrue(metadata["url"].startswith("https://"), path.name)
            if metadata["crop"] in found:
                found[metadata["crop"]].add(metadata["condition"])
        self.assertEqual(found, expected)

    @patch("advisory.knowledge.index_document_version", return_value=True)
    def test_ingestion_indexes_only_governed_eligible_versions(self, index):
        from advisory.models import KnowledgeDocument, KnowledgeDocumentVersion

        document = KnowledgeDocument.objects.create(
            title="Approved", publisher="P1", crops=["tomato"],
            diseases=["Tomato_Early_blight"],
        )
        eligible = KnowledgeDocumentVersion.objects.create(
            document=document, version=1, extracted_text="Body content",
            extraction_status="succeeded", lifecycle_status="approved",
            verification_status="verified", expert_review_status="reviewed", is_active=True,
        )
        KnowledgeDocumentVersion.objects.create(
            document=document, version=2, extracted_text="Unverified content",
            extraction_status="succeeded",
        )
        call_command("ingest_knowledge", verbosity=0)
        index.assert_called_once_with(eligible)
