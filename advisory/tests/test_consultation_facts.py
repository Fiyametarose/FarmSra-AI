"""Private consultation facts come from authorized SQL, independent of Gemini."""
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from advisory import chat
from advisory.chat_context import build_chat_context
from advisory.models import AIChatMessage
from expert_reviews.models import ExpertReferral, ExpertMessage, ExpertReview
from . import test_chat_reliability as fixtures


class ConsultationFactTests(TestCase):
    setUp = fixtures.ChatReliabilityTests.setUp
    ask = fixtures.ChatReliabilityTests.ask
    answer = fixtures.ChatReliabilityTests.answer

    def referral(self,state='assigned',case=None):
        self.expert.first_name = 'Selamawit'
        self.expert.last_name = 'Bekele'
        self.expert.save()
        return ExpertReferral.objects.create(diagnosis=case or self.case,
            assigned_expert=None if state=='requested' else self.expert,state=state)

    def test_latest_expert_reply_without_review_bypasses_all_providers(self):
        referral = self.referral()
        older = ExpertMessage.objects.create(referral=referral,sender=self.expert,body='Older expert observations')
        ExpertMessage.objects.filter(pk=older.pk).update(created_at=timezone.now()-timedelta(days=1))
        latest = ExpertMessage.objects.create(referral=referral,sender=self.expert,body='Record lesion margins and distribution.')
        ExpertMessage.objects.create(referral=referral,sender=self.farmer,body='Farmer text must not become the expert reply.')
        questions = ('What did the expert reply?','What did Selamawit say?',
                     'Show me the latest expert response.','What advice did my expert give?',
                     'What was the latest expert message?')
        with patch.object(chat,'retrieve_evidence',side_effect=AssertionError('private facts must not use RAG')) as retrieve,patch.object(chat,'generate_chat_answer',side_effect=RuntimeError('HTTP 503')) as generate:
            for question in questions:
                self.assertEqual(self.ask(question,self.case).status_code,200)
                answer = self.answer()
                self.assertIn(latest.body,answer.content)
                self.assertIn('Selamawit Bekele',answer.content)
                self.assertIn('No formal expert review has been submitted',answer.content)
                self.assertNotIn(older.body,answer.content)
                self.assertNotIn('Farmer text must',answer.content)
                self.assertEqual(answer.sources,[])
            retrieve.assert_not_called()
            generate.assert_not_called()

    def test_review_without_messages_and_both_records_are_distinct(self):
        referral = self.referral('reviewed')
        ExpertReview.objects.create(referral=referral,expert=self.expert,outcome='inconclusive',
                                   findings='Formal finding stored in SQL',next_steps='Inspect in the field')
        self.ask('Has the expert submitted a formal review?',self.case)
        self.assertIn('Formal finding stored in SQL',self.answer().content)
        self.ask('What did the expert reply?',self.case)
        self.assertIn('No accessible expert reply',self.answer().content)
        message = ExpertMessage.objects.create(referral=referral,sender=self.expert,body='A separate consultation reply')
        self.ask('What did the expert reply?',self.case)
        self.assertIn(message.body,self.answer().content)
        self.assertIn('Formal expert review submitted',self.answer().content)

    def test_pending_revoked_and_missing_consultations_are_distinct(self):
        referral = self.referral('requested')
        self.ask('What is my current consultation status?',self.case)
        self.assertIn('Awaiting assignment',self.answer().content)
        referral.state='revoked';referral.revoked_at=timezone.now();referral.save()
        ExpertMessage.objects.create(referral=referral,sender=self.expert,body='Revoked private reply')
        self.ask('What did the expert reply?',self.case)
        self.assertIn('Consent revoked',self.answer().content)
        self.assertNotIn('Revoked private reply',self.answer().content)
        self.ask('What is my current consultation status?',self.second)
        self.assertIn('Not recorded',self.answer().content)

    def test_six_case_questions_and_language_choices_do_not_need_gemini(self):
        referral = self.referral()
        ExpertMessage.objects.create(referral=referral,sender=self.expert,body='Inspect both leaf surfaces.')
        questions = [('What disease was predicted?','Tomato_Early_blight'),
                     ('What was the confidence?','88%'),('Who is my assigned expert?','Selamawit Bekele'),
                     ('What is my current consultation status?','Expert assigned'),
                     ('Has the expert submitted a formal review?','No accessible expert review')]
        self.client.cookies['django_language']='am'
        with patch.object(chat,'retrieve_evidence') as retrieve,patch.object(chat,'generate_chat_answer') as generate:
            for question,expected in questions:
                self.ask(question,self.case)
                self.assertEqual(self.answer().language,'en')
                self.assertIn(expected,self.answer().content)
            for question,language,expected in [
                ('Mtaalamu alijibu nini?','sw','Jibu la karibuni'),
                ('ባለሙያው ምን መለሰ?','am','የባለሙያ መልስ'),
                ('Reply in Swahili: what did the expert reply?','sw','Jibu la karibuni'),
                ('Answer in Amharic: who is my assigned expert?','am','የተመደበው ባለሙያ')]:
                self.ask(question,self.case)
                self.assertEqual(self.answer().language,language)
                self.assertIn(expected,self.answer().content)
            retrieve.assert_not_called();generate.assert_not_called()

    def test_switching_different_cases_and_unauthorized_access(self):
        referral = self.referral()
        ExpertMessage.objects.create(referral=referral,sender=self.expert,body='Private reply for first diagnosis')
        self.ask('What did the expert reply?',self.case)
        self.assertIn('Private reply for first diagnosis',self.answer().content)
        self.ask('What did the expert reply?',self.second)
        self.assertNotIn('Private reply for first diagnosis',self.answer().content)
        with patch.object(chat,'retrieve_evidence') as retrieve:
            self.ask('What did Selamawit say?',self.second)
            self.assertIn('No accessible expert reply',self.answer().content)
            self.assertNotIn('Private reply for first diagnosis',self.answer().content)
            retrieve.assert_not_called()
        self.assertEqual(build_chat_context(self.farmer,self.second,'en')['expert_messages'],[])
        count=AIChatMessage.objects.count()
        self.assertEqual(self.ask('What did the expert reply?',self.private).status_code,404)
        self.assertEqual(AIChatMessage.objects.count(),count)
