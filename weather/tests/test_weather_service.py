from django.test import TestCase, Client, TransactionTestCase, override_settings
from django.urls import reverse
from unittest.mock import patch, MagicMock
from users.models import User
import socket
import json
from django.core.cache import cache
from django.utils import timezone
from datetime import timedelta, timezone as datetime_timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.db import close_old_connections

from diagnoses.models import DiagnosisCase
from weather.models import WeatherContext
from weather.services import resolve_location, weather_observed_at
from weather.views import persist_weather_snapshot

class WeatherTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.farmer = User.objects.create_user(
            email="farmer@test.com",
            password="test",
            role=User.Role.FARMER,
            town="Eldoret",
            country="KE",
            region="Uasin Gishu"
        )
        self.expert = User.objects.create_user(
            email="expert@test.com",
            password="test",
            role=User.Role.EXPERT
        )
        self.case = DiagnosisCase.objects.create(
            farmer=self.farmer,
            crop="tomato",
            image="cases/test.jpg",
            location="Eldoret",
        )

    def test_weather_requires_login(self):
        response = self.client.get(reverse('weather:widget'))
        self.assertEqual(response.status_code, 302)

    def test_weather_requires_farmer_role(self):
        self.client.force_login(self.expert)
        response = self.client.get(reverse('weather:widget'))
        self.assertEqual(response.status_code, 403)


    @patch("weather.views.get_weather_by_coords")
    @patch("weather.services.resolve_location")
    def test_case_snapshot_is_persisted_and_initial_capture_is_idempotent(self, mock_resolve, mock_weather):
        mock_resolve.return_value = ({"name": "Eldoret", "lat": 0.5, "lon": 35.2, "precision": "farm"}, None)
        mock_weather.return_value = {
            "provider": "Open-Meteo", "timestamp": timezone.now().isoformat(),
            "temperature": 22.0, "humidity": 70, "precipitation": 1.0,
            "wind_speed": 8.0, "condition": "Rain", "weather_code": 61,
        }
        self.client.force_login(self.farmer)
        url = reverse("weather:capture-case-weather", args=[self.case.id])
        self.client.post(url)
        snapshot = WeatherContext.objects.get(diagnosis=self.case)
        self.client.post(url, {"location": "Different Town"})
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.location_name, self.farmer.farm_location)
        self.assertEqual(mock_weather.call_count, 1)

    @patch("weather.views.get_weather_by_coords", return_value=None)
    @patch("weather.services.resolve_location")
    def test_failed_provider_does_not_create_snapshot(self, mock_resolve, mock_weather):
        mock_resolve.return_value = ({"name": "Eldoret", "lat": 0.5, "lon": 35.2, "precision": "farm"}, None)
        self.client.force_login(self.farmer)
        self.client.post(reverse("weather:capture-case-weather", args=[self.case.id]))
        self.assertFalse(WeatherContext.objects.filter(diagnosis=self.case).exists())
        self.assertTrue(DiagnosisCase.objects.filter(id=self.case.id).exists())

    def test_other_farmer_cannot_capture_case_weather(self):
        other = User.objects.create_user(email="other@test.com", password="test", role=User.Role.FARMER)
        self.client.force_login(other)
        response = self.client.post(reverse("weather:capture-case-weather", args=[self.case.id]))
        self.assertEqual(response.status_code, 404)

    @patch("weather.services.geocode_town")
    def test_ambiguous_location_is_not_silently_selected(self, mock_geocode):
        mock_geocode.return_value = [
            {"name": "Town A", "lat": 1, "lon": 2},
            {"name": "Town B", "lat": 3, "lon": 4},
        ]
        resolved, error = resolve_location("Town")
        self.assertIsNone(resolved)
        self.assertIn("ambiguous", str(error).lower())

    @patch("weather.services.geocode_town")
    def test_multi_part_location_uses_town_region_and_country(self, mock_geocode):
        mock_geocode.return_value = [
            {"name": "Eldoret", "admin1": "Uasin Gishu", "country": "Kenya", "lat": 0.5, "lon": 35.2}
        ]
        resolved, error = resolve_location("Eldoret, Uasin Gishu County, Kenya")
        self.assertIsNone(error)
        self.assertEqual(resolved["name"], "Eldoret")
        mock_geocode.assert_called_once_with("Eldoret", "KE", "Uasin Gishu County")

    @patch("weather.services.geocode_town")
    def test_structured_profile_uses_town_not_first_address_component(self, mock_geocode):
        mock_geocode.return_value = [
            {"name": "Eldoret", "admin1": "Uasin Gishu", "country": "Kenya", "lat": 0.5, "lon": 35.2}
        ]
        location = "Kapsoya, Eldoret, Kimumu Ward, Uasin Gishu, Kenya"
        resolved, error = resolve_location(
            location,
            country_code="KE",
            region="Uasin Gishu",
            search_name="Eldoret",
        )
        self.assertIsNone(error)
        self.assertEqual(resolved["name"], "Eldoret")
        mock_geocode.assert_called_once_with("Eldoret", "KE", "Uasin Gishu")

    def test_malformed_coordinate_pair_is_not_geocoded_as_a_place(self):
        resolved, error = resolve_location("1.25, not-a-longitude")
        self.assertIsNone(resolved)
        self.assertIn("malformed", str(error).lower())

    def test_provider_local_observation_uses_provider_utc_offset(self):
        observed_at = weather_observed_at({
            "timestamp": "2026-10-29T10:00",
            "utc_offset_seconds": 3 * 3600,
        })
        self.assertEqual(observed_at.isoformat(), "2026-10-29T10:00:00+03:00")
        self.assertEqual(
            observed_at.astimezone(datetime_timezone.utc).isoformat(),
            "2026-10-29T07:00:00+00:00",
        )

    def test_naive_provider_time_without_offset_is_rejected(self):
        self.assertIsNone(weather_observed_at({"timestamp": "2026-10-29T10:00"}))

    @override_settings(CASE_WEATHER_AUTO_CAPTURE_MAX_AGE_MINUTES=30)
    @patch("weather.views.get_weather_by_coords")
    def test_old_case_rejects_automatic_current_weather_capture(self, mock_weather):
        DiagnosisCase.objects.filter(id=self.case.id).update(
            status=DiagnosisCase.Status.COMPLETED,
            updated_at=timezone.now() - timedelta(days=2),
        )
        self.case.refresh_from_db()
        self.client.force_login(self.farmer)
        response = self.client.post(
            reverse("weather:capture-case-weather", args=[self.case.id]),
            {"capture_mode": "automatic"},
        )
        self.assertRedirects(response, reverse("case-detail", args=[self.case.id]))
        mock_weather.assert_not_called()
        self.assertFalse(WeatherContext.objects.filter(diagnosis=self.case).exists())
        detail = self.client.get(reverse("case-detail", args=[self.case.id]))
        self.assertContains(detail, "The growing location is saved, but verified weather coordinates are unavailable.")
        self.assertNotContains(detail, "sessionStorage.setItem")

    @patch("weather.views.get_weather_by_coords", return_value=None)
    @patch("weather.services.resolve_location")
    def test_failed_correction_preserves_location_and_existing_snapshot(self, mock_resolve, mock_weather):
        snapshot = WeatherContext.objects.create(
            diagnosis=self.case, location_name="Eldoret", location_source="explicit",
            latitude=0.5, longitude=35.2, provider="Open-Meteo",
            observed_at=timezone.now(), temperature=22,
        )
        mock_resolve.return_value = ({"name": "Kitale", "lat": 1.0, "lon": 35.0, "precision": "farm"}, None)
        self.client.force_login(self.farmer)
        self.client.post(
            reverse("weather:capture-case-weather", args=[self.case.id]),
            {"location": "Kitale, Trans Nzoia, Kenya", "replace": "1"},
        )
        self.case.refresh_from_db()
        snapshot.refresh_from_db()
        self.assertEqual(self.case.location, "Eldoret")
        self.assertEqual(snapshot.location_name, "Eldoret")
        self.assertEqual(snapshot.temperature, 22)


class ConcurrentWeatherCaptureTests(TransactionTestCase):
    reset_sequences = True

    def test_concurrent_initial_capture_keeps_one_snapshot(self):
        farmer = User.objects.create_user(
            email="concurrent-weather@test.com", password="test", role=User.Role.FARMER
        )
        case = DiagnosisCase.objects.create(
            farmer=farmer, crop="tomato", image="cases/concurrent.jpg", location="Eldoret"
        )
        barrier = Barrier(2)

        def capture(temperature):
            close_old_connections()
            try:
                thread_case = DiagnosisCase.objects.get(id=case.id)
                barrier.wait()
                return persist_weather_snapshot(thread_case, {
                    "location_name": "Eldoret", "location_source": "explicit",
                    "latitude": 0.5, "longitude": 35.2, "provider": "Open-Meteo",
                    "observed_at": timezone.now(), "temperature": temperature,
                })
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(capture, [20, 21]))

        self.assertEqual(WeatherContext.objects.filter(diagnosis=case).count(), 1)
        self.assertEqual(sum(1 for _, created in results if created), 1)
