import io
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, SimpleTestCase, override_settings

from advisory.models import KnowledgeDocument, KnowledgeDocumentVersion
from advisory.prototype import import_archive, retrieve_prototype_evidence
from advisory.tests.test_prototype import ARCHIVE, FakeCollection

GUIDES = Path(settings.BASE_DIR) / 'knowledge_assets/expanded_guides/guides'


class LocalizedRankingTests(SimpleTestCase):
    def test_zero_results_does_not_query_chroma(self):
        from advisory.prototype import _ranked_english_chunks
        collection = MagicMock()
        self.assertEqual(_ranked_english_chunks(collection, {}, 'leaves', 0), [])
        collection.query.assert_not_called()

    def test_localized_lookup_failure_keeps_english_ranking(self):
        from advisory.prototype import _ranked_english_chunks
        collection = MagicMock()
        collection.query.return_value = {'ids': [['a']], 'documents': [['English evidence']], 'metadatas': [[{'language': 'en'}]]}
        collection.get.side_effect = RuntimeError('unavailable')
        result = _ranked_english_chunks(collection, {'$and': [{'language': {'$eq': 'en'}}]}, 'majani', 3, 'sw')
        self.assertEqual(result, [('a', 'English evidence', {'language': 'en'})])


class ExpandedGuideTests(TestCase):
    def test_dry_run_and_invalid_translation_write_nothing(self):
        call_command('import_demo_guides', dry_run=True, stdout=io.StringIO())
        self.assertEqual(KnowledgeDocument.objects.count(), 0)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path in GUIDES.glob('*.md'):
                raw = path.read_text(encoding='utf-8')
                if path.name == 'tomato_early_blight_sw.md':
                    raw = raw.replace('condition: Tomato_Early_blight', 'condition: Tomato_Late_blight')
                (root / path.name).write_text(raw, encoding='utf-8')
            with self.assertRaisesMessage(CommandError, 'differ across languages'):
                call_command('import_demo_guides', directory=temp, dry_run=True, stdout=io.StringIO())
        self.assertEqual(KnowledgeDocumentVersion.objects.count(), 0)

    @override_settings(RAG_EDUCATIONAL_PROTOTYPE_MODE=True)
    def test_additive_import_repeat_index_citations_and_multilingual_symptoms(self):
        import_archive(ARCHIVE)
        original = list(KnowledgeDocumentVersion.objects.values_list('pk', 'content_hash', 'prototype_approved'))
        collection = FakeCollection()
        with patch('advisory.prototype.get_prototype_collection', return_value=collection):
            call_command('import_demo_guides', index=True, stdout=io.StringIO())
            self.assertEqual(KnowledgeDocument.objects.count(), 207)
            self.assertEqual(KnowledgeDocumentVersion.objects.count(), 207)
            self.assertEqual(len(collection.items), 1104)
            ids = set(collection.items)
            call_command('import_demo_guides', index=True, stdout=io.StringIO())
            self.assertEqual(set(collection.items), ids)
            self.assertEqual(KnowledgeDocumentVersion.objects.count(), 207)
            for pk, digest, approved in original:
                v = KnowledgeDocumentVersion.objects.get(pk=pk)
                self.assertEqual((v.content_hash, v.prototype_approved), (digest, approved))
            expanded = KnowledgeDocumentVersion.objects.filter(document__source_identity__startswith='farmsra-expanded-demo:')
            for lang in ('en', 'sw', 'am'):
                self.assertEqual(expanded.filter(metadata__language=lang).count(), 46)
            for crop, condition, query in [
                ('tomato', 'Tomato_Early_blight', 'target rings older leaves'),
                ('potato', 'Potato___Late_blight', 'water soaked brown patches'),
                ('maize', 'Corn_(maize)___Northern_Leaf_Blight', 'cigar lesions leaves'),
            ]:
                for lang in ('en', 'sw', 'am'):
                    evidence = retrieve_prototype_evidence(crop, condition, query, language=lang)
                    self.assertTrue(any('symptom' in e['topic_id'] for e in evidence))
                    self.assertTrue(all(e['language'] == lang for e in evidence))
                    self.assertTrue(all(e['references'] and e['url'].startswith('https://') for e in evidence))
                    if lang != 'en':
                        self.assertTrue(all(e['text_en'] for e in evidence))
            for lang, question in [('sw', 'vidonda virefu kama sigara'), ('am', 'ረጅም የሲጋራ ቅርጽ ያላቸው')]:
                evidence = retrieve_prototype_evidence('maize', None, question, language=lang, n_results=5, general_results=0)
                self.assertTrue(any('cigar' in e['topic_id'] for e in evidence))
            self.assertFalse(expanded.filter(is_active=True).exists())
            self.assertFalse(expanded.exclude(verification_status='unverified').exists())
            self.assertTrue(all(v.metadata['claim_ledger'] for v in expanded))
