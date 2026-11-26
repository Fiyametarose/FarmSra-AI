import json
import uuid
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from advisory import chat
from advisory.chat_context import build_chat_context
from advisory.language import conversation_language, detect_question_language
from advisory.models import AdvisoryVersion, AIChatMessage, AIChatSession
from advisory.tests.test_chat import EVIDENCE, ANSWER_EN
from crops.models import Farm, Crop
from diagnoses.models import DiagnosisCase, CaseFollowUp
from expert_reviews.models import ExpertReferral, ExpertReview
from users.models import User
from weather.coordinates import save_coordinates
from weather.models import WeatherContext


class ChatLanguageReliabilityTests(SimpleTestCase):
    def test_transliterated_greeting_uses_conversation_then_interface(self):
        for language in ("en", "sw", "am"):
            self.assertEqual(conversation_language("selam", language), language)
            history = [SimpleNamespace(language=language)]
            self.assertEqual(conversation_language("selam", "en", history), language)

    def test_script_alone_does_not_identify_amharic(self):
        for language in ("en", "sw", "am"):
            self.assertEqual(detect_question_language("እንታይ እዩ", language), language)
            self.assertEqual(detect_question_language("ሰላም ከመይ ኣለኻ", language), language)
        self.assertEqual(detect_question_language("የምርመራ ውጤቴ ምንድን ነው?", "sw"), "am")
        self.assertEqual(detect_question_language("Uhakika wa modeli ni upi?", "am"), "sw")

    def test_display_removes_markdown_and_internal_ids(self):
        value = chat.display_answer("## Result\n**Rotate** crops (Source ID: chunk_secret_1).", [{"chunk_id": "chunk_secret_1"}])
        self.assertNotIn("**", value)
        self.assertNotIn("##", value)
        self.assertNotIn("chunk_secret_1", value)
        self.assertIn("Rotate", value)


class ChatReliabilityTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user("chat-context@example.invalid", password="test-password")
        self.other = User.objects.create_user("private-chat@example.invalid", password="test-password")
        self.expert = User.objects.create_user("chat-expert@example.invalid", role="expert")
        self.farm = Farm.objects.create(farmer=self.farmer, name="Mekelle plot", location="Mekelle, Ethiopia")
        save_coordinates(self.farm, 13.49, 39.47, "map_confirmed", "farm")
        self.crop = Crop.objects.create(farmer=self.farmer, farm=self.farm, name="Tomatoes", species="tomato", growing_location_mode="farm")
        self.case = DiagnosisCase.objects.create(farmer=self.farmer, registered_crop=self.crop,
            crop="tomato", status="completed", predicted_class="Tomato_Early_blight", model_confidence=.88,
            symptoms="Brown lower leaf rings", completed_at=timezone.now())
        self.second = DiagnosisCase.objects.create(farmer=self.farmer, crop="maize", status="completed",
            predicted_class="Corn_Common_rust", model_confidence=.94, symptoms="Different case symptoms")
        self.private = DiagnosisCase.objects.create(farmer=self.other, crop="tomato", status="completed",
            predicted_class="Private_prediction", model_confidence=.98, symptoms="Private symptoms")
        self.client.force_login(self.farmer)
        self.enterContext(patch.object(chat, "MAX_QUESTIONS_PER_CASE", 1000))
        self.enterContext(patch.object(chat, "MAX_QUESTIONS_PER_HOUR", 1000))

    def ask(self, question, case=None, route="global", **extra):
        data = dict(question=question, token=uuid.uuid4())
        if route == "case":
            url = reverse("case-chat", args=[(case or self.case).pk])
        else:
            url = reverse("global-chat-send")
            if case is not None:
                data["case"] = case.pk
        data.update(extra)
        return self.client.post(url, data)

    def answer(self):
        return AIChatMessage.objects.filter(role="assistant").latest("id")

    def test_greeting_matrix_bypasses_external_services(self):
        with patch("advisory.chat.retrieve_evidence") as retrieve, patch("advisory.chat.generate_chat_answer") as generate:
            for route in ("global", "case"):
                for language, greeting in (("en", "Hi"), ("sw", "Habari"), ("am", "ሰላም")):
                    self.client.cookies["django_language"] = "en" if language != "en" else "am"
                    response = self.ask(greeting, route=route)
                    self.assertEqual(response.status_code, 200 if route == "global" else 302)
                    self.assertEqual(self.answer().language, language)
                    self.assertIn({"en": "Hello", "sw": "Habari", "am": "ሰላም"}[language], self.answer().content)
            retrieve.assert_not_called()
            generate.assert_not_called()

    def test_fact_matrix_three_languages_both_routes(self):
        questions = {
            "en": ("What is my diagnosis result?", "What symptoms did I report?", "What is my confidence?"),
            "sw": ("Matokeo ya uchunguzi wangu ni yapi?", "Dalili nilizoripoti ni zipi?", "Uhakika wa modeli ni upi?"),
            "am": ("የምርመራ ውጤቴ ምንድን ነው?", "የተመዘገቡ ምልክቶች ምንድን ናቸው?", "የሞዴሉ እርግጠኝነት ምንድን ነው?"),
        }
        with patch("advisory.chat.retrieve_evidence") as retrieve, patch("advisory.chat._generate") as generate:
            for route in ("global", "case"):
                for language, values in questions.items():
                    for question, expected in zip(values, ("Tomato_Early_blight", self.case.symptoms, "88%")):
                        self.client.cookies["django_language"] = "en" if language != "en" else "sw"
                        self.ask(question, self.case, route)
                        answer = self.answer()
                        self.assertEqual(answer.language, language)
                        self.assertIn(expected, answer.content)
                        self.assertEqual(answer.sources, [])
            retrieve.assert_not_called()
            generate.assert_not_called()

    def test_context_excludes_coordinates_private_accounts_and_other_cases(self):
        data = build_chat_context(self.farmer, self.case, "en")
        text = json.dumps(data)
        self.assertIn("Mekelle plot", text)
        for value in ("latitude", "longitude", "13.49", "39.47", self.farmer.email, "Corn_Common_rust", "Private_prediction"):
            self.assertNotIn(value, text)
        with self.assertRaises(PermissionDenied):
            build_chat_context(self.other, self.case, "en")

    def test_general_context_does_not_choose_or_include_a_case(self):
        context = chat.general_context(self.farmer, "tomato")
        self.assertIsNone(context["predicted_class"])
        self.assertEqual(context["history"], [])
        self.ask("What is my diagnosis result?")
        self.assertIn("Select a diagnosis", self.answer().content)
        self.assertNotIn("Tomato_Early_blight", self.answer().content)

    def test_switching_cases_and_sessions_uses_correct_record(self):
        self.ask("What is my diagnosis result?", self.case)
        self.ask("What is my diagnosis result?", self.second)
        self.assertIn("Corn_Common_rust", self.answer().content)
        self.assertNotIn("Tomato_Early_blight", self.answer().content)
        session = AIChatSession.objects.get(case=self.case)
        self.ask("What symptoms did I report?", session=session.pk)
        self.assertIn(self.case.symptoms, self.answer().content)
        response = self.ask("What is my result?", self.second, session=session.pk)
        self.assertEqual(response.status_code, 400)

    def test_foreign_cases_sessions_and_state_parameters_are_denied(self):
        session = AIChatSession.objects.create(farmer=self.other, case=self.private)
        self.assertEqual(self.ask("What is my result?", self.private).status_code, 404)
        self.assertEqual(self.ask("Hello", session=session.pk).status_code, 404)
        self.assertEqual(self.client.get(reverse("global-chat-state"), {"case": self.private.pk}).status_code, 404)
        self.assertEqual(self.client.get(reverse("global-chat-state"), {"case": "not-a-uuid"}).status_code, 404)
        self.assertFalse(AIChatMessage.objects.exists())

    def test_standalone_case_and_missing_saved_fields_work(self):
        self.second.model_confidence = None
        self.second.symptoms = ""
        self.second.save()
        self.ask("What is my diagnosis result?", self.second)
        self.assertIn("Corn_Common_rust", self.answer().content)
        self.assertIn("Not recorded", self.answer().content)
        self.ask("What is my registered crop?", self.second)
        self.assertIn("maize", self.answer().content)
        self.assertNotIn("Mekelle", self.answer().content)

    def test_advisory_uses_selected_case_language_and_correct_version(self):
        for case, version, language, content in (
            (self.case, 1, "en", "Old English"), (self.case, 2, "sw", "Swahili saved text"),
            (self.case, 3, "en", "Latest English"), (self.second, 1, "en", "Other case guidance"),
        ):
            AdvisoryVersion.objects.create(diagnosis=case, version=version, language=language, status="succeeded", content=content)
        AdvisoryVersion.objects.create(diagnosis=self.case, version=4, language="en", status="running")
        self.ask("What does my saved advisory say?", self.case)
        text = self.answer().content
        self.assertIn("Latest English", text)
        self.assertIn("3 (en)", text)
        self.assertIn("Processing", text)
        self.assertNotIn("Old English", text)
        self.assertNotIn("Other case guidance", text)
        self.client.cookies["django_language"] = "sw"
        self.ask("Mwongozo wangu ni upi?", self.case)
        self.assertIn("Swahili saved text", self.answer().content)

    def test_followups_are_reported_without_reassessment(self):
        CaseFollowUp.objects.create(diagnosis=self.case, observed_at=timezone.now(),
            symptoms="Smaller spots", condition="improving", actions_taken="Removed leaves", request_token=uuid.uuid4())
        before = DiagnosisCase.objects.count()
        self.ask("Show my follow-up history", self.case)
        self.assertIn("Smaller spots", self.answer().content)
        self.assertIn("Removed leaves", self.answer().content)
        self.assertEqual(DiagnosisCase.objects.count(), before)

    def test_only_nonrevoked_expert_assessments_are_reported(self):
        referral = ExpertReferral.objects.create(diagnosis=self.case, state="reviewed", assigned_expert=self.expert)
        ExpertReview.objects.create(referral=referral, expert=self.expert, outcome="alternative",
            findings="Expert observed nutrient stress", next_steps="Request soil analysis")
        self.ask("What did the expert say?", self.case)
        self.assertIn("nutrient stress", self.answer().content)
        self.assertIn("Request soil analysis", self.answer().content)
        referral.state = "revoked"
        referral.save()
        self.ask("What did the expert say?", self.case)
        self.assertNotIn("nutrient stress", self.answer().content)
        self.assertFalse(build_chat_context(self.farmer, self.case, "en")["expert_reviews"])
        # Previously authorized fact replies must not reintroduce revoked data
        # into a later generative prompt through conversation history.
        history = AIChatMessage.objects.all()
        self.assertNotIn("nutrient stress", json.dumps(chat.bounded_history(history)))

    def test_saved_weather_is_dated_and_rejects_other_coordinates(self):
        observed = timezone.now() - timedelta(days=2)
        weather = WeatherContext.objects.create(diagnosis=self.case, location_name="Mekelle",
            latitude=13.49, longitude=39.47, location_source="registered_farm", location_precision="farm",
            provider="Open-Meteo", observed_at=observed, temperature=21, humidity=75, precipitation=0)
        self.ask("What is my saved weather?", self.case)
        from weather.presentation import observation_label
        self.assertIn(observation_label(observed,'UTC','en'), self.answer().content)
        self.assertNotIn(observed.isoformat(), self.answer().content)
        self.assertIn("not live", self.answer().content)
        self.assertIn("0.0 mm", self.answer().content)
        self.assertNotIn("13.49", self.answer().content)
        weather.latitude = 1
        weather.save()
        self.ask("What is my saved weather?", self.case)
        self.assertIn("another location", self.answer().content)
        self.assertNotIn("21.0", self.answer().content)

    def test_mixed_question_reports_facts_and_validated_guidance(self):
        data = dict(answer=ANSWER_EN, answer_en=ANSWER_EN, citations=[EVIDENCE[0]["chunk_id"]], insufficient_evidence=False)
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), patch("advisory.chat.retrieve_evidence", return_value=EVIDENCE), patch("advisory.chat.generate_chat_answer", return_value=data):
            self.ask("What is my diagnosis and what should I do next?", self.case)
        self.assertIn("Tomato_Early_blight", self.answer().content)
        self.assertIn(ANSWER_EN, self.answer().content)
        self.assertTrue(self.answer().sources)

    def test_mixed_failure_keeps_saved_facts_without_fabricating_guidance(self):
        with patch("advisory.chat.retrieve_evidence", return_value=[]):
            self.ask("What is my diagnosis and what should I do next?", self.case)
        self.assertIn("Tomato_Early_blight", self.answer().content)
        self.assertIn("No verified sources", self.answer().content)
        self.assertFalse(self.answer().sources)

    def test_failed_generation_and_unknown_citations_do_not_become_guidance(self):
        for payload in (None, dict(answer=ANSWER_EN, answer_en=ANSWER_EN, citations=["invented"])):
            with patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), patch("advisory.chat.retrieve_evidence", return_value=EVIDENCE), patch("advisory.chat.generate_chat_answer", return_value=payload):
                self.ask("How can I prevent this disease?", self.case)
                self.assertEqual(self.answer().kind, "notice")
                self.assertNotIn(ANSWER_EN, self.answer().content)

    def test_persistence_failure_cleans_attempt_without_erasing_history(self):
        self.ask("Hello", self.case)
        original = list(AIChatMessage.objects.values_list("id", flat=True))
        create = AIChatMessage.objects.create
        def fail_assistant(**kwargs):
            if kwargs.get("role") == "assistant":
                raise DatabaseError("sensitive detail must not appear")
            return create(**kwargs)
        with patch("advisory.views.AIChatMessage.objects.create", side_effect=fail_assistant):
            response = self.ask("What symptoms did I report?", self.case)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("sensitive detail", response.content.decode())
        self.assertEqual(list(AIChatMessage.objects.values_list("id", flat=True)), original)

    def test_retry_token_and_pending_duplicate_do_not_create_messages(self):
        token = uuid.uuid4()
        session = AIChatSession.objects.create(farmer=self.farmer, case=self.case)
        AIChatMessage.objects.create(session=session, role="farmer", kind="question", content="Hello", language="en", client_token=token)
        self.assertEqual(self.ask("Hello", self.case, token=token).status_code, 409)
        self.assertEqual(AIChatMessage.objects.count(), 1)
        AIChatMessage.objects.create(session=session, role="assistant", kind="notice", content="Hello", language="en")
        response = self.ask("Hello", self.case, token=token)
        self.assertTrue(response.json()["duplicate"])
        self.assertEqual(AIChatMessage.objects.count(), 2)

    def test_diagnostics_are_correlated_without_sensitive_contents(self):
        with self.assertLogs("advisory.chat", level="INFO") as logs:
            self.ask("What symptoms did I report?", self.case)
        log = " ".join(logs.output)
        self.assertIn("route=facts", log)
        self.assertRegex(log, r"correlation_id=[0-9a-f]{32}")
        self.assertNotIn(self.case.symptoms, log)
        self.assertNotIn(self.farmer.email, log)

    def test_elliptical_saved_fact_continuation_and_language_switch(self):
        self.ask("What symptoms did I report?", self.case)
        self.ask("What about that?", self.case)
        self.assertIn(self.case.symptoms, self.answer().content)
        self.ask("Habari", self.case)
        self.ask("selam", self.case)
        self.assertEqual(self.answer().language, "sw")
        self.ask("What is my diagnosis result?", self.case)
        self.assertEqual(self.answer().language, "en")

    def test_selected_old_case_is_available_in_widget_state(self):
        for _ in range(31):
            DiagnosisCase.objects.create(farmer=self.farmer, crop="tomato", status="completed")
        response = self.client.get(reverse("global-chat-state"), {"case": self.case.pk})
        self.assertIn(str(self.case.pk), [item["id"] for item in response.json()["cases"]])
        page = self.client.get(reverse("case-chat", args=[self.case.pk]))
        self.assertContains(page, 'data-case="'+str(self.case.pk)+'"')

    def test_saved_context_categories_in_all_languages_and_entry_points(self):
        AdvisoryVersion.objects.create(diagnosis=self.case, version=1, language="en", status="succeeded",
                                      content="Saved advisory content")
        referral = ExpertReferral.objects.create(diagnosis=self.case, state="reviewed", assigned_expert=self.expert)
        ExpertReview.objects.create(referral=referral, expert=self.expert, outcome="agrees",
                                   findings="Saved expert findings", next_steps="Saved expert next steps")
        CaseFollowUp.objects.create(diagnosis=self.case, observed_at=timezone.now(), condition="improving",
                                   symptoms="Saved follow-up symptoms", request_token=uuid.uuid4())
        WeatherContext.objects.create(diagnosis=self.case, location_name="Mekelle", latitude=13.49,
            longitude=39.47, location_source="registered_farm", provider="Open-Meteo",
            observed_at=timezone.now(), temperature=20, humidity=70, precipitation=2)
        questions = {
            "en": ("What does my saved advisory say?", "What did the expert say?",
                   "Show my follow-up history", "What is my saved weather?"),
            "sw": ("Mwongozo wangu ni upi?", "Mtaalamu alisema nini?",
                   "Ufuatiliaji wangu ni upi?", "Hali ya hewa ni ipi?"),
            "am": ("የግብርና ምክር ምንድን ነው?", "ባለሙያው ምን አለ?",
                   "የክትትል ምልከታዎች ምንድን ናቸው?", "የአየር ሁኔታ ምንድን ነው?"),
        }
        for route in ("global", "case"):
            for language, values in questions.items():
                self.client.cookies["django_language"] = language
                for question, expected in zip(values, ("Saved advisory content", "Saved expert findings",
                                                       "Saved follow-up symptoms", "20.0")):
                    self.ask(question, self.case, route)
                    self.assertIn(expected, self.answer().content)
                    self.assertEqual(self.answer().language, language)

    def test_mixed_questions_in_swahili_and_amharic_keep_facts_when_sources_fail(self):
        for language, question in (
                ("sw", "Matokeo ya uchunguzi wangu ni yapi na nifanye nini sasa?"),
                ("am", "የምርመራ ውጤቴ ምንድን ነው እና ምን ማድረግ አለብኝ?")):
            with patch("advisory.chat.retrieve_evidence", return_value=[]):
                self.ask(question, self.case)
            self.assertIn("Tomato_Early_blight", self.answer().content)
            self.assertEqual(self.answer().language, language)
            self.assertEqual(self.answer().kind, "notice")
            self.assertFalse(self.answer().sources)
