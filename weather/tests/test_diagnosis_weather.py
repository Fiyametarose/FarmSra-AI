from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.db import DatabaseError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation

from advisory.context import build_case_context
from advisory.models import AdvisoryVersion
from crops.models import Crop, Farm
from diagnoses.locations import upload_location_snapshot
from diagnoses.models import DiagnosisCase
from users.models import User
from weather.case_state import case_weather_state, record_attempt
from weather.coordinates import save_coordinates
from weather.models import AdministrativeArea, WeatherSnapshot
from weather.services import capture_automatic_case_weather, current_case_coordinates, persist_weather_snapshot
from weather.tests.test_dashboard import observation


class DiagnosisWeatherTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user('case-weather@example.test', 'password')
        self.client.force_login(self.owner)
        self.country = AdministrativeArea.objects.create(pk='test:ET', name='Ethiopia', country_code='ET', level=0)
        self.parent = AdministrativeArea.objects.create(pk='test:subcity', name='Addis Ketema', country_code='ET',
            level=3, parent=self.country, geometry={'type':'Polygon','coordinates':[[[38.6,9],[38.8,9],[38.8,9.1],[38.6,9.1],[38.6,9]]]})
        self.locality = AdministrativeArea.objects.create(pk='test:woreda', name='Woreda 1', country_code='ET', level=4, parent=self.parent)
        self.case = self.make_case(upload_location_snapshot(self.owner, country='ET', area=self.locality))
        self.version = AdvisoryVersion.objects.create(diagnosis=self.case, version=1, language='en', status='succeeded',
            content='Saved agricultural guidance.', sections={'diagnosis_summary':'Saved agricultural guidance.'},
            context_snapshot={'advisory_mode':'uncertain', 'weather':None})

    def make_case(self, snapshot, crop=None):
        return DiagnosisCase.objects.create(farmer=self.owner, registered_crop=crop, crop='tomato', image='cases/weather.jpg',
            location=snapshot.get('name',''), growing_location_snapshot=snapshot, status='completed',
            predicted_class='Tomato_Early_blight', model_confidence=.663, completed_at=timezone.now()-timedelta(hours=2))

    def retry(self, **data):
        return self.client.post(reverse('weather:capture-case-weather', args=[self.case.pk]), data)

    def test_name_only_woreda_uses_verified_parent_explicitly_approximately(self):
        point = current_case_coordinates(self.case)
        self.assertEqual(point['admin_area_id'], self.parent.pk)
        self.assertEqual(point['selected_admin_area_id'], self.locality.pk)
        self.assertTrue(point['parent_approximation'])
        self.assertEqual(point['precision'], 'administrative')
        self.assertEqual(self.case.growing_location_snapshot['administrative_selection'][-1]['name'], 'Woreda 1')

    def test_old_null_point_snapshot_resolves_only_saved_geographic_id(self):
        snapshot = dict(self.case.growing_location_snapshot, point=None)
        self.case.growing_location_snapshot = snapshot
        self.case.save(update_fields=['growing_location_snapshot'])
        point = current_case_coordinates(self.case)
        self.assertEqual(point['admin_area_id'], self.parent.pk)
        self.case.refresh_from_db()
        self.assertEqual(self.case.growing_location_snapshot, snapshot)

    @patch('weather.views.get_weather_by_coords')
    def test_retry_saves_correct_case_and_does_not_infer_or_enqueue_advisory(self, weather):
        weather.return_value = observation(timezone.now())
        original = self.version.context_snapshot.copy()
        with patch('diagnoses.views.predict') as predict, patch('advisory.workflow.enqueue_for_case') as enqueue:
            self.assertEqual(self.retry().status_code, 302)
        predict.assert_not_called(); enqueue.assert_not_called()
        self.assertEqual(WeatherSnapshot.objects.get(diagnosis=self.case).location_precision, 'administrative')
        self.assertEqual(build_case_context(self.owner, self.case)['weather']['latitude'], current_case_coordinates(self.case)['lat'])
        self.version.refresh_from_db(); self.assertEqual(self.version.context_snapshot, original)
        self.assertEqual(self.case.advisory_versions.count(), 1)

    @patch('weather.services.get_weather_by_coords')
    def test_automatic_capture_and_advisory_share_saved_standalone_location(self, weather):
        weather.return_value = observation(timezone.now())
        capture_automatic_case_weather(self.case)
        point = current_case_coordinates(self.case)
        self.assertEqual(weather.call_args.args[:2], (point['lat'],point['lon']))
        self.assertEqual(build_case_context(self.owner,self.case)['weather']['location_precision'], 'administrative')

    @patch('weather.services.get_weather_by_coords')
    def test_two_registered_farms_keep_independent_case_weather(self, weather):
        weather.return_value = observation(timezone.now())
        points = [(13.49,39.47),(11.6,37.4)]
        for index, (lat,lon) in enumerate(points):
            farm = Farm.objects.create(farmer=self.owner,name=f'Farm {index}',location=f'Location {index}')
            save_coordinates(farm,lat,lon,'map_confirmed','farm')
            crop = Crop.objects.create(farmer=self.owner,farm=farm,growing_location_mode='farm',name='Tomato',species='tomato')
            case = self.make_case(upload_location_snapshot(self.owner,crop),crop)
            capture_automatic_case_weather(case)
            self.assertEqual((case.weather_context.latitude,case.weather_context.longitude),(lat,lon))
            self.assertEqual(build_case_context(self.owner,case)['weather']['latitude'],lat)
        self.assertEqual([call.args[:2] for call in weather.call_args_list],points)

    def test_no_location_hides_card_in_both_pages_despite_profile_farm(self):
        Farm.objects.create(farmer=self.owner,name='Unrelated',location='Other farm')
        case = self.make_case(upload_location_snapshot(self.owner))
        for route in ('case-detail','case-guidance'):
            with patch('advisory.selection.advisory_state', return_value=dict(version=self.version,job=None,pending=False,error=None,historical=None)):
                response = self.client.get(reverse(route,args=[case.pk]))
            self.assertNotContains(response,'id="case-weather"')

    @patch('weather.views.get_weather_by_coords')
    def test_missing_coordinates_is_not_provider_failure(self, weather):
        self.parent.geometry = None; self.parent.save(update_fields=['geometry'])
        self.case.growing_location_snapshot['point'] = None
        self.case.save(update_fields=['growing_location_snapshot'])
        self.retry()
        self.assertEqual(case_weather_state(self.case)['status'],'coordinates_unavailable')
        weather.assert_not_called()

    @patch('weather.views.get_weather_by_coords',return_value=None)
    def test_provider_failure_visible_after_retry(self, weather):
        self.retry()
        self.assertEqual(case_weather_state(self.case)['status'],'provider_failure')
        self.assertFalse(self.case.weather_snapshots.exists())

    @patch('weather.views.get_weather_by_coords',side_effect=TimeoutError)
    def test_timeout_distinct_from_missing_coordinates(self, weather):
        self.retry()
        self.assertEqual(case_weather_state(self.case)['status'],'provider_timeout')

    @patch('weather.views.persist_weather_snapshot',side_effect=DatabaseError)
    @patch('weather.views.get_weather_by_coords')
    def test_persistence_error_keeps_case_and_displays_retry(self, weather, persist):
        weather.return_value = observation(timezone.now())
        self.assertEqual(self.retry().status_code,302)
        self.assertEqual(case_weather_state(self.case)['status'],'persistence_failure')
        self.assertFalse(self.case.weather_snapshots.exists())

    def test_pending_status_is_explicit(self):
        record_attempt(self.case,'pending')
        self.assertEqual(case_weather_state(self.case)['status'],'pending')

    @patch('weather.views.get_weather_by_coords')
    def test_foreign_farmer_cannot_retry(self, weather):
        other = User.objects.create_user('other-weather@example.test','password')
        self.client.force_login(other)
        self.assertEqual(self.retry().status_code,404)
        weather.assert_not_called()

    @patch('weather.views.get_weather_by_coords')
    def test_different_historical_weather_not_shown_as_current_and_remains_unchanged(self, weather):
        values = dict(location_name='Earlier farm',location_source='registered_farm',latitude=13.,longitude=39.,
                      provider='Open-Meteo',observed_at=timezone.now()-timedelta(days=1),temperature=22)
        persist_weather_snapshot(self.case,values)
        historical = list(self.case.weather_snapshots.values())
        self.assertEqual(case_weather_state(self.case)['status'],'location_mismatch')
        self.assertIsNone(build_case_context(self.owner,self.case)['weather'])
        weather.return_value = observation(timezone.now())
        self.retry(replace='1')
        self.assertEqual(self.case.weather_snapshots.count(),2)
        self.assertEqual(list(self.case.weather_snapshots.filter(pk=historical[0]['id']).values()),historical)

    def test_banners_removed_in_three_languages_with_prediction_and_safety_retained(self):
        for language in ('en','sw','am'):
            with translation.override(language):
                for route in ('case-detail','case-guidance'):
                    response = self.client.get(reverse(route,args=[self.case.pk]))
                    self.assertContains(response,'66.3%')
                    self.assertNotContains(response,translation.gettext('Uncertain image result: this guidance supports inspection and safe next steps; it does not confirm a disease.'))
                    self.assertNotContains(response,translation.gettext('Uncertain classification'))
                    self.assertContains(response,'Saved agricultural guidance.')

    def test_inactive_or_foreign_parent_is_not_used(self):
        self.parent.active=False; self.parent.save(update_fields=['active'])
        self.case.growing_location_snapshot['point']=None
        self.assertIsNone(current_case_coordinates(self.case))
