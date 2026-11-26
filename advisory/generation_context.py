"""Farmer-readable generation inputs, separate from stored evidence and chatbot context."""
from copy import deepcopy
import math
import re
from weather.presentation import WEATHER_UNITS, observation_label

PRESENTATION_POLICY = 'explicit-weather-units-local-time-percent-v1'


def confidence_label(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not 0 <= value <= 1:
        return None
    return f'{value * 100:.1f}%'


def generation_context(context, language):
    """Convert a copy for Gemini; raw probabilities and UTC remain in stored snapshots."""
    result = deepcopy(context or {})
    def prepare(node, zone='UTC'):
        if isinstance(node, list):
            return [prepare(value, zone) for value in node]
        if not isinstance(node, dict):
            return node
        zone = node.get('timezone', zone)
        for key, value in list(node.items()):
            if key in {'confidence', 'confidence_threshold', 'probability'}:
                node[key] = confidence_label(value)
            elif key in {'observed_at', 'assessed_at', 'created_at', 'status_changed_at'} and isinstance(value, str):
                node[key] = observation_label(value, zone, language)
            elif isinstance(value, (dict, list)):
                node[key] = prepare(value, zone)
        return node
    result = prepare(result, result.get('display_timezone', 'UTC'))
    weather = result.get('weather')
    if weather:
        weather['units'] = dict(WEATHER_UNITS)
        weather['wind_speed_unit'] = 'km/h'
        weather['observation_kind'] = 'saved observation, not live weather'
        # Earlier observations are also stored in the same canonical units.
        for previous in weather.get('previous_observations', []):
            previous['units'] = dict(WEATHER_UNITS)
    return result


def weather_output_is_consistent(sections, context):
    """Reject raw machine timestamps and wind numbers with contradictory unit labels."""
    text = ' '.join(value for value in sections.values() if isinstance(value, str))
    if re.search(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})', text):
        return False
    if re.search(r'\b\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})\b', text):
        return False
    if re.search(r'(?:confidence|probability|threshold|uwezekano|uhakika|እርግጠኝነት|ዕድል|እድል)[^.!?።]{0,50}?\b[01][.,]\d+\b(?!\s*%)', text, re.I):
        return False
    weather = (context or {}).get('weather')
    if not weather or weather.get('wind_speed') is None:
        return True
    expected = weather['wind_speed']
    for match in re.finditer(r'(?<![\d.])(\d+(?:[.,]\d+)?)\s*(km/h|m/s)\b', text):
        value = float(match[1].replace(',', '.'))
        if match[2] == 'm/s':
            value *= 3.6
        if abs(value-expected) > (.181 if match[2] == 'm/s' else .051):
            return False
    return True
