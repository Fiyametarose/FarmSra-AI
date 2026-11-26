import copy
import json
import os
from datetime import datetime, timezone as utc_timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation

from advisory.generation_context import generation_context, weather_output_is_consistent
from advisory.models import AdvisoryVersion
from advisory.services import generate_advisory_payload
from advisory.tests.test_uncertain_advisories import EVIDENCE, payload
from advisory.workflow import generate_for_case
from diagnoses.models import DiagnosisCase
from users.models import User
from weather.presentation import case_timezone, observation_label, wind_in_kmh
from weather.services import get_weather_by_coords, case_weather_values, persist_weather_snapshot


class AdvisoryWeatherConsistencyTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user('units@example.test', 'password')
        self.point = {'lat':9.035,'lon':38.705,'name':'Addis Ketema','precision':'administrative','coordinate_source':'administrative_area'}
        self.case = DiagnosisCase.objects.create(farmer=self.owner,crop='tomato',image='cases/units.jpg',status='completed',
            predicted_class='Tomato_Early_blight',model_confidence=.6627026200294495,completed_at=timezone.now(),
            location='Woreda 1, Addis Ketema',growing_location_snapshot={'version':1,'country':'ET','name':'Woreda 1, Addis Ketema','point':self.point})
        self.when = datetime(2026,11,14,22,tzinfo=utc_timezone.utc)
        persist_weather_snapshot(self.case,dict(location_name='Addis Ketema',location_source='explicit',latitude=9.035,longitude=38.705,
            location_precision='administrative',coordinate_source='administrative_area',provider='Open-Meteo',observed_at=self.when,
            temperature=10.4,humidity=64,precipitation=0,wind_speed=.9,condition='Clear sky'))
        self.context = dict(crop='tomato',predicted_class='Tomato_Early_blight',confidence=self.case.model_confidence,
            confidence_threshold=.7, is_uncertain=True,display_timezone='Africa/Addis_Ababa',
            available_prediction_probabilities=[{'class':'Tomato_Early_blight','probability':self.case.model_confidence}],
            weather={'wind_speed':.9,'observed_at':self.when.isoformat(),'timezone':'Africa/Addis_Ababa'})

    def provider_response(self, unit='km/h', wind=.9):
        return {'current_units':{'wind_speed_10m':unit},'current':{'time':timezone.now().isoformat(),
            'wind_speed_10m':wind,'temperature_2m':10.4,'relative_humidity_2m':64,'precipitation':0,'weather_code':0}}

    @patch('weather.services.urllib.request.urlopen')
    def test_provider_request_and_returned_units_are_explicit(self, opened):
        response = MagicMock(); response.__enter__.return_value.read.return_value=json.dumps(self.provider_response()).encode()
        opened.return_value=response
        data=get_weather_by_coords(9.035,38.705,'Addis Ketema')
        query=parse_qs(urlsplit(opened.call_args.args[0].full_url).query)
        self.assertEqual(query['wind_speed_unit'],['kmh'])
        self.assertEqual(data['wind_speed'],.9)
        self.assertEqual(data['units']['wind_speed'],'km/h')

    @patch('weather.services.urllib.request.urlopen')
    def test_provider_ms_response_is_converted_before_storage(self, opened):
        response=MagicMock();response.__enter__.return_value.read.return_value=json.dumps(self.provider_response('m/s',.25)).encode()
        opened.return_value=response
        data=get_weather_by_coords(9.035,38.705,'Addis Ketema')
        self.assertEqual(data['wind_speed'],.9)
        values=case_weather_values(data,self.point,'explicit')
        persist_weather_snapshot(self.case,values,replace=True)
        self.case.refresh_from_db()
        self.assertEqual(self.case.weather_context.wind_speed,.9)

    def test_unknown_unit_is_not_silently_labeled_kmh(self):
        self.assertIsNone(wind_in_kmh(.9,'unknown'))
        self.assertIsNone(wind_in_kmh(-1))
        self.assertAlmostEqual(wind_in_kmh(1,'mph'),1.609344)

    def test_generation_context_localizes_time_and_percent_without_mutating_source(self):
        original=copy.deepcopy(self.context)
        for language in ('en','sw','am'):
            prepared=generation_context(self.context,language)
            self.assertEqual(prepared['confidence'],'66.3%')
            self.assertEqual(prepared['confidence_threshold'],'70.0%')
            self.assertEqual(prepared['available_prediction_probabilities'][0]['probability'],'66.3%')
            self.assertEqual(prepared['weather']['wind_speed_unit'],'km/h')
            self.assertIn('01:00 EAT',prepared['weather']['observed_at'])
            self.assertNotIn('+00:00',prepared['weather']['observed_at'])
        self.assertEqual(self.context,original)

    def test_timezone_rollover_and_unknown_country_are_explicit(self):
        self.assertIn('15 Nov 2026',observation_label(self.when,'Africa/Addis_Ababa'))
        self.assertEqual(case_timezone(self.case),'Africa/Addis_Ababa')
        self.case.growing_location_snapshot={'version':1,'name':'Unspecified country'}
        self.assertEqual(case_timezone(self.case),'UTC')
        self.assertIn('22:00 UTC',observation_label(self.when))
        self.assertIsNone(observation_label('2026-11-14T22:00:00'))

    def test_contradictory_wind_and_raw_dates_rejected_correct_conversion_accepted(self):
        self.assertFalse(weather_output_is_consistent({'weather_context':'Wind 0.9 m/s.'},self.context))
        self.assertTrue(weather_output_is_consistent({'weather_context':'Wind 0.9 km/h.'},self.context))
        self.assertTrue(weather_output_is_consistent({'weather_context':'Wind 0.25 m/s.'},self.context))
        self.assertFalse(weather_output_is_consistent({'weather_context':'Observed 2026-11-14T22:00:00+00:00.'},self.context))
        self.assertFalse(weather_output_is_consistent({'diagnosis_summary':'Model confidence is 0.66.'},self.context))
        self.assertTrue(weather_output_is_consistent({'diagnosis_summary':'Model confidence is 66.3%.'},self.context))

    @patch.dict(os.environ,{'GEMINI_API_KEY':'test'})
    @patch('advisory.services.genai.Client')
    def test_bad_unit_output_is_retried_not_saved_as_success(self, client):
        bad=payload();bad['weather_context']='Saved wind 0.9 m/s.'
        good=payload();good['weather_context']='Saved wind 0.9 km/h, at 01:00 EAT on 15 November 2026.'
        client.return_value.models.generate_content.side_effect=[SimpleNamespace(text=json.dumps(bad)),SimpleNamespace(text=json.dumps(good))]
        content,citations,sections=generate_advisory_payload('tomato','Tomato_Early_blight',EVIDENCE,self.context)
        self.assertIn('0.9 km/h',content)
        self.assertEqual(client.return_value.models.generate_content.call_count,2)
        prompt=client.return_value.models.generate_content.call_args.kwargs['contents']
        self.assertIn('66.3%',prompt);self.assertIn('01:00 EAT',prompt)
        self.assertIn('"wind_speed_unit": "km/h"',prompt)
        self.assertNotIn('2026-11-14T22:00:00+00:00',prompt)

    @patch.dict(os.environ,{'GEMINI_API_KEY':'test'})
    @patch('advisory.services.genai.Client')
    def test_persistent_bad_unit_returns_failure_without_fabricated_repair(self, client):
        bad=payload();bad['weather_context']='Saved wind 0.9 m/s.'
        client.return_value.models.generate_content.return_value=SimpleNamespace(text=json.dumps(bad))
        self.assertEqual(generate_advisory_payload('tomato','Tomato_Early_blight',EVIDENCE,self.context),(None,None,None))

    @patch.dict(os.environ,{'GEMINI_API_KEY':'test'})
    @patch('advisory.services.genai.Client')
    @patch('advisory.workflow.retrieve_evidence',return_value=EVIDENCE)
    def test_new_version_preserves_old_text_weather_and_saved_probability(self, retrieve, client):
        old=AdvisoryVersion.objects.create(diagnosis=self.case,version=1,language='en',status='succeeded',
            content='Historical wind 0.9 m/s.',sections={'weather_context':'Historical wind 0.9 m/s.'},context_snapshot={'weather':{'wind_speed':.9}})
        original=list(self.case.weather_snapshots.values())
        good=payload();good['weather_context']='Saved wind 0.9 km/h at 01:00 EAT on 15 November 2026.'
        client.return_value.models.generate_content.return_value=SimpleNamespace(text=json.dumps(good))
        job=generate_for_case(self.case,self.owner,'en')
        self.assertEqual(job.status,'succeeded');self.assertEqual(job.advisory_version.version,2)
        old.refresh_from_db();self.case.refresh_from_db()
        self.assertEqual(old.content,'Historical wind 0.9 m/s.')
        self.assertEqual(old.context_snapshot,{'weather':{'wind_speed':.9}})
        self.assertEqual(list(self.case.weather_snapshots.values()),original)
        self.assertEqual(self.case.model_confidence,.6627026200294495)

    def test_compact_card_follows_prediction_and_uses_existing_button_in_three_languages(self):
        AdvisoryVersion.objects.create(diagnosis=self.case,version=1,language='en',status='succeeded',content='Saved guidance.')
        self.client.force_login(self.owner)
        for language in ('en','sw','am'):
            with translation.override(language),patch('advisory.selection.advisory_state') as state:
                version=self.case.advisory_versions.first()
                state.return_value=dict(version=version,job=None,pending=False,error=None,historical=None)
                response=self.client.get(reverse('case-detail',args=[self.case.pk]))
            html=response.content.decode()
            self.assertLess(html.index('id="diagnosis-prediction"'),html.index('id="case-weather"'))
            self.assertIn('class="btn-primary"',html)
            self.assertIn('01:00 EAT',html)
            self.assertIn('0.9 km/h',html)
            self.assertIn('66.3%',html)
            self.assertNotIn('regional research literature',html)
