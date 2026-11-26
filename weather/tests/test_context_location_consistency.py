from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from advisory.context import build_case_context
from advisory.models import AdvisoryVersion
from advisory.workflow import enqueue_for_case
from crops.models import Crop, Farm
from diagnoses.models import DiagnosisCase
from users.models import User
from weather.coordinates import save_coordinates
from weather.models import AdministrativeArea, WeatherContext, WeatherSnapshot
from weather.services import (current_case_coordinates, fetch_case_weather,
                              persist_weather_snapshot, registered_weather_location)
from weather.tests.test_dashboard import observation


class WeatherContextLocationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('location@example.test', 'password', country='ET', town='Old profile town')
        save_coordinates(self.user, 9.0, 38.0, 'map_confirmed', 'farm')
        self.farm = self.make_farm('Growing farm', 13.5, 39.5)
        self.crop = Crop.objects.create(farmer=self.user, farm=self.farm, growing_location_mode='farm', name='Tomato', species='tomato')
        self.case = DiagnosisCase.objects.create(farmer=self.user, registered_crop=self.crop, crop='tomato',
            image='cases/location.jpg', status='completed', predicted_class='Tomato_Early_blight',
            model_confidence=.9, completed_at=timezone.now())
        persist_weather_snapshot(self.case, dict(location_name=self.farm.location, location_source='registered_farm',
            latitude=self.farm.latitude, longitude=self.farm.longitude, location_precision='farm', coordinate_source='map_confirmed',
            provider='Open-Meteo', observed_at=timezone.now()-timedelta(minutes=10), temperature=19))

    def make_farm(self, name, lat=11.5, lon=37.5, archived=False):
        farm = Farm.objects.create(farmer=self.user, name=name, location=name, archived_at=timezone.now() if archived else None)
        save_coordinates(farm, lat, lon, 'map_confirmed', 'farm')
        return farm

    def fresh_case(self):
        return DiagnosisCase.objects.select_related('farmer', 'registered_crop__farm').get(pk=self.case.pk)

    def without_crop(self):
        self.case.registered_crop = None
        self.case.save(update_fields=['registered_crop'])
        return self.fresh_case()

    def assert_saved_history(self):
        self.assertEqual(WeatherContext.objects.get(diagnosis=self.case).temperature, 19)
        self.assertEqual(WeatherSnapshot.objects.filter(diagnosis=self.case).count(), 1)
        self.assertEqual(WeatherSnapshot.objects.get(diagnosis=self.case).temperature, 19)

    @patch('weather.services.resolve_location', side_effect=AssertionError('No geocoding during context reads'))
    def test_changed_location_without_coordinates_excludes_old_weather_and_preserves_versions(self, geocode):
        previous = AdvisoryVersion.objects.create(diagnosis=self.case, version=1, language='en', status='succeeded',
            content='Existing advisory', context_snapshot={'weather': {'temperature': 19}})
        self.farm.location = 'New registered locality without a geometry'
        self.farm.save(update_fields=['location'])
        job = enqueue_for_case(self.fresh_case(), self.user)
        context = job.advisory_version.context_snapshot
        self.assertIsNone(context['weather'])
        self.assertTrue(context['missing']['weather'])
        self.assertTrue(context['weather_coordinates_unavailable'])
        self.assertTrue(context['weather_location_mismatch'])
        self.assertIn('unavailable', context['weather_location_note'])
        previous.refresh_from_db()
        self.assertEqual(previous.content, 'Existing advisory')
        self.assertEqual(previous.context_snapshot, {'weather': {'temperature': 19}})
        self.assert_saved_history()
        geocode.assert_not_called()

    @patch('weather.services.get_weather_by_coords', return_value=None)
    def test_changed_pin_provider_failure_does_not_reuse_old_location(self, weather):
        save_coordinates(self.farm, 11.5, 37.5, 'map_confirmed', 'farm')
        job = enqueue_for_case(self.fresh_case(), self.user)
        self.assertIsNone(job.advisory_version.context_snapshot['weather'])
        self.assertFalse(job.advisory_version.context_snapshot['weather_coordinates_unavailable'])
        self.assertTrue(job.advisory_version.context_snapshot['weather_location_mismatch'])
        weather.assert_called_once()
        self.assert_saved_history()

    @patch('weather.services.get_weather_by_coords')
    def test_one_active_farm_without_crop_uses_same_point_for_capture_and_context(self, weather):
        case = self.without_crop()
        self.make_farm('Archived other farm', archived=True)
        weather.return_value = observation(timezone.now())
        point = current_case_coordinates(case)
        values = fetch_case_weather(case)
        self.assertEqual((point['lat'], point['lon']), (self.farm.latitude, self.farm.longitude))
        self.assertEqual((values['latitude'], values['longitude']), (point['lat'], point['lon']))
        context = build_case_context(self.user, case)
        self.assertEqual(context['weather']['latitude'], point['lat'])
        self.assertEqual(context['farm_location'], self.farm.location)

    @patch('weather.services.get_weather_by_coords')
    def test_multiple_active_farms_without_crop_are_ambiguous(self, weather):
        self.make_farm('Other active farm')
        case = self.without_crop()
        self.assertIsNone(current_case_coordinates(case))
        self.assertIsNone(fetch_case_weather(case))
        context = build_case_context(self.user, case)
        self.assertIsNone(context['weather'])
        self.assertTrue(context['weather_coordinates_unavailable'])
        self.assertIsNone(context['farm_location'])
        weather.assert_not_called()
        self.assert_saved_history()

    @patch('weather.services.get_weather_by_coords')
    def test_archived_farm_is_not_used_explicitly_or_as_only_registration(self, weather):
        self.farm.archived_at = timezone.now()
        self.farm.save(update_fields=['archived_at'])
        resolved, _, error = registered_weather_location(self.user, farm=self.farm)
        self.assertIsNone(resolved)
        self.assertIsNotNone(error)
        for case in (self.fresh_case(), self.without_crop()):
            self.assertIsNone(current_case_coordinates(case))
            self.assertIsNone(fetch_case_weather(case))
            self.assertIsNone(build_case_context(self.user, case)['weather'])
        weather.assert_not_called()
        self.assert_saved_history()

    def test_archived_crop_does_not_supply_active_weather(self):
        self.crop.archived_at = timezone.now()
        self.crop.save(update_fields=['archived_at'])
        self.assertIsNone(current_case_coordinates(self.fresh_case()))
        self.assertIsNone(build_case_context(self.user, self.fresh_case())['weather'])

    def test_approximate_town_coordinates_are_not_promoted_to_exact_farm_weather(self):
        Farm.objects.filter(pk=self.farm.pk).update(coordinate_source='geocoded', coordinate_precision='town')
        context = build_case_context(self.user, self.fresh_case())
        self.assertIsNone(context['weather'])
        self.assertTrue(context['weather_coordinates_unavailable'])
        self.assert_saved_history()

    @patch('weather.services.get_weather_by_coords')
    def test_administrative_weather_remains_explicitly_approximate(self, weather):
        area = AdministrativeArea.objects.create(pk='test:area', name='Selected area', level=1, country_code='ET',
            source='https://example.test/source', geometry={'type': 'Polygon', 'coordinates': [[[39,13],[40,13],[40,14],[39,14],[39,13]]]})
        self.farm.admin_area = area
        self.farm.country = 'ET'
        self.farm.location = 'Selected area, Ethiopia'
        self.farm.save(update_fields=['admin_area', 'country', 'location'])
        weather.return_value = observation(timezone.now())
        job = enqueue_for_case(self.fresh_case(), self.user)
        context = job.advisory_version.context_snapshot['weather']
        self.assertEqual(context['location_precision'], 'administrative')
        self.assertEqual(context['coordinate_source'], 'administrative_area')
        self.assertIn('not an exact farm', context['accuracy_note'])
        self.assertEqual(WeatherSnapshot.objects.filter(diagnosis=self.case).count(), 2)

    def test_no_farms_uses_verified_profile_consistently(self):
        case = self.without_crop()
        self.crop.delete()
        self.farm.delete()
        resolved, _, error = registered_weather_location(self.user, case=case, resolve_missing=False)
        self.assertIsNone(error)
        self.assertEqual(current_case_coordinates(case), resolved)
        self.assertEqual(resolved['lat'], self.user.latitude)

    @patch('weather.services.resolve_location', side_effect=AssertionError('No network'))
    def test_missing_current_coordinates_without_saved_weather_is_explicit(self, geocode):
        self.case.weather_context.delete()
        self.farm.location = 'Unresolved changed location'
        self.farm.save(update_fields=['location'])
        context = build_case_context(self.user, self.fresh_case())
        self.assertIsNone(context['weather'])
        self.assertTrue(context['weather_coordinates_unavailable'])
        self.assertIsNotNone(context['weather_location_note'])
