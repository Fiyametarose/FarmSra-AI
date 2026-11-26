"""One live uncertain-advisory probe using synthetic cases and copies of existing knowledge.

Reads only public knowledge metadata from the configured primary database.
Case records, media, Chroma writes and test data stay in disposable storage.
No source approvals or production indexes are changed. No keys/prompts are logged.
"""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    import django
    django.setup()
    from django.conf import settings
    from django.db import connection
    from django.test import TestCase
    from django.test.utils import get_runner
    from advisory import workflow
    from advisory.models import KnowledgeDocument, KnowledgeDocumentVersion
    from advisory.services import retrieve_evidence, genai
    from diagnoses.models import DiagnosisCase
    from users.models import User

    output = ROOT / ".artifacts/tests/uncertain-advisories/live-integration.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    # Preserve actual source eligibility; do not manufacture approved knowledge.
    documents = list(KnowledgeDocument.objects.values(
        "id", "title", "publisher", "source_url", "original_language", "crops", "diseases"))
    versions = list(KnowledgeDocumentVersion.objects.values(
        "id", "document_id", "version", "approval_scope", "prototype_approved", "metadata",
        "lifecycle_status", "verification_status", "expert_review_status", "is_active",
        "extraction_status", "extracted_text"))
    primary = settings.DATABASES["default"]["NAME"]
    database = "test_farmsra_uncertain_live_" + uuid.uuid4().hex[:8]
    settings.DATABASES["default"]["TEST"]["NAME"] = database
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    result_data = {"real_chroma": False, "real_gemini": False, "gemini_http_requests": 0,
                   "evidence_count": 0, "synthetic_case": True, "source_eligibility_preserved": True}
    with tempfile.TemporaryDirectory(prefix="farmsra-uncertain-live-") as temporary:
        storage = Path(temporary)
        settings.MEDIA_ROOT = storage / "media"
        shutil.copytree(settings.CHROMA_DB_DIR, storage / "chroma")
        settings.CHROMA_DB_DIR = storage / "chroma"
        class LiveCheck(TestCase):
            def test_real_retrieval_and_generation(self):
                self.assertEqual(connection.settings_dict["NAME"], database)
                self.assertNotEqual(connection.settings_dict["NAME"], primary)
                KnowledgeDocument.objects.bulk_create([KnowledgeDocument(**data) for data in documents])
                KnowledgeDocumentVersion.objects.bulk_create([KnowledgeDocumentVersion(**data) for data in versions])
                farmer = User.objects.create_user("live-chat-fixture@example.invalid")
                case = DiagnosisCase.objects.create(farmer=farmer, crop="tomato", status="completed",
                    predicted_class="Tomato_Early_blight", model_confidence=.35,
                    symptoms="Concentric brown rings on lower tomato leaves")
                evidence = retrieve_evidence("tomato", None,
                    query_texts=["tomato concentric brown rings early blight"], n_results=4, language="en")
                result_data["real_chroma"] = True
                result_data["evidence_count"] = len(evidence or [])
                self.assertTrue(evidence, "No eligible evidence returned from the copied real index.")
                real_client = genai.Client
                def observed_client(*args, **kwargs):
                    client = real_client(*args, **kwargs)
                    generate = client.models.generate_content
                    def observed_generation(**parameters):
                        result_data["gemini_http_requests"] += 1
                        response = generate(**parameters)
                        result_data["real_gemini"] = True
                        return response
                    self.enterContext(patch.object(client.models, "generate_content", side_effect=observed_generation))
                    return client
                with patch("advisory.services.genai.Client", side_effect=observed_client):
                    job = workflow.generate_for_case(case, farmer, "en")
                result_data["job_status"] = job.status
                result_data["error_code"] = job.error_code
                result_data["sections"] = list(job.advisory_version.sections)
                result_data["validated_source_count"] = len(job.advisory_version.source_references)
                result_data["uncertainty_preserved"] = case.is_uncertain
                self.assertEqual(job.status, "succeeded", "Live generation did not produce a complete validated advisory.")
                self.assertTrue(job.advisory_version.source_references)
                self.assertEqual(len(job.advisory_version.sections), 8)

        runner = get_runner(settings)(interactive=False, verbosity=1)
        runner.setup_test_environment()
        old = runner.setup_databases(aliases={"default"})
        try:
            result = runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(LiveCheck))
        finally:
            runner.teardown_databases(old)
            runner.teardown_test_environment()
            # Rust-backed Chroma keeps Windows segment files open until stopped.
            # Only stop the system created for this disposable index.
            from chromadb.api.client import SharedSystemClient
            for identifier, system in list(SharedSystemClient._identifier_to_system.items()):
                if identifier == str(settings.CHROMA_DB_DIR):
                    system.stop()
            SharedSystemClient.clear_system_cache()
        result_data.update(failures=len(result.failures), errors=len(result.errors))
        output.write_text(json.dumps(result_data, indent=2), encoding="utf-8")
        print(json.dumps(result_data, indent=2))
        return bool(result.failures or result.errors)


if __name__ == "__main__":
    raise SystemExit(main())
