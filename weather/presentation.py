"""Explicit weather units and local observation labels; saved history stays untouched."""
from datetime import datetime
from zoneinfo import ZoneInfo
from django.utils import timezone, translation
from django.utils.dateparse import parse_datetime
from django.utils.formats import date_format


WEATHER_UNITS = {'temperature': '°C', 'humidity': '%', 'precipitation': 'mm', 'wind_speed': 'km/h'}
COUNTRY_TIMEZONES = {'ET':'Africa/Addis_Ababa', 'KE':'Africa/Nairobi', 'RW':'Africa/Kigali',
                     'SO':'Africa/Mogadishu', 'SS':'Africa/Juba', 'TZ':'Africa/Dar_es_Salaam',
                     'UG':'Africa/Kampala'}


def case_timezone(case):
    snapshot = case.growing_location_snapshot or {}
    country = snapshot.get('country')
    if not snapshot.get('version') and case.registered_crop:
        crop = case.registered_crop
        country = crop.farm.country if crop.farm_id else crop.country
    return COUNTRY_TIMEZONES.get(country, 'UTC')


def observation_label(value, zone='UTC', language='en'):
    moment = value if isinstance(value, datetime) else parse_datetime(value or '')
    if moment is None:
        return None
    if timezone.is_naive(moment):
        # A timestamp without its offset is not a verified observation time.
        return None
    local = moment.astimezone(ZoneInfo(zone))
    with translation.override(language):
        return date_format(local, 'd M Y, H:i T')


def wind_in_kmh(value, unit='km/h'):
    """Normalize the provider's declared units, never relabel an unconverted value."""
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        return None
    factor = {'km/h':1, 'kmh':1, 'm/s':3.6, 'ms':3.6, 'mph':1.609344, 'kn':1.852}.get(unit)
    return value * factor if factor is not None else None
