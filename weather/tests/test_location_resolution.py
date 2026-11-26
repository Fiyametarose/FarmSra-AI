import json
import socket
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from advisory.context import build_case_context
from crops.models import Crop
from diagnoses.models import DiagnosisCase
from users.models import User
from weather.coordinates import saved_coordinates, save_coordinates
from weather.geocoding import GeocodeResults, geographic_parts, photon_candidates
from weather.models import WeatherContext
from weather.services import registered_weather_location, resolve_location, capture_automatic_case_weather
from weather.tests.test_dashboard import observation

ADDRESS = 'Hidase, Adi Haki, Mekelle, Tigray, Ethiopia'
ANCHOR = {'name': "Mek'ele", 'lat': 13.49667, 'lon': 39.47528,
          'country_code': 'ET', 'country': 'Ethiopia', 'admin1': 'Tigray'}


class HidaseResolutionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.farmer = User.objects.create_user(email='hidase@test.com', password='test', country='ET',
                                             region='tigray', town='mekelle', ward='adi haki',
                                             subcounty='mekelle', locality='hidase')
        self.crop = Crop.objects.create(farmer=self.farmer, name='my farm', species='tomato', location=ADDRESS)
        self.client.force_login(self.farmer)

    def test_label_and_duplicate_components_are_removed_only_from_queries(self):
        self.assertEqual(geographic_parts('my farm, Hidase, Mekelle, Adi Haki, Mekelle, Tigray, Ethiopia'),
                         ['Hidase', 'Mekelle', 'Adi Haki', 'Tigray', 'Ethiopia'])
        self.assertEqual(geographic_parts('My Farm: Hidase, Adi Haki, Adi Haqi, Mekelle'), ['Hidase', 'Adi Haki', 'Mekelle'])

    @patch('weather.geocoding.photon_candidates', return_value=[])
    @patch('weather.services.geocode_town')
    def test_hidase_uses_spelling_variants_and_explicit_city_precision(self, geocode, photon):
        geocode.side_effect = lambda query, country, region: [ANCHOR.copy()] if query == "Mek'ele" else []
        resolved, source, error = registered_weather_location(self.farmer, self.crop)
        self.assertIsNone(error)
        self.assertEqual(resolved['name'], ADDRESS)
        self.assertEqual((resolved['lat'], resolved['lon']), (13.49667, 39.47528))
        self.assertEqual(resolved['precision'], 'town')
        self.assertEqual(source, 'registered_crop')
        self.assertEqual([call.args[0] for call in geocode.call_args_list], ['Mekelle', "Mek'ele"])
        queries = [call.args[0] for call in photon.call_args_list]
        self.assertTrue(any('Adi Haki' in query for query in queries))
        self.assertTrue(any('Adi Haqi' in query for query in queries))
        self.assertTrue(all('my farm' not in query.lower() for query in queries))
        self.crop.refresh_from_db()
        self.assertEqual(self.crop.location, ADDRESS)
        self.assertEqual(self.crop.name, 'my farm')
        self.assertEqual(self.crop.coordinate_precision, 'town')
        geocode.reset_mock()
        registered_weather_location(self.farmer, self.crop)
        geocode.assert_not_called()

    @patch('weather.services.geocode_town', return_value=[])
    def test_no_match_is_not_reported_as_missing_registration(self, geocode):
        self.farmer.town = ''
        self.farmer.save()
        response = self.client.get(reverse('weather:widget'))
        self.assertEqual(response.context['location_status'], 'geocoding_failed')
        self.assertContains(response, ADDRESS)
        self.assertContains(response, 'my farm')
        self.assertContains(response, reverse('weather:crop-location', args=[self.crop.pk]))

    @patch('weather.services.geocode_town', return_value=GeocodeResults(unavailable=True))
    def test_geocoding_timeout_is_distinguished(self, geocode):
        response = self.client.get(reverse('weather:widget'))
        self.assertEqual(response.context['location_status'], 'geocoding_unavailable')
        self.assertContains(response, 'Geocoding service is temporarily unavailable')
        self.assertContains(response, ADDRESS)

    @patch('weather.services.geocode_town', return_value=GeocodeResults(unavailable=True))
    def test_provider_outage_does_not_repeat_every_spelling(self, geocode):
        point, error = resolve_location(ADDRESS)
        self.assertIsNone(point)
        self.assertEqual(error.code, 'geocoding_unavailable')
        self.assertEqual(geocode.call_count, 1)

    def test_missing_registration_has_its_own_status_and_map_link(self):
        self.crop.location = ''
        self.crop.save()
        self.farmer.town = ''
        self.farmer.save()
        response = self.client.get(reverse('weather:widget'))
        self.assertEqual(response.context['location_status'], 'missing_registration')
        self.assertContains(response, 'Register a crop growing location')

    @patch('weather.views.get_weather_by_coords', return_value=None)
    @patch('weather.services.geocode_town')
    def test_confirmed_pin_bypasses_geocoding_even_during_weather_failure(self, geocode, weather):
        save_coordinates(self.crop, 13.48, 39.45, 'map_confirmed', 'farm')
        response = self.client.get(reverse('weather:widget'))
        geocode.assert_not_called()
        self.assertEqual(weather.call_args.args[:2], (13.48, 39.45))
        self.assertEqual(response.context['location_status'], 'weather_unavailable')
        self.assertContains(response, ADDRESS)
        self.assertContains(response, 'my farm')
        self.assertContains(response, 'Weather is currently unavailable')

    def test_picker_requires_confirmation_and_valid_coordinates(self):
        url = reverse('weather:crop-location', args=[self.crop.pk])
        for values in ({'latitude': 13.48, 'longitude': 39.45},
                       {'latitude': 'nan', 'longitude': 39.45, 'confirm': 'on'},
                       {'latitude': 91, 'longitude': 39.45, 'confirm': 'on'},
                       {'latitude': 13.48, 'confirm': 'on'}):
            self.assertEqual(self.client.post(url, values).status_code, 200)
            self.crop.refresh_from_db()
            self.assertIsNone(self.crop.latitude)

    def test_picker_saves_crop_pin_without_rewriting_address_or_name(self):
        response = self.client.post(reverse('weather:crop-location', args=[self.crop.pk]),
                                    {'latitude': 13.48, 'longitude': 39.45, 'confirm': 'on'})
        self.assertRedirects(response, reverse('dashboard'))
        self.crop.refresh_from_db()
        self.assertEqual((self.crop.latitude, self.crop.longitude), (13.48, 39.45))
        self.assertEqual(self.crop.coordinate_source, 'map_confirmed')
        self.assertEqual(self.crop.coordinate_precision, 'farm')
        self.assertEqual(self.crop.location, ADDRESS)
        self.assertEqual(self.crop.name, 'my farm')

    def test_picker_requires_owner_and_csrf(self):
        url = reverse('weather:crop-location', args=[self.crop.pk])
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.farmer)
        self.assertEqual(strict.post(url, {'latitude': 13, 'longitude': 39, 'confirm': 'on'}).status_code, 403)
        other = User.objects.create_user(email='other-map@test.com', password='test')
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {'latitude': 13, 'longitude': 39, 'confirm': 'on'}).status_code, 404)

    def test_map_center_is_never_automatically_submitted_as_farm(self):
        save_coordinates(self.crop, 13.49667, 39.47528, 'geocoded', 'town')
        response = self.client.get(reverse('weather:crop-location', args=[self.crop.pk]))
        self.assertIsNone(response.context['map_config']['pin'])
        self.assertEqual(response.context['form'].initial, {})
        self.assertContains(response, 'farm-map-config')
        self.assertNotContains(response, 'getCurrentPosition')

    @patch('weather.services.get_weather_by_coords')
    @patch('weather.views.get_weather_by_coords')
    def test_dashboard_and_advisory_use_identical_persisted_farm_pin(self, dashboard_weather, case_weather):
        save_coordinates(self.crop, 13.48, 39.45, 'map_confirmed', 'farm')
        dashboard_weather.return_value = case_weather.return_value = observation(timezone.now())
        self.client.get(reverse('weather:widget'))
        case = DiagnosisCase.objects.create(farmer=self.farmer, registered_crop=self.crop, crop='tomato',
                                            image='cases/test.jpg', location='-1.28, 36.82', location_source='browser_geolocation')
        capture_automatic_case_weather(case)
        context = build_case_context(self.farmer, DiagnosisCase.objects.get(pk=case.pk))
        self.assertEqual((context['weather']['latitude'], context['weather']['longitude']), dashboard_weather.call_args.args[:2])
        self.assertEqual(case_weather.call_args.args[:2], dashboard_weather.call_args.args[:2])
        self.assertEqual(context['weather']['coordinate_source'], 'map_confirmed')
        self.assertEqual(context['weather']['location_precision'], 'farm')

    @patch('weather.services.geocode_town')
    def test_farm_pin_used_as_fallback_and_not_tied_to_device(self, geocode):
        self.client.post(reverse('weather:farm-location'), {'latitude': 13.48, 'longitude': 39.45, 'confirm': 'on'})
        self.farmer.refresh_from_db()
        self.crop.location = ''
        self.crop.save()
        resolved, source, error = registered_weather_location(self.farmer, self.crop)
        self.assertEqual((resolved['lat'], resolved['lon']), (13.48, 39.45))
        self.assertEqual(source, 'farm_profile')
        geocode.assert_not_called()

    def test_address_edit_invalidates_saved_coordinates(self):
        save_coordinates(self.crop, 13.48, 39.45, 'map_confirmed', 'farm')
        self.crop.location = 'Nakuru, Kenya'
        self.crop.save()
        self.assertIsNone(saved_coordinates(self.crop))

    def test_automatic_lookup_cannot_overwrite_a_confirmed_pin(self):
        save_coordinates(self.crop, 13.48, 39.45, 'map_confirmed', 'farm')
        self.assertFalse(save_coordinates(self.crop, 13.49667, 39.47528, 'geocoded', 'town'))
        self.crop.refresh_from_db()
        self.assertEqual(self.crop.latitude, 13.48)

    def test_map_interface_translates_in_all_three_languages(self):
        for language, expected in [('en', 'Select farm coordinates'), ('sw', 'Chagua viwianishi'), ('am', 'የእርሻዎን መጋጠሚያዎች')]:
            with self.subTest(language=language):
                response = self.client.get(reverse('weather:crop-location', args=[self.crop.pk]), HTTP_ACCEPT_LANGUAGE=language)
                self.assertContains(response, expected)
                self.assertContains(response, {'en': 'Latitude', 'sw': 'Latitudo', 'am': 'ኬክሮስ'}[language])
                self.assertContains(response, ADDRESS)
                self.assertNotRegex(response.content.decode('utf-8'), r'\?{2,}|\ufffd')


