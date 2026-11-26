import json
import socket
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation

from users.models import User
from crops.models import Crop
from diagnoses.models import DiagnosisCase
from advisory.context import build_case_context
from weather.models import WeatherContext
from weather.services import capture_automatic_case_weather, get_weather_by_coords, geocode_town, weather_cache_keys


def observation(timestamp, temperature=22.0):
    return {
        "provider": "Open-Meteo", "timestamp": timestamp.isoformat(),
        "temperature": temperature, "humidity": 70, "precipitation": 1.0,
        "wind_speed": 8.0, "condition": "Clear sky", "weather_code": 0,
        "forecast": [], "fetched_at": timezone.now().isoformat(),
    }


class RegisteredDashboardWeatherTests(TestCase):
    def setUp(self):
        cache.clear()
        self.farmer = User.objects.create_user(email="weather@test.com", password="test", town="Nairobi", country="KE")
        self.crop = Crop.objects.create(farmer=self.farmer, name="Tomatoes", species="tomato", location="-0.30, 36.08")
        self.case = DiagnosisCase.objects.create(farmer=self.farmer, registered_crop=self.crop, crop="tomato", image="cases/test.jpg", location="-1.28, 36.82", location_source="browser_geolocation")
        self.client.force_login(self.farmer)
        self.url = reverse("weather:widget")

    @patch("weather.services.get_weather_by_coords")
    @patch("weather.views.get_weather_by_coords")
    def test_crop_location_consistent_on_dashboard_case_and_advisory(self, dashboard, case_weather):
        dashboard.return_value = case_weather.return_value = observation(timezone.now())
        response = self.client.get(self.url, {"lat": "-1.28", "lon": "36.82", "name": "Nairobi", "source": "device_gps"})
        self.assertContains(response, "-0.30, 36.08")
        self.assertEqual(dashboard.call_args.args[:2], (-0.30, 36.08))
        capture_automatic_case_weather(self.case)
        self.assertEqual(case_weather.call_args.args[:2], dashboard.call_args.args[:2])
        context = build_case_context(self.farmer, DiagnosisCase.objects.get(pk=self.case.pk))
        self.assertEqual(context["weather"]["location_source"], "registered_crop")
        self.assertEqual(context["weather"]["temperature"], 22)
        self.assertEqual(context["weather"]["location"], "-0.30, 36.08")
        self.assertIsNotNone(context["weather"]["observed_at"])

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-only"})
    @patch("advisory.services.genai.Client")
    @patch("weather.services.get_weather_by_coords")
    def test_generator_receives_dated_crop_weather_and_missing_values_rule(self, weather, genai):
        from advisory.services import generate_advisory_payload
        weather.return_value = observation(timezone.now())
        evidence = [{"chunk_id": "1", "title": "Weather risk", "publisher": "Test", "url": "https://example.org", "text": "Humidity may influence disease risk."}]
        genai.return_value.models.generate_content.return_value.text = "{}"
        for captured in (False, True):
            if captured:
                capture_automatic_case_weather(self.case)
            context = build_case_context(self.farmer, DiagnosisCase.objects.get(pk=self.case.pk))
            generate_advisory_payload("tomato", "Tomato_Early_blight", evidence, context)
            prompt = genai.return_value.models.generate_content.call_args.kwargs["contents"]
            self.assertIn("must not independently confirm", prompt)
            self.assertIn("Never infer, invent, or estimate missing measurements", prompt)
            if captured:
                self.assertIn('"temperature": 22.0', prompt)
                self.assertIn('"location": "-0.30, 36.08"', prompt)
                from weather.presentation import observation_label
                self.assertIn(observation_label(context['weather']['observed_at']), prompt)
                self.assertNotIn(context['weather']['observed_at'], prompt)
            else:
                self.assertIn('"weather": null', prompt)

    @patch("weather.views.get_weather_by_coords")
    @patch("weather.services.geocode_town")
    def test_named_crop_location_geocodes_independently_of_farmer_town(self, geocode, weather):
        self.crop.location = "Nakuru, Kenya"
        self.crop.save()
        geocode.return_value = [{"name": "Nakuru", "lat": -0.3, "lon": 36.08}]
        weather.return_value = observation(timezone.now())
        response = self.client.get(self.url)
        self.assertContains(response, "Nakuru, Kenya")
        geocode.assert_called_once_with("Nakuru", "KE", None)
        weather.assert_not_called()
        self.assertEqual(response.context["location_status"], "needs_confirmation")

    @patch("weather.services.resolve_location")
    @patch("weather.views.get_weather_by_coords")
    def test_no_crops_uses_registered_farm(self, weather, resolve):
        self.crop.delete()
        resolve.return_value = ({"name": "Nairobi", "lat": -1.28, "lon": 36.82}, None)
        weather.return_value = observation(timezone.now())
        response = self.client.get(self.url)
        self.assertContains(response, "Registered farm")
        weather.assert_not_called()
        self.assertEqual(response.context["location_status"], "needs_confirmation")

    @patch("weather.views.get_weather_by_coords")
    def test_multiple_crops_selection_persists_and_refresh_uses_same_crop(self, weather):
        other = Crop.objects.create(farmer=self.farmer, name="Maize", species="maize", location="0.5, 35.2")
        weather.return_value = observation(timezone.now())
        response = self.client.get(self.url, {"crop": str(other.pk)})
        self.assertContains(response, "Tomatoes")
        self.assertContains(response, "Maize")
        self.assertEqual(weather.call_args.args[:2], (0.5, 35.2))
        self.client.get(self.url, {"refresh": "1"})
        self.assertEqual(weather.call_args.args[:2], (0.5, 35.2))
        self.assertTrue(weather.call_args.kwargs["force_refresh"])
        self.client.get(self.url, {"crop": str(self.crop.pk)})
        self.assertEqual(weather.call_args.args[:2], (-0.30, 36.08))

    @patch("weather.services.resolve_location")
    @patch("weather.views.get_weather_by_coords")
    def test_blank_crop_uses_labeled_registered_farm(self, weather, resolve):
        self.crop.location = " "
        self.crop.save()
        resolve.return_value = ({"name": "Nairobi", "lat": -1.28, "lon": 36.82}, None)
        weather.return_value = observation(timezone.now())
        response = self.client.get(self.url)
        self.assertContains(response, "Registered farm fallback")
        self.assertEqual(resolve.call_args.kwargs["search_name"], "Nairobi")
        weather.assert_not_called()
        self.assertEqual(response.context["location_status"], "needs_confirmation")

    @patch("weather.views.get_weather_by_coords")
    def test_missing_location_never_calls_weather_or_uses_device(self, weather):
        self.crop.location = ""
        self.crop.save()
        self.farmer.town = ""
        self.farmer.save()
        response = self.client.get(self.url)
        self.assertContains(response, "Register a crop growing location")
        weather.assert_not_called()
        capture_automatic_case_weather(self.case)
        self.assertFalse(WeatherContext.objects.filter(diagnosis=self.case).exists())
        context = build_case_context(self.farmer, DiagnosisCase.objects.get(pk=self.case.pk))
        self.assertIsNone(context["weather"])
        self.assertTrue(context["missing"]["weather"])

    @patch("weather.services.geocode_town", return_value=[])
    @patch("weather.views.get_weather_by_coords")
    def test_invalid_crop_and_unresolvable_farm_show_unavailable(self, weather, geocode):
        self.crop.location = "Unknown town"
        self.crop.save()
        response = self.client.get(self.url)
        self.assertContains(response, "Location could not be found")
        weather.assert_not_called()

    @patch("weather.views.get_weather_by_coords")
    @patch("weather.services.geocode_town")
    def test_unresolvable_explicit_crop_never_switches_to_another_farm(self, geocode, weather):
        self.crop.location = "Unresolvable field"
        self.crop.save()
        geocode.side_effect = [[], [{"name": "Nairobi", "lat": -1.28, "lon": 36.82}]]
        weather.return_value = observation(timezone.now())
        response = self.client.get(self.url)
        self.assertEqual(response.context["location_status"], "geocoding_failed")
        weather.assert_not_called()
        self.assertEqual(geocode.call_count, 1)

    @patch("weather.views.get_weather_by_coords", return_value=None)
    def test_provider_failure_has_no_fabricated_numbers(self, weather):
        response = self.client.get(self.url)
        self.assertContains(response, "Weather is currently unavailable")
        self.assertNotContains(response, "°C")
        self.assertNotContains(response, "Current conditions")

    @patch("weather.views.get_weather_by_coords")
    def test_null_measurements_are_not_zero(self, weather):
        weather.return_value = {**observation(timezone.now()), "humidity": None, "precipitation": None, "forecast": [{"date": "tomorrow", "precip": None}]}
        response = self.client.get(self.url)
        self.assertContains(response, "— mm")
        self.assertContains(response, "—%")
        self.assertContains(response, "Observed")
        self.assertContains(response, "Current conditions")
        self.assertContains(response, "3-Day Forecast")

    def test_other_farmers_crop_is_rejected(self):
        farmer = User.objects.create_user(email="other-weather@test.com", password="test")
        crop = Crop.objects.create(farmer=farmer, name="Other", species="maize")
        self.assertEqual(self.client.get(self.url, {"crop": str(crop.pk)}).status_code, 400)

    @patch("weather.views.get_weather_by_coords")
    def test_legacy_device_session_is_ignored(self, weather):
        session = self.client.session
        session["weather_location"] = [-1.28, 36.82, "Nairobi", "device_gps"]
        session.save()
        weather.return_value = observation(timezone.now())
        self.client.get(self.url)
        self.assertEqual(weather.call_args.args[:2], (-0.30, 36.08))

    @patch("weather.views.get_weather_by_coords")
    def test_case_post_cannot_override_registered_crop_or_change_diagnosis(self, weather):
        weather.return_value = observation(timezone.now())
        self.client.post(reverse("weather:capture-case-weather", args=[self.case.pk]), {"location": "Nairobi", "latitude": "-1.28", "longitude": "36.82", "location_source": "device_gps"})
        self.assertEqual(weather.call_args.args[:2], (-0.30, 36.08))
        self.case.refresh_from_db()
        self.assertEqual(self.case.location_source, "browser_geolocation")
        self.assertEqual(self.case.weather_context.location_source, "registered_crop")

    def test_dashboard_has_no_device_location_request(self):
        response = self.client.get(reverse("dashboard"))
        self.assertNotContains(response, "getCurrentPosition")
        self.assertContains(response, "loadWeather()")

    @patch("weather.views.get_weather_by_coords", return_value=None)
    def test_weather_unavailable_is_translated(self, weather):
        for language, text in [("en", "Weather is currently unavailable"), ("sw", "Hali ya hewa haipatikani"), ("am", "የአየር ሁኔታ")]:
            response = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE=language)
            self.assertContains(response, text)


