import copy
import json
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.db import DatabaseError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation

from advisory.models import AdvisoryVersion
from advisory.workflow import enqueue_for_case
from crops.models import Farm, Crop
from diagnoses.models import DiagnosisCase
from users.models import User
from weather.current import current_case_weather
from weather.models import WeatherSnapshot
from weather.services import get_weather_by_coords, persist_weather_snapshot
from weather.tests.test_dashboard import observation


class CurrentCaseWeatherTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner=User.objects.create_user('current@example.test','password')
        self.point={'lat':9.035,'lon':38.705,'name':'Addis Ketema','precision':'administrative','coordinate_source':'administrative_area'}
        self.case=DiagnosisCase.objects.create(farmer=self.owner,crop='tomato',image='cases/current.jpg',
            status='completed',predicted_class='Tomato_Early_blight',model_confidence=.663,completed_at=timezone.now()-timedelta(days=3),
            location='Woreda 1, Addis Ketema',growing_location_snapshot={'version':1,'country':'ET','name':'Woreda 1, Addis Ketema','point':self.point})
        self.old_time=timezone.now()-timedelta(days=2)
        persist_weather_snapshot(self.case,dict(location_name='Addis Ketema',location_source='explicit',latitude=9.035,longitude=38.705,
            location_precision='administrative',coordinate_source='administrative_area',provider='Open-Meteo',observed_at=self.old_time,
            temperature=10.4,humidity=64,precipitation=0,wind_speed=.9))
        self.history=list(self.case.weather_snapshots.values())
        self.version=AdvisoryVersion.objects.create(diagnosis=self.case,version=1,language='en',status='succeeded',
            content='Saved original guidance.',sections={'diagnosis_summary':'Saved original guidance.'},context_snapshot={'weather':{'temperature':10.4}})
        self.client.force_login(self.owner)

    @patch('weather.services.get_weather_by_coords')
    def test_open_old_standalone_case_fetches_current_without_rewriting_history_or_advisory(self, provider):
        provider.return_value=observation(timezone.now(),24)
        response=self.client.get(reverse('case-detail',args=[self.case.pk]))
        self.assertContains(response,'Current Weather');self.assertContains(response,'24')
        self.assertContains(response,'Refresh Weather')
        self.assertEqual(provider.call_args.args[:2],(9.035,38.705))
        self.assertEqual(list(self.case.weather_snapshots.filter(pk=self.history[0]['id']).values()),self.history)
        self.assertEqual(self.case.weather_snapshots.count(),2)
        self.version.refresh_from_db();self.assertEqual(self.version.content,'Saved original guidance.')
        self.assertEqual(self.case.advisory_versions.count(),1)
        self.assertLess(response.content.index(b'id="diagnosis-prediction"'),response.content.index(b'id="case-weather"'))

    @patch('weather.services.get_weather_by_coords')
    def test_refresh_same_timestamp_does_not_change_reading_or_claim_new_observation(self, provider):
        now=timezone.now();provider.return_value=observation(now,24)
        current_case_weather(self.case)
        rows=list(self.case.weather_snapshots.values())
        response=self.client.post(reverse('weather:refresh-case-weather',args=[self.case.pk]),follow=True)
        self.assertContains(response,'no newer observation')
        self.assertEqual(list(self.case.weather_snapshots.values()),rows)
        self.assertTrue(provider.call_args_list[1].kwargs['force_refresh'])

    @patch('weather.services.get_weather_by_coords')
    def test_refresh_is_weather_only_and_uses_immutable_case_point(self, provider):
        farm=Farm.objects.create(farmer=self.owner,name='Registered farm',location='Original farm')
        crop=Crop.objects.create(farmer=self.owner,farm=farm,growing_location_mode='farm',species='tomato',name='Tomato')
        self.case.registered_crop=crop;self.case.save(update_fields=['registered_crop'])
        farm.location='A changed farm elsewhere';farm.save(update_fields=['location'])
        provider.return_value=observation(timezone.now(),27)
        with patch('diagnoses.views.predict') as predict,patch('advisory.workflow.enqueue_for_case') as enqueue:
            self.client.post(reverse('weather:refresh-case-weather',args=[self.case.pk]))
        predict.assert_not_called();enqueue.assert_not_called()
        self.assertEqual(provider.call_args.args[:2],(9.035,38.705))
        self.case.refresh_from_db();self.assertEqual(self.case.model_confidence,.663)

    @patch('weather.services.get_weather_by_coords',return_value=None)
    def test_provider_failure_never_displays_old_snapshot_as_current(self, provider):
        response=self.client.get(reverse('case-detail',args=[self.case.pk]))
        self.assertIsNone(response.context['case_weather']['weather'])
        self.assertEqual(response.context['case_weather']['status'],'provider_failure')
        self.assertContains(response,'Weather History')
        self.assertEqual(list(self.case.weather_snapshots.values()),self.history)

    @patch('weather.services.get_weather_by_coords',side_effect=TimeoutError)
    def test_timeout_has_explicit_status(self, provider):
        self.assertEqual(current_case_weather(self.case)['status'],'provider_timeout')

    @patch('weather.current.save_current_observation',side_effect=DatabaseError)
    @patch('weather.services.get_weather_by_coords')
    def test_persistence_error_retains_prior_reading(self, provider, save):
        provider.return_value=observation(timezone.now())
        self.assertEqual(current_case_weather(self.case)['status'],'persistence_failure')
        self.assertEqual(list(self.case.weather_snapshots.values()),self.history)

    @patch('weather.services.get_weather_by_coords')
    def test_stale_transport_is_not_saved_or_treated_as_current(self, provider):
        provider.return_value=observation(self.old_time)
        self.assertEqual(current_case_weather(self.case)['status'],'provider_failure')
        self.assertEqual(list(self.case.weather_snapshots.values()),self.history)

    @patch('weather.services.get_weather_by_coords')
    def test_no_location_does_not_use_another_farm_or_device(self, provider):
        self.case.growing_location_snapshot={'version':1,'kind':'standalone','name':'','point':None}
        self.case.location='';self.case.save(update_fields=['growing_location_snapshot','location'])
        farm=Farm.objects.create(farmer=self.owner,name='Unrelated farm',location='Elsewhere')
        from weather.coordinates import save_coordinates
        save_coordinates(farm,13.49,39.47,'map_confirmed','farm')
        for snapshot in ({'version':1,'kind':'standalone','name':'','point':None},{}):
            self.case.growing_location_snapshot=snapshot
            self.case.save(update_fields=['growing_location_snapshot'])
            response=self.client.get(reverse('case-detail',args=[self.case.pk]))
            self.assertNotContains(response,'id="case-weather"');provider.assert_not_called()
        self.case.location='Original legacy location'
        self.case.save(update_fields=['location'])
        result=current_case_weather(self.case)
        self.assertEqual(result['status'],'coordinates_unavailable')
        provider.assert_not_called()

    def test_other_farmer_cannot_refresh(self):
        other=User.objects.create_user('other-current@example.test','password');self.client.force_login(other)
        self.assertEqual(self.client.post(reverse('weather:refresh-case-weather',args=[self.case.pk])).status_code,404)

    @patch('weather.services.get_weather_by_coords')
    def test_new_advisory_uses_new_weather_and_old_version_remains_unchanged(self, provider):
        provider.return_value=observation(timezone.now(),26)
        job=enqueue_for_case(self.case,self.owner,'en')
        self.assertEqual(job.advisory_version.context_snapshot['weather']['temperature'],26)
        self.version.refresh_from_db();self.assertEqual(self.version.context_snapshot,{'weather':{'temperature':10.4}})

    @patch('weather.services.get_weather_by_coords',return_value=None)
    def test_failed_current_lookup_omits_stale_weather_from_new_advisory(self, provider):
        job=enqueue_for_case(self.case,self.owner,'en')
        self.assertIsNone(job.advisory_version.context_snapshot['weather'])
        self.assertTrue(job.advisory_version.context_snapshot['missing']['weather'])

    @patch('weather.services.get_weather_by_coords')
    def test_current_card_in_three_languages_and_cached_label(self, provider):
        provider.return_value={**observation(timezone.now()),'cached':True}
        for language in ('en','sw','am'):
            with translation.override(language):
                response=self.client.get(reverse('case-detail',args=[self.case.pk]))
                self.assertContains(response,translation.gettext('Current Weather'))
                self.assertContains(response,translation.gettext('Cached observation'))
                self.assertContains(response,translation.gettext('Refresh Weather'))


