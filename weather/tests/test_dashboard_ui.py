from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation

from crops.models import Crop
from users.models import User
from weather.tests.test_dashboard import observation


class DashboardWeatherLanguageTests(TestCase):
    languages = {
        'en': ('Weather location', 'Current conditions', 'Weather is currently unavailable'),
        'sw': ('Mahali pa hali ya hewa', 'Hali ya sasa', 'Hali ya hewa haipatikani'),
        'am': ('የአየር ሁኔታ አካባቢ', 'ወቅታዊ የአየር ሁኔታ', 'የአየር ሁኔታ አሁን አይገኝም'),
    }

    def setUp(self):
        self.farmer = User.objects.create_user(email='weather-ui@test.com', password='test')
        self.crop = Crop.objects.create(farmer=self.farmer, name='Tomatoes', species='tomato', location='-0.30, 36.08')
        self.client.force_login(self.farmer)

    def assert_clean_utf8(self, response):
        self.assertIn('charset=utf-8', response['Content-Type'])
        html = response.content.decode('utf-8', errors='strict')
        self.assertNotRegex(html, r'\?{2,}|\ufffd|\{%|\{\{')
        return html

    def test_dashboard_shell_in_all_languages(self):
        for lang in self.languages:
            with self.subTest(language=lang):
                response = self.client.get(reverse('dashboard'), HTTP_ACCEPT_LANGUAGE=lang)
                html = self.assert_clean_utf8(response)
                self.assertContains(response, f'<html lang="{lang}">')
                self.assertNotIn('dashboard_botanical.png', html)
                self.assertIn('Noto+Sans+Ethiopic', html)
                self.assertIn('id="weather-container"', html)
                for route in ('crop-list', 'history', 'notifications:inbox', 'guidance-index', 'agricultural-experts'):
                    self.assertIn(reverse(route), html)
                with translation.override(lang):
                    self.assertIn(translation.gettext('Loading weather...'), html)

    @patch('weather.views.get_weather_by_coords')
    def test_current_summary_in_all_languages(self, weather):
        weather.return_value = observation(timezone.now())
        for lang, (selector, current, _) in self.languages.items():
            with self.subTest(language=lang):
                response = self.client.get(reverse('weather:widget'), HTTP_ACCEPT_LANGUAGE=lang)
                html = self.assert_clean_utf8(response)
                self.assertIn(selector, html)
                self.assertIn(current, html)
                self.assertEqual(html.count(self.crop.location), 1)
                self.assertIn('class="weather-selector"', html)
                self.assertIn('22.0', html)
                self.assertIn('°C', html)
                self.assertIn('70%', html)
                self.assertIn('1.0 mm', html)
                self.assertEqual(weather.call_args.args[:2], (-0.3, 36.08))

    @patch('weather.views.get_weather_by_coords', return_value=None)
    def test_provider_unavailable_in_all_languages(self, weather):
        for lang, (_, _, unavailable) in self.languages.items():
            with self.subTest(language=lang):
                response = self.client.get(reverse('weather:widget'), HTTP_ACCEPT_LANGUAGE=lang)
                html = self.assert_clean_utf8(response)
                self.assertIn(unavailable, html)
                self.assertIn('role="status"', html)
                self.assertNotIn('weather-temperature', html)

    def test_missing_location_in_all_languages(self):
        self.crop.location = ''
        self.crop.save()
        for lang in self.languages:
            with self.subTest(language=lang), translation.override(lang):
                response = self.client.get(reverse('weather:widget'), HTTP_ACCEPT_LANGUAGE=lang)
                html = self.assert_clean_utf8(response)
                self.assertIn(translation.gettext('Register a crop growing location or a farm town to view weather.'), html)

    def test_weather_amharic_translations_contain_ethiopic_characters(self):
        keys = ['Weather location', 'Current conditions', 'Registered farm',
                'Registered farm fallback', 'Weather can influence disease risk but cannot confirm a disease.',
                'Weather is currently unavailable for this registered location. Try again later.']
        with translation.override('am'):
            for key in keys:
                text = translation.gettext(key)
                self.assertRegex(text, r'[\u1200-\u137f]')
                self.assertNotRegex(text, r'\?{2,}|\ufffd')

    def test_widget_utf8_source_and_ethiopic_font(self):
        root = Path(settings.BASE_DIR)
        template = (root / 'weather/templates/weather/widget.html').read_text(encoding='utf-8')
        self.assertIn('°C', template)
        self.assertNotIn('?C', template)
        css = (root / 'static/css/app.css').read_text(encoding='utf-8')
        self.assertIn('html[lang="am"] select', css)
        self.assertIn('"Noto Sans Ethiopic", "Nyala"', css)
