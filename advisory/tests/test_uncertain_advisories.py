import copy
import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from advisory.context import build_case_context
from advisory.models import AdvisoryGenerationJob, AdvisoryResult, AdvisoryVersion
from advisory.services import generate_advisory_payload
from advisory.uncertainty import REQUIRED_SECTIONS, uncertain_context
from advisory.workflow import NOT_APPLICABLE, SAFE_SECTIONS, claim_next_job, enqueue_for_case, execute_job, generate_for_case
from crops.models import Crop, Farm
from diagnoses.models import DiagnosisCase
from users.models import User
from weather.coordinates import save_coordinates
from weather.models import WeatherContext


EVIDENCE = [{
    "chunk_id": "uncertain-crop-guide", "source_id": "crop-inspection",
    "title": "Tomato symptom inspection and prevention", "publisher": "Test Extension",
    "url": "https://example.invalid/crop-inspection",
    "text": (
        "In tomato, early blight associated with Alternaria solani causes concentric rings, "
        "whereas late blight associated with Phytophthora infestans causes irregular water-soaked lesions. "
        "Inspect older and newer leaves and leaf undersides, and photograph the whole plant. "
        "Keep foliage dry, rotate crops, and remove affected debris. Record changes on new leaves "
        "and lesion distribution. If spread continues, consult an agricultural expert with photos, "
        "observations and treatment history before choosing disease-specific treatment."
    ),
}]

TEXT = {
    "en": (
        "The tomato image result is uncertain. Brown rings were reported, so inspect the crop before choosing treatment.",
        "Inspect older and newer leaves for concentric rings, irregular water-soaked lesions and changes underneath leaves.",
        "Alternaria solani and Phytophthora infestans are evidence-supported possibilities, not confirmed causes. Compare concentric rings with irregular water-soaked lesions.",
        "Photograph symptomatic leaves and the whole plant, and keep foliage dry while inspecting.",
        "For tomato, rotate crops and remove affected debris to support prevention.",
        "Record lesion distribution and changes on new leaves. Seek expert review if spread continues.",
        "This uncertain image does not justify disease-specific treatment. Keep observation records and obtain verification before choosing an intervention.",
        "Bring photos, the recorded brown-ring symptoms, affected-leaf distribution and treatment history to an agricultural expert.",
    ),
    "sw": (
        "Matokeo ya picha ya nyanya hayana uhakika. Mkulima ameripoti madoa yenye duara; kagua zao kabla ya kuchagua matibabu.",
        "Kagua majani ya zamani na mapya kuona duara, madoa yasiyo na umbo maalumu yanayoonekana kulowa na mabadiliko chini ya majani.",
        "Alternaria solani na Phytophthora infestans ni uwezekano unaoungwa mkono na ushahidi, si sababu zilizothibitishwa. Linganisha duara na madoa yanayoonekana kulowa.",
        "Piga picha za majani yenye dalili na mmea mzima, na epuka kulowesha majani wakati wa ukaguzi.",
        "Kwa nyanya, badilisha mazao na ondoa mabaki yaliyoathirika ili kusaidia kinga.",
        "Rekodi sehemu zenye madoa na mabadiliko ya majani mapya. Tafuta tathmini ya mtaalamu ikiwa kuenea kunaendelea.",
        "Picha hii isiyo na uhakika haitoshi kuchagua matibabu mahususi ya ugonjwa. Hifadhi maangalizi na pata uthibitisho kabla ya hatua hiyo.",
        "Mpelekee mtaalamu wa kilimo picha, dalili za duara zilizoripotiwa, sehemu za majani yaliyoathirika na historia ya hatua zilizojaribiwa.",
    ),
    "am": (
        "የቲማቲም ምስል ውጤት እርግጠኛ አይደለም። ክብ ቡናማ ነጠብጣቦች ተመዝግበዋል፤ ሕክምና ከመምረጥ በፊት ሰብሉን ይመርምሩ።",
        "የድሮና አዲስ ቅጠሎችን ለክብ ነጠብጣቦች፣ እንደረጠቡ ለሚመስሉ ያልተስተካከሉ ቁስሎች እና ከቅጠል በታች ላሉ ለውጦች ይመርምሩ።",
        "Alternaria solani እና Phytophthora infestans በማስረጃ የተደገፉ እድሎች ናቸው፤ የተረጋገጡ ምክንያቶች አይደሉም። ክብ ነጠብጣቦችን እንደረጠቡ ከሚመስሉ ቁስሎች ጋር ያወዳድሩ።",
        "ምልክት ያለባቸውን ቅጠሎችና ሙሉ ተክሉን ፎቶ ያንሱ፤ በምርመራ ጊዜ ቅጠሎቹን ከመርጠብ ይጠብቁ።",
        "ለቲማቲም መከላከል ሰብል ፈረቃን ይጠቀሙ እና የተጎዱ ቅሪቶችን ያስወግዱ።",
        "የቁስሎቹን ስርጭትና በአዲስ ቅጠሎች ላይ ያሉ ለውጦችን ይመዝግቡ። መስፋፋቱ ከቀጠለ የባለሙያ ግምገማ ይጠይቁ።",
        "ይህ እርግጠኛ ያልሆነ ምስል የተወሰነ የበሽታ ሕክምና ለመምረጥ በቂ አይደለም። ምልከታዎችን ያስቀምጡ እና ከእርምጃው በፊት ማረጋገጫ ያግኙ።",
        "ፎቶዎችን፣ የተመዘገቡ ክብ ነጠብጣቦችን፣ የተጎዱ ቅጠሎችን ስርጭት እና የተሞከሩ እርምጃዎችን ለግብርና ባለሙያ ያቅርቡ።",
    ),
}


