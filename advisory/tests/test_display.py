import copy
import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from advisory.models import AdvisoryResult, AdvisoryVersion
from advisory.presentation import clean_advisory_text, text_blocks
from advisory.services import SECTION_LABELS, chemical_claims_are_safe, generate_advisory_payload
from diagnoses.models import DiagnosisCase


CHUNK = "proto:cd068662-89d0-471a-b863-2391e0000000:action:feed1234"
OPAQUE = "tomato_early_blight_opaque_chroma_42"
SOURCE = {"chunk_id": CHUNK, "source_id": "internal-source-42",
          "title": "Hidden Research Title", "publisher": "Hidden Publisher",
          "url": "https://source.example.test/internal-guide", "text": "Record affected leaves.",
          "evidence_tier": "educational_prototype"}
TEXT = {
    "en": ("Inspect the lower leaves.", "Record affected plants.", "Ask an extension expert."),
    "sw": ("Kagua majani ya chini.", "Rekodi mimea iliyoathirika.", "Uliza mtaalamu wa ugani."),
    "am": ("የታችኛውን ቅጠል ይመርምሩ።", "የተጎዱ ተክሎችን ይመዝግቡ።", "የግብርና ባለሙያ ይጠይቁ።"),
}


class PresentationTests(SimpleTestCase):
    def test_identifiers_are_removed_without_erasing_recommendation_numbers(self):
        text = (f"1. Inspect leaves (Source ID: ).\n2. Record observations (Source ID: xxx).\n"
                f"Keep records [{CHUNK}, knowledge:version:hash:0]. {OPAQUE} SRC01\n"
                "(ID ya chanzo: abc) (የምንጭ መለያ: xyz)\nSource ID: unlisted-id\nproto:...")
        clean = clean_advisory_text(text, [OPAQUE, "1"])
        for marker in ("Source ID", "proto:", "knowledge:", OPAQUE, "SRC01", "xxx", "()", "[]", "abc", "xyz", "unlisted-id"):
            self.assertNotIn(marker, clean)
        self.assertIn("1. Inspect leaves.", clean)
        self.assertIn("2. Record observations.", clean)

    def test_paragraphs_lists_and_continuation_lines(self):
        blocks = text_blocks("First paragraph.\nWrapped sentence.\n\nSecond paragraph.\n\n"
                             "1. First action.\n   More detail.\n2) Second action.\n\n- Check leaves.\n- Keep records.")
        self.assertEqual([b['kind'] for b in blocks], ['paragraph', 'paragraph', 'ordered', 'unordered'])
        self.assertEqual(blocks[0]['text'], 'First paragraph. Wrapped sentence.')
        self.assertEqual(blocks[2]['items'], ['First action. More detail.', 'Second action.'])


class AdvisoryPageDisplayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.farmer = get_user_model().objects.create_user('display@example.test', 'password', role='farmer')
        cls.case = DiagnosisCase.objects.create(
            farmer=cls.farmer, crop='tomato', status='completed',
            predicted_class='Tomato_Early_blight', model_confidence=.91,
        )

    def setUp(self):
        self.client.force_login(self.farmer)

    def check_pages(self, version, language):
        snapshot = copy.deepcopy({key: getattr(version, key) for key in ('content', 'sections', 'citations', 'source_references')})
        for name in ('case-detail', 'case-guidance'):
            with self.subTest(language=language, page=name), patch('advisory.services.get_chroma_collection') as chroma:
                response = self.client.get(reverse(name, args=[self.case.pk]), HTTP_ACCEPT_LANGUAGE=language)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                for marker in ('Source ID:', 'proto:', 'knowledge:', OPAQUE, 'internal-source-42',
                               'Hidden Research Title', 'Hidden Publisher', SOURCE['url'],
                               'Retrieved Research Citations & Sources', 'Retrieved Agricultural Citations',
                               'Educational prototype evidence, not professionally verified', '###'):
                    self.assertNotIn(marker, html)
                self.assertContains(response, f'<li>{TEXT[language][1]}</li>', html=True)
                self.assertContains(response, f'<li>{TEXT[language][2]}</li>', html=True)
                self.assertContains(response, '<ol start="1"', count=1 if name == 'case-guidance' else None)
                self.assertContains(response, f'>{TEXT[language][0]}</p>')
                self.assertNotContains(response, '<script>alert(', html=False)
                self.assertContains(response, '&lt;script&gt;alert(')
                self.assertContains(response, f'>{SECTION_LABELS[language]["diagnosis_summary"]}</h3>')
                chroma.assert_not_called()
        version.refresh_from_db()
        self.assertEqual(snapshot, {key: getattr(version, key) for key in snapshot})

    def test_saved_structured_versions_render_cleanly_in_all_languages(self):
        for language, (summary, first, second) in TEXT.items():
            version = AdvisoryVersion.objects.create(
                diagnosis=self.case, version=len(AdvisoryVersion.objects.all()) + 1,
                language=language, status='succeeded', is_generated=True,
                sections={
                    'diagnosis_summary': f'{summary} (Source ID: )\n\n<script>alert("unsafe")</script>',
                    'immediate_actions': f'1. {first} (Source ID: {CHUNK})\n2. {second} [{OPAQUE}]',
                    'sources': 'Hidden Research Title',
                },
                content='Historical raw content must remain untouched.',
                citations=[CHUNK, OPAQUE], source_references=[SOURCE],
            )
            self.check_pages(version, language)

    def test_content_only_saved_versions_render_without_regeneration(self):
        for number, (language, (summary, first, second)) in enumerate(TEXT.items(), start=1):
            labels = SECTION_LABELS[language]
            content = (f'### {labels["diagnosis_summary"]}\n{summary} (Source ID: )\n\n<script>alert("unsafe")</script>\n\n'
                       f'### {labels["immediate_actions"]}\n1. {first} ({CHUNK})\n2. {second} [{OPAQUE}]\n\n'
                       f'### {labels["sources"]}\nHidden Research Title {SOURCE["url"]}\nHidden Publisher')
            version = AdvisoryVersion.objects.create(
                diagnosis=self.case, version=number, language=language, status='succeeded',
                content=content, sections={}, citations=[CHUNK, OPAQUE], source_references=[SOURCE],
            )
            legacy, _ = AdvisoryResult.objects.update_or_create(diagnosis=self.case, defaults={
                'content': content, 'retrieved_sources': [SOURCE],
            })
            self.check_pages(version, language)
            legacy.refresh_from_db()
            self.assertEqual(legacy.content, content)
            self.assertEqual(legacy.retrieved_sources, [SOURCE])
        self.assertFalse(self.case.advisory_jobs.exists())


class AdvisoryGenerationDisplayTests(SimpleTestCase):
    @patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    @patch('advisory.services.genai.Client')
    def test_future_sections_are_clean_but_citations_and_safety_validation_remain(self, client):
        for language, (summary, _, _) in TEXT.items():
            payload = {key: f'{summary} (Source ID: ) (Source ID: {CHUNK})' for key in SECTION_LABELS[language] if key != 'sources'}
            payload['citations'] = [CHUNK]
            client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(payload))
            with patch('advisory.services.chemical_claims_are_safe', wraps=chemical_claims_are_safe) as safety:
                content, citations, sections = generate_advisory_payload('tomato', 'Tomato_Early_blight', [SOURCE], language=language)
            self.assertEqual(citations, [CHUNK])
            self.assertTrue(sections and all(text == summary for text in sections.values()))
            self.assertNotIn(CHUNK, content)
            self.assertNotIn('Source ID:', content)
            self.assertNotIn(SECTION_LABELS[language]['sources'], content)
            safety.assert_called_once()
            self.assertIn('Source ID:', safety.call_args.args[0])  # Safety precedes cleanup.
            prompt = client.return_value.models.generate_content.call_args.kwargs['contents']
            self.assertIn('only in the JSON "citations" array', prompt)

    @patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    @patch('advisory.services.genai.Client')
    def test_unknown_citations_are_still_rejected(self, client):
        payload = {key: 'Inspect leaves.' for key in SECTION_LABELS['en'] if key != 'sources'}
        payload['citations'] = ['invented-source']
        client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(payload))
        self.assertEqual(generate_advisory_payload('tomato', 'Tomato_Early_blight', [SOURCE]), (None, None, None))
