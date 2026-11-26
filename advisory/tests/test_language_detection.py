import io
import json
import os
import re
import uuid
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from advisory import chat, prototype
from advisory.language import detect_question_language
from advisory.models import AIChatMessage, AIChatSession
from advisory.services import retrieve_evidence
from advisory.tests.test_prototype import ARCHIVE, FakeCollection, empty_production
from diagnoses.models import DiagnosisCase


QUESTIONS = {
    'en': 'Why do my tomato leaves have brown target rings?',
    'sw': 'Kwa nini majani ya nyanya yangu yana madoa ya kahawia?',
    'am': 'የቲማቲም ቅጠሎች ለምን ቡናማ ነጠብጣቦች አሏቸው?',
}
ANSWERS = {
    'en': 'Early blight can cause brown spots with concentric target rings on older tomato leaves.',
    'sw': 'Ukungu wa mapema unaweza kusababisha madoa ya kahawia yenye duara kwenye majani ya chini ya nyanya.',
    'am': 'የቲማቲም ቀደምት ቅጠል በሽታ በታችኛው ቅጠል ላይ ክብ ቡናማ ነጠብጣቦችን ሊያስከትል ይችላል።',
}


class QuestionLanguageTests(SimpleTestCase):
    def test_supported_languages_override_every_website_locale(self):
        for expected, questions in {
            'en': [QUESTIONS['en'], 'How can I prevent potato late blight?', 'My maize leaves have cigar shaped lesions.', 'Hi', 'Thanks'],
            'sw': [QUESTIONS['sw'], 'Nifanye nini sasa?', 'Ninawezaje kuzuia ugonjwa huu?', 'Habari', 'asante', 'madoa'],
            'am': [QUESTIONS['am'], 'ምን ማድረግ አለብኝ?', 'የበቆሎ ቅጠል ላይ ረጅም ቁስሎች አሉ።', 'ሰላም'],
        }.items():
            for question in questions:
                for fallback in ('en', 'sw', 'am'):
                    with self.subTest(question=question, fallback=fallback):
                        self.assertEqual(detect_question_language(question, fallback), expected)

    def test_ambiguous_short_and_balanced_mixed_messages_use_website_language(self):
        for question in ('OK', '???', '123', '', 'Alternaria solani', 'Tomato_Early_blight',
                         'hello habari', 'yellow majani', 'ሰላም hello', 'https://example.test/nyanya'):
            for language in ('en', 'sw', 'am'):
                with self.subTest(question=question, fallback=language):
                    self.assertEqual(detect_question_language(question, language), language)
        self.assertEqual(detect_question_language('OK', 'fr'), 'en')
        self.assertEqual(detect_question_language('OK', 'sw-KE'), 'sw')

    def test_mixed_questions_follow_dominant_language_not_disease_names(self):
        for question, expected in [
            ('How can I treat madoa on my tomato leaves?', 'en'),
            ('Ninawezaje kutibu early blight kwenye nyanya?', 'sw'),
            ('Kwa nini majani yangu yana yellow spots?', 'sw'),
            ('የቲማቲም ቅጠሎች ለምን yellow spots አሏቸው?', 'am'),
        ]:
            self.assertEqual(detect_question_language(question, 'en'), expected)

    def test_wrong_language_and_unsafe_localized_answers_are_rejected(self):
        evidence = [{'chunk_id': 'approved', 'text': ANSWERS['en']}]
        payload = {'answer': ANSWERS['en'], 'answer_en': ANSWERS['en'], 'citations': ['approved']}
        self.assertIsNone(chat.validate_answer(payload, evidence, {}, 'sw'))
        payload['answer'] = 'Changanya gramu 5 kwa lita ya maji.'
        self.assertIsNone(chat.validate_answer(payload, evidence, {}, 'sw'))
        payload.update(answer=ANSWERS['sw'], citations=['invented'])
        self.assertIsNone(chat.validate_answer(payload, evidence, {}, 'sw'))

    def test_symptom_and_treatment_questions_do_not_return_generic_catalogue(self):
        for question in ('What disease causes brown spots?', 'Which diseases cause leaf lesions?', 'What disease is this?',
                         'Ninawezaje kuzuia ugonjwa wa nyanya?', QUESTIONS['sw']):
            self.assertFalse(chat._is_disease_catalog_request(question))
        self.assertTrue(chat._is_disease_catalog_request('List all tomato diseases'))

    def test_greetings_also_follow_the_question_instead_of_the_website(self):
        for question, website, expected in [('Hi', 'am', 'Hello!'), ('Habari', 'en', 'Habari!'), ('ሰላም', 'sw', 'ሰላም!')]:
            kind, content, sources = chat.reply_to_question(None, None, question, website, [], crop='tomato')
            self.assertEqual(kind, 'notice')
            self.assertTrue(content.startswith(expected))
            self.assertEqual(sources, [])


class ChatLanguagePersistenceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.farmer = get_user_model().objects.create_user('language@example.test', 'password', role='farmer')
        cls.case = DiagnosisCase.objects.create(farmer=cls.farmer, crop='tomato', status='completed',
            predicted_class='Tomato_Early_blight', model_confidence=.91)

    def setUp(self):
        self.client.force_login(self.farmer)

    @patch('advisory.views.chat.reply_to_question')
    def test_all_entry_points_switch_languages_and_preserve_original_history(self, reply):
        reply.side_effect = lambda user, case, question, language, history, **kw: ('answer', ANSWERS[language], [{'chunk_id': 'approved'}])
        for route in ('general', 'floating-case', 'case-page'):
            for language, website in [('en', 'sw'), ('sw', 'am'), ('am', 'en')]:
                before = list(AIChatMessage.objects.values('id', 'content', 'language', 'sources'))
                self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = website
                data = {'question': QUESTIONS[language], 'token': uuid.uuid4(), 'language': website}
                if route == 'case-page':
                    url = reverse('case-chat', args=[self.case.pk])
                else:
                    url = reverse('global-chat-send')
                    data.update({'crop': 'tomato'} if route == 'general' else {'case': self.case.pk})
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 302 if route == 'case-page' else 200)
                self.assertEqual(reply.call_args.args[3], language)
                question, answer = list(AIChatMessage.objects.order_by('-id')[:2])[::-1]
                self.assertEqual((question.content, question.language), (QUESTIONS[language], language))
                self.assertEqual((answer.content, answer.language), (ANSWERS[language], language))
                self.assertEqual(list(AIChatMessage.objects.filter(id__in=[m['id'] for m in before]).values('id', 'content', 'language', 'sources')), before)
                self.assertEqual(self.client.cookies[settings.LANGUAGE_COOKIE_NAME].value, website)
        self.assertEqual(AIChatSession.objects.count(), 2)  # Both case UIs share the same history.
        self.farmer.refresh_from_db()
        self.assertEqual(self.farmer.preferred_language, 'en')
        state = self.client.get(reverse('global-chat-state')).json()
        self.assertEqual(sum(len(s['messages']) for s in state['sessions']), 18)

    @patch('advisory.views.chat.reply_to_question', return_value=('notice', 'OK', []))
    def test_ambiguous_messages_fall_back_and_duplicate_tokens_preserve_saved_language(self, reply):
        for language in ('en', 'sw', 'am'):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
            self.client.post(reverse('global-chat-send'), {'question': 'OK', 'crop': 'maize', 'token': uuid.uuid4()})
            self.assertEqual(AIChatMessage.objects.latest('id').language, language)
        token = uuid.uuid4()
        data = {'question': QUESTIONS['sw'], 'case': self.case.pk, 'token': token}
        self.client.post(reverse('global-chat-send'), data)
        count = AIChatMessage.objects.count()
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'am'
        duplicate = self.client.post(reverse('global-chat-send'), data)
        self.assertTrue(duplicate.json()['duplicate'])
        self.assertEqual(AIChatMessage.objects.count(), count)
        self.assertEqual(AIChatMessage.objects.latest('id').language, 'sw')

    @patch('advisory.views.chat.reply_to_question')
    def test_mixed_and_short_messages_use_the_same_rules_in_every_entry_point(self, reply):
        reply.side_effect = lambda user, case, question, language, history, **kw: ('answer', ANSWERS[language], [])
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'am'
        for route in ('general', 'floating-case', 'case-page'):
            for question, expected in [('OK', 'am'), ('hello habari', 'am'),
                    ('How can I treat madoa on my tomato leaves?', 'en'),
                    ('Ninawezaje kutibu early blight kwenye nyanya?', 'sw')]:
                data = {'question': question, 'token': uuid.uuid4()}
                if route == 'case-page':
                    url = reverse('case-chat', args=[self.case.pk])
                else:
                    url = reverse('global-chat-send')
                    data.update({'crop': 'tomato'} if route == 'general' else {'case': self.case.pk})
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 302 if route == 'case-page' else 200)
                self.assertEqual(reply.call_args.args[3], expected)
                self.assertEqual(AIChatMessage.objects.latest('id').language, expected)