def payload(language="en", weather=False):
    result = dict(zip(REQUIRED_SECTIONS, TEXT[language]))
    result["citations"] = [EVIDENCE[0]["chunk_id"]]
    if weather:
        result["weather_context"] = {
            "en": "The saved observation records 21°C and 80% humidity. It is supporting context, not proof of disease.",
            "sw": "Taarifa iliyohifadhiwa ina joto la 21°C na unyevunyevu wa 80%. Ni muktadha, si uthibitisho wa ugonjwa.",
            "am": "የተቀመጠው ምልከታ 21°C ሙቀት እና 80% እርጥበት ያሳያል። ደጋፊ መረጃ እንጂ የበሽታ ማስረጃ አይደለም።",
        }[language]
    return result


class UncertainAdvisoryTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user("uncertain@example.invalid")
        self.other = User.objects.create_user("other-uncertain@example.invalid")
        self.case = DiagnosisCase.objects.create(farmer=self.farmer, crop="tomato",
            status="completed", predicted_class="Tomato_Early_blight", model_confidence=.35,
            symptoms="Brown rings on lower leaves", growing_location_snapshot={"version": 1, "point": None, "name": ""})
        self.client.force_login(self.farmer)

    def weather(self, case=None):
        case = case or self.case
        farm = Farm.objects.create(farmer=self.farmer, name="Registered plot", location="Mekelle")
        save_coordinates(farm, 13.49, 39.47, "map_confirmed", "farm")
        crop = Crop.objects.create(farmer=self.farmer, farm=farm, name="Tomatoes", species="tomato", growing_location_mode="farm")
        case.registered_crop = crop
        case.growing_location_snapshot = {}
        case.save()
        return WeatherContext.objects.create(diagnosis=case, location_name="Mekelle", latitude=13.49,
            longitude=39.47, location_source="registered_farm", location_precision="farm",
            observed_at=timezone.now(), provider="Open-Meteo", temperature=21, humidity=80, precipitation=1)

    def generate(self, language="en", data=None):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), \
             patch("advisory.workflow.retrieve_evidence", return_value=EVIDENCE) as retrieve, \
             patch("advisory.services.genai.Client") as client, \
             patch('weather.services.get_weather_by_coords') as weather:
            saved = WeatherContext.objects.filter(diagnosis=self.case).first()
            from weather.services import current_case_coordinates, weather_matches_point
            if saved and not weather_matches_point(saved, current_case_coordinates(self.case)):
                saved = None
            weather.return_value = (None if saved is None else dict(provider='Open-Meteo',
                timestamp=saved.observed_at.isoformat(), temperature=saved.temperature,
                humidity=saved.humidity, precipitation=saved.precipitation, wind_speed=saved.wind_speed,
                condition='Clear sky', forecast=[]))
            client.return_value.models.generate_content.return_value = SimpleNamespace(
                text=json.dumps(data if data is not None else payload(language)))
            job = generate_for_case(self.case, self.farmer, language)
            return job, retrieve, client

    def test_low_confidence_generates_all_eight_sections_with_optional_weather_in_three_languages(self):
        for has_weather in (False, True):
            if has_weather:
                self.weather()
            for language in ("en", "sw", "am"):
                with self.subTest(weather=has_weather, language=language):
                    # An explicit context change creates a distinct new version.
                    self.case.symptoms += "."
                    self.case.save()
                    job, retrieve, client = self.generate(language, payload(language, has_weather))
                    self.assertEqual(job.status, "succeeded")
                    version = job.advisory_version
                    self.assertTrue(version.is_generated)
                    self.assertEqual(version.language, language)
                    for field in REQUIRED_SECTIONS:
                        self.assertEqual(version.sections[field], payload(language)[field])
                        self.assertNotIn(NOT_APPLICABLE[language], version.sections[field])
                    self.assertEqual("weather_context" in version.sections, has_weather)
                    self.assertIsNone(retrieve.call_args.args[1])
                    self.assertIn("Brown rings", " ".join(retrieve.call_args_list[0].kwargs["query_texts"]))
                    self.assertIn("prevention", " ".join(retrieve.call_args_list[1].kwargs["query_texts"]))
                    prompt = client.return_value.models.generate_content.call_args.kwargs["contents"]
                    self.assertIn("UNCERTAIN IMAGE RESULT", prompt)
                    self.assertIn("do not invent runner-up", prompt)
                    self.assertEqual(version.source_references[0]["chunk_id"], EVIDENCE[0]["chunk_id"])
        self.case.refresh_from_db()
        self.assertEqual(self.case.model_confidence, .35)
        self.assertEqual(self.case.predicted_class, "Tomato_Early_blight")
        self.assertTrue(self.case.is_uncertain)

    def test_only_available_prediction_probability_is_used(self):
        job = enqueue_for_case(self.case, self.farmer)
        context = job.advisory_version.context_snapshot
        self.assertEqual(context["confidence_threshold"], settings.DIAGNOSIS_CONFIDENCE_THRESHOLD)
        self.assertEqual(context["available_prediction_probabilities"], [{"class": self.case.predicted_class, "probability": .35}])
        self.assertFalse(context["full_probability_distribution_available"])
        self.assertEqual(context["advisory_policy"], "evidence-guidance-v2")
        self.assertEqual(enqueue_for_case(self.case, self.farmer).pk, job.pk)

    def test_missing_probability_and_symptoms_are_explicit(self):
        self.case.model_confidence = None
        self.case.symptoms = ""
        self.case.save()
        context = enqueue_for_case(self.case, self.farmer).advisory_version.context_snapshot
        self.assertEqual(context["available_prediction_probabilities"], [])
        self.assertEqual(context["symptoms"], "")

    def test_negated_confirmation_is_not_rejected(self):
        for language, summary in (
            ("en", "This is not a confirmed diagnosis. The tomato image result is uncertain."),
            ("en", "Avoid disease-specific intervention until the diagnosis is confirmed. This image result is uncertain."),
            ("sw", "Hii haimaanishi kuwa ugonjwa umethibitishwa. Matokeo haya hayana uhakika."),
            ("am", "በሽታው ተረጋግጧል ማለት አይደለም። ውጤቱ እርግጠኛ አይደለም።"),
        ):
            self.case.symptoms += "."
            self.case.save()
            data = payload(language)
            data["diagnosis_summary"] = summary
            job, _, _ = self.generate(language, data)
            self.assertEqual(job.status, "succeeded")

    def test_bounded_repair_can_replace_an_unsupported_cause_without_weakening_validation(self):
        unsupported = payload()
        unsupported["possible_causes"] = "Fusarium oxysporum is the cause."
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), patch("advisory.workflow.retrieve_evidence", return_value=EVIDENCE), patch("advisory.services.genai.Client") as client:
            client.return_value.models.generate_content.side_effect = [
                SimpleNamespace(text=json.dumps(unsupported)), SimpleNamespace(text=json.dumps(payload()))]
            job = generate_for_case(self.case, self.farmer)
            self.assertEqual(job.status, "succeeded")
            self.assertEqual(client.return_value.models.generate_content.call_count, 2)
            self.assertNotIn("Fusarium", job.advisory_version.content)

    def test_high_confidence_still_uses_condition_specific_retrieval(self):
        self.case.model_confidence = .95
        self.case.save()
        data = payload(weather=True)
        data["diagnosis_summary"] = "The image matches early blight, but an image assessment is not confirmation."
        job, retrieve, client = self.generate(data=data)
        self.assertEqual(job.status, "succeeded")
        self.assertEqual(retrieve.call_args.args[1], self.case.predicted_class)
        self.assertNotIn("UNCERTAIN IMAGE RESULT", client.return_value.models.generate_content.call_args.kwargs["contents"])
        self.assertEqual(job.advisory_version.context_snapshot["advisory_mode"], "disease")
        self.assertNotIn("weather_context", job.advisory_version.sections)

    def test_healthy_predictions_preserve_safe_handling_with_and_without_location(self):
        self.case.predicted_class = "Tomato_healthy"
        self.case.model_confidence = .98
        self.case.save()
        for with_location in (False, True):
            if with_location:
                self.weather()
            for language in ("en", "sw", "am"):
                data = payload(language, with_location)
                data["diagnosis_summary"] = {
                    "en": "The image has a healthy visual match, not a confirmed field diagnosis.",
                    "sw": "Picha inafanana na zao lenye afya; si uthibitisho wa hali ya shambani.",
                    "am": "ምስሉ ጤናማ ሰብልን ይመስላል፤ ይህ የመስክ ምርመራ አይደለም።",
                }[language]
                job, retrieve, _ = self.generate(language, data)
                self.assertEqual(retrieve.call_count, 2)
                self.assertIsNone(retrieve.call_args.args[1])
                self.assertEqual(job.status, "succeeded")
                self.assertTrue(job.advisory_version.is_generated)

    def test_empty_or_failed_retrieval_does_not_create_placeholder_advisory(self):
        for evidence in (None, []):
            with patch("advisory.workflow.retrieve_evidence", return_value=evidence), patch("advisory.workflow.generate_advisory_payload") as generate:
                job = generate_for_case(self.case, self.farmer)
            self.assertEqual(job.status, "failed")
            self.assertEqual(job.error_code, "evidence_unavailable")
            self.assertFalse(job.advisory_version.content)
            self.assertFalse(AdvisoryResult.objects.filter(diagnosis=self.case).exists())
            generate.assert_not_called()

    def test_missing_gemini_does_not_invent_guidance(self):
        with patch.dict(os.environ, {}, clear=True), patch("advisory.workflow.retrieve_evidence", return_value=EVIDENCE):
            job = generate_for_case(self.case, self.farmer)
        self.assertEqual(job.status, "failed")
        self.assertFalse(job.advisory_version.sections)

    def test_generated_placeholder_and_repeated_filler_are_rejected(self):
        for language in ("en", "sw", "am"):
            for replacement in (NOT_APPLICABLE[language], payload(language)["symptoms_to_inspect"]):
                self.case.symptoms += "."
                self.case.save()
                data = payload(language)
                data["prevention"] = replacement
                job, _, _ = self.generate(language, data)
                self.assertEqual(job.status, "failed")
                self.assertEqual(job.error_code, "generation_unavailable")

    def test_unknown_citations_and_unsupported_alternative_causes_are_rejected(self):
        for field, value in (("citations", ["invented"]), ("possible_causes", "Fusarium oxysporum is the cause.")):
            self.case.symptoms += "."
            self.case.save()
            data = payload()
            data[field] = value
            job, _, _ = self.generate(data=data)
            self.assertEqual(job.status, "failed")

    def test_confirmed_diagnosis_and_operational_treatment_are_rejected_in_three_languages(self):
        for language, confirmed, treatment in (
            ("en", "The diagnosis is confirmed.", "Apply pesticide product every week."),
            ("sw", "Ugonjwa huu umethibitishwa.", "Nyunyiza dawa ya kuua wadudu, 5 ml kwa lita."),
            ("am", "በሽታው ተረጋግጧል።", "5 ግራም ፀረ ፈንገስ ይርጩ።"),
        ):
            for field, value in (("diagnosis_summary", confirmed), ("treatment_considerations", treatment)):
                self.case.symptoms += "."
                self.case.save()
                data = payload(language)
                data[field] = value
                job, _, _ = self.generate(language, data)
                self.assertEqual(job.status, "failed")

    def test_absent_or_mismatched_weather_cannot_become_case_weather(self):
        data = payload()
        data["weather_context"] = "Invented Nairobi weather: 999 degrees and 99 mm."
        job, _, _ = self.generate(data=data)
        self.assertNotIn("weather_context", job.advisory_version.sections)
        self.assertNotIn("Nairobi", job.advisory_version.content)
        weather = self.weather()
        weather.latitude = 1
        weather.save()
        self.case.symptoms += "."
        self.case.save()
        job, _, _ = self.generate(data=data)
        self.assertIsNone(job.advisory_version.context_snapshot["weather"])
        self.assertTrue(job.advisory_version.context_snapshot["weather_location_mismatch"])
        self.assertNotIn("weather_context", job.advisory_version.sections)

    def test_historical_advisory_is_preserved_and_upgrade_is_explicit(self):
        old = AdvisoryVersion.objects.create(diagnosis=self.case, version=1, language="en", status="succeeded",
            context_snapshot={"is_uncertain": True}, is_generated=False, content="Historical original text",
            sections={key: SAFE_SECTIONS["en"]["uncertain"].get(key, NOT_APPLICABLE["en"])
                      for key in REQUIRED_SECTIONS})
        saved = copy.deepcopy(old.sections)
        for route in ("case-detail", "case-guidance"):
            response = self.client.get(reverse(route, args=[self.case.pk]))
            self.assertContains(response, "earlier advisory was incomplete")
            self.assertContains(response, "guidance is being prepared")
            self.assertNotContains(response, NOT_APPLICABLE["en"])
        self.client.post(reverse("generate-advisory", args=[self.case.pk]))
        queued = AdvisoryGenerationJob.objects.get()
        self.assertEqual(queued.advisory_version.version, 2)
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), patch("advisory.workflow.retrieve_evidence", return_value=EVIDENCE), patch("advisory.services.genai.Client") as client:
            client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(payload()))
            execute_job(claim_next_job())
        old.refresh_from_db()
        self.assertEqual(old.sections, saved)
        self.assertEqual(old.content, "Historical original text")
        self.assertFalse(old.is_generated)

    def test_new_guidance_pages_have_uncertainty_notice_and_optional_weather_in_all_languages(self):
        for language in ("en", "sw", "am"):
            job, _, _ = self.generate(language)
            self.assertEqual(job.status, "succeeded")
            self.client.cookies["django_language"] = language
            for route in ("case-detail", "case-guidance"):
                response = self.client.get(reverse(route, args=[self.case.pk]))
                self.assertContains(response, TEXT[language][0])
                self.assertContains(response, TEXT[language][6])
                self.assertNotContains(response, NOT_APPLICABLE[language])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("case-guidance", args=[self.case.pk])).status_code, 404)