class ProviderFreshnessTests(TestCase):
    def setUp(self):cache.clear()

    def response(self, when):
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps({'current':{'time':when.isoformat(),
            'temperature_2m':24,'relative_humidity_2m':60,'precipitation':0,'wind_speed_10m':8,'weather_code':0},
            'current_units':{'wind_speed_10m':'km/h'}}).encode()
        return response

    @override_settings(WEATHER_CACHE_SECONDS=600)
    @patch('weather.services.urllib.request.urlopen')
    def test_fresh_cache_hit_and_expired_cache_provider_refetch(self, opened):
        first=timezone.now();opened.return_value=self.response(first)
        self.assertFalse(get_weather_by_coords(9,38,'Farm')['cached'])
        self.assertTrue(get_weather_by_coords(9,38,'Farm')['cached']);self.assertEqual(opened.call_count,1)
        from weather.services import weather_cache_keys
        key,_=weather_cache_keys(9,38);cache.delete(key)
        opened.return_value=self.response(first+timedelta(minutes=15))
        self.assertFalse(get_weather_by_coords(9,38,'Farm')['cached']);self.assertEqual(opened.call_count,2)

    @patch('weather.services.urllib.request.urlopen')
    def test_manual_refresh_respects_interval_then_attempts_provider(self, opened):
        now=timezone.now();opened.return_value=self.response(now)
        get_weather_by_coords(9,38,'Farm')
        self.assertTrue(get_weather_by_coords(9,38,'Farm',force_refresh=True)['refresh_limited'])
        self.assertEqual(opened.call_count,1)
        with patch('weather.services.timezone.now',return_value=now+timedelta(seconds=61)):
            self.assertFalse(get_weather_by_coords(9,38,'Farm',force_refresh=True)['cached'])
        self.assertEqual(opened.call_count,2)

    @patch('weather.services.urllib.request.urlopen')
    def test_different_coordinates_do_not_share_weather_cache(self, opened):
        opened.return_value=self.response(timezone.now())
        get_weather_by_coords(9,38,'Farm A');get_weather_by_coords(13,39,'Farm B')
        self.assertEqual(opened.call_count,2)