class GeographicCandidateTests(TestCase):
    def setUp(self):
        cache.clear()

    def response(self, features):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({'features': features}).encode()
        return response

    def feature(self, name='Adi Haki', key='place', value='suburb', lat=13.48, lon=39.45, country='ET', city="Mek'elē"):
        return {'properties': {'name': name, 'osm_key': key, 'osm_value': value, 'countrycode': country, 'city': city},
                'geometry': {'coordinates': [lon, lat]}}

    @patch('weather.geocoding.urllib.request.urlopen')
    def test_nearby_matching_neighborhood_is_accepted_and_cached(self, opened):
        opened.return_value = self.response([self.feature()])
        result = photon_candidates('Adi Haki, Mekelle, Ethiopia', ANCHOR, 'ET', 'Tigray')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['precision'], 'neighbourhood')
        photon_candidates('Adi Haki, Mekelle, Ethiopia', ANCHOR, 'ET', 'Tigray')
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(opened.call_args.kwargs['timeout'], 5)

    @patch('weather.geocoding.urllib.request.urlopen')
    def test_wrong_country_distant_wrong_city_and_landmarks_are_rejected(self, opened):
        opened.return_value = self.response([
            self.feature(country='AR'), self.feature(lat=-1.28, lon=36.82),
            self.feature(city='Addis Ababa'),
            self.feature(name='Adi Haki Campus', key='amenity', value='university'),
            self.feature(name='Unrelated suburb'), self.feature(lat=float('nan')),
        ])
        self.assertEqual(photon_candidates('Adi Haki, Mekelle, Ethiopia', ANCHOR, 'ET', 'Tigray'), [])

    @patch('weather.geocoding.urllib.request.urlopen', side_effect=socket.timeout('private error detail'))
    def test_api_failure_logs_type_not_arbitrary_error_details(self, opened):
        with self.assertLogs('weather.geocoding', level='INFO') as logs:
            result = photon_candidates('Adi Haki, Mekelle, Ethiopia', ANCHOR, 'ET', 'Tigray')
        self.assertTrue(result.unavailable)
        self.assertNotIn('private error detail', '\n'.join(logs.output))
        self.assertIn('error_type=', '\n'.join(logs.output))