@override_settings(RAG_EDUCATIONAL_PROTOTYPE_MODE=True)
class MultilingualAgriculturalAnswerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.farmer = get_user_model().objects.create_user('grounded-language@example.test', 'password', role='farmer')
        cls.case = DiagnosisCase.objects.create(farmer=cls.farmer, crop='tomato', status='completed',
            predicted_class='Tomato_Early_blight', model_confidence=.91)
        prototype.import_archive(ARCHIVE)
        call_command('import_demo_guides', stdout=io.StringIO())

    def test_real_guides_retrieve_and_validate_specific_answers_through_gemini_transport(self):
        collection = FakeCollection()
        with patch('advisory.prototype.get_prototype_collection', return_value=collection):
            prototype.index_all_prototype_versions()
        self.client.force_login(self.farmer)
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'sw'
        prompts = []

        def transport(url, **kwargs):
            from advisory.tests.test_chat import FakeGemini
            prompt = kwargs['json']['contents'][0]['parts'][0]['text']
            if "Rewrite the farmer's question" in prompt:
                return FakeGemini.response('tomato early blight brown concentric target rings lower leaves')
            prompts.append(prompt)
            language = 'am' if 'directly in Amharic' in prompt else ('sw' if 'directly in Swahili' in prompt else 'en')
            source = re.search(r'Source ID: (\S+)', prompt)[1]
            return FakeGemini.response(json.dumps({'answer': ANSWERS[language], 'answer_en': ANSWERS['en'],
                'insufficient_evidence': False, 'citations': [source]}))

        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'}), \
             patch('advisory.chat.requests.post', side_effect=transport), \
             patch('advisory.prototype.get_prototype_collection', return_value=collection), \
             patch('advisory.services.get_chroma_collection', return_value=empty_production()), \
             patch('advisory.chat.retrieve_evidence', wraps=retrieve_evidence) as retrieve:
            for route in ('global-chat-send', 'case-chat'):
                for language, question in QUESTIONS.items():
                    data = {'question': question, 'token': uuid.uuid4()}
                    if route == 'global-chat-send':
                        data['crop'] = 'tomato'
                        url = reverse(route)
                    else:
                        url = reverse(route, args=[self.case.pk])
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 200 if route == 'global-chat-send' else 302)
                    answer = AIChatMessage.objects.latest('id')
                    self.assertEqual((answer.kind, answer.language, answer.content), ('answer', language, ANSWERS[language]))
                    self.assertTrue(answer.sources)
                    self.assertTrue(all(s['chunk_id'] in collection.items for s in answer.sources))
                    self.assertEqual(retrieve.call_args.kwargs['language'], language)
                    self.assertIn('English grounding twin:', prompts[-1])
                    self.assertIn(question, prompts[-1])
                    if language != 'en':
                        self.assertIn(question, ' '.join(retrieve.call_args.kwargs['query_texts']))
        self.assertEqual(AIChatMessage.objects.count(), 12)
        # A language switch changes the next answer, not the earlier stored text.
        self.assertEqual(list(AIChatMessage.objects.filter(role='assistant').values_list('language', flat=True)), ['en', 'sw', 'am'] * 2)