class ProviderReliabilityTests(TestCase):
    def setUp(self):
        cache.clear()

    def provider_response(self, payload):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(payload).encode()
        return response

    def payload(self):
        return {"current": {"time": timezone.now().isoformat(), "temperature_2m": 22, "relative_humidity_2m": 70, "precipitation": 0, "weather_code": 0}, "daily": {"time": ["today", "tomorrow"]}}

    @patch("weather.services.urllib.request.urlopen")
    def test_current_data_and_incomplete_forecast_cached_with_timeout(self, opened):
        opened.return_value = self.provider_response(self.payload())
        first = get_weather_by_coords(1, 2, "Crop")
        self.assertEqual(first["precipitation"], 0)
        self.assertIsNone(first["forecast"][0]["precip"])
        self.assertEqual(get_weather_by_coords(1, 2, "Farm", force_refresh=True)["town"], "Farm")
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(opened.call_args.kwargs["timeout"], 5)

    @patch("weather.services.urllib.request.urlopen")
    def test_timeout_and_api_failure_are_cached_without_values(self, opened):
        for error in [socket.timeout("timeout"), OSError("provider down")]:
            cache.clear()
            opened.reset_mock()
            opened.side_effect = error
            self.assertIsNone(get_weather_by_coords(1, 2, "Crop"))
            self.assertIsNone(get_weather_by_coords(1, 2, "Crop", force_refresh=True))
            self.assertEqual(opened.call_count, 1)

    @patch("weather.services.urllib.request.urlopen")
    def test_old_undated_and_empty_provider_data_rejected(self, opened):
        for current in [{}, {"temperature_2m": 22}, {"time": (timezone.now()-timedelta(days=1)).isoformat(), "temperature_2m": 22}]:
            cache.clear()
            opened.return_value = self.provider_response({"current": current})
            self.assertIsNone(get_weather_by_coords(1, 2, "Crop"))

    @patch("weather.services.urllib.request.urlopen", side_effect=socket.timeout())
    def test_old_cached_observation_not_returned_as_current(self, opened):
        old = observation(timezone.now() - timedelta(days=1))
        current_key, last_key = weather_cache_keys(1,2)
        cache.set(current_key, old, 1800)
        cache.set(last_key, old, 86400)
        self.assertIsNone(get_weather_by_coords(1, 2, "Crop"))

    @patch("weather.services.urllib.request.urlopen")
    def test_invalid_measurements_never_become_fabricated_numbers(self, opened):
        payload = self.payload()
        payload["current"].update(relative_humidity_2m=999, precipitation=-2, wind_speed_10m="unknown")
        opened.return_value = self.provider_response(payload)
        data = get_weather_by_coords(1, 2, "Crop")
        self.assertEqual(data["temperature"], 22)
        self.assertIsNone(data["humidity"])
        self.assertIsNone(data["precipitation"])
        self.assertIsNone(data["wind_speed"])

    @patch("weather.services.urllib.request.urlopen")
    def test_geocoding_success_and_failure_are_cached(self, opened):
        opened.return_value = self.provider_response({"results": [{"name": "Nakuru", "latitude": -0.3, "longitude": 36.08}]})
        self.assertTrue(geocode_town("Nakuru"))
        self.assertTrue(geocode_town("Nakuru"))
        self.assertEqual(opened.call_count, 1)
        cache.clear()
        opened.reset_mock()
        opened.side_effect = socket.timeout()
        self.assertEqual(geocode_town("Nakuru"), [])
        self.assertEqual(geocode_town("Nakuru"), [])
        self.assertEqual(opened.call_count, 1)
