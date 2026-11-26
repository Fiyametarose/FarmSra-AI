"""Geographic search normalization and geographically checked address candidates."""
import hashlib
import json
import logging
import math
import re
import unicodedata
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.cache import cache
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)
MEKELLE = ('Mekelle', "Mek'ele", 'Mekele', 'Meqele')
ADI_HAKI = ('Adi Haki', 'Adi Haqi', 'Adihaki')


class GeocodeResults(list):
    def __init__(self, values=(), unavailable=False):
        super().__init__(values)
        self.unavailable = unavailable


class LocationError(str):
    def __new__(cls, message, code='geocoding_failed'):
        obj = super().__new__(cls, message)
        obj.code = code
        return obj


def canonical(value):
    value = ''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c))
    value = re.sub(r'[^\w]', '', value)
    if value in {'mekelle', 'mekele', 'meqele', 'mekelecity'}:
        return 'mekelle'
    if value in {'adihaki', 'adihaqi'}:
        return 'adihaki'
    return value


def geographic_parts(location):
    """Remove labels and repeated administrative levels; keep the stored address intact."""
    result, seen = [], set()
    for part in location.split(','):
        part = re.sub(r'^\s*(?:my\s+farm|farm|plot|field)\b\s*[:\-]?\s*', '', part, flags=re.I).strip()
        key = canonical(part)
        if key and key not in seen:
            seen.add(key)
            result.append(part)
    return result


def town_options(town, country, region):
    from .services import geocode_town
    variants = MEKELLE if canonical(town) == 'mekelle' else (town,)
    unavailable = False
    for query in variants:
        result = geocode_town(query, country, region)
        unavailable = unavailable or getattr(result, 'unavailable', False)
        if result:
            return result
        if getattr(result, 'unavailable', False):
            return GeocodeResults(unavailable=True)
    return GeocodeResults(unavailable=unavailable)


def distance_km(a, b):
    lat1, lat2 = math.radians(a['lat']), math.radians(b['lat'])
    delta_lat = lat2 - lat1
    delta_lon = math.radians(b['lon'] - a['lon'])
    value = math.sin(delta_lat / 2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(delta_lon/2)**2
    return 6371 * 2 * math.asin(min(1, math.sqrt(value)))


def photon_candidates(query, anchor, country, region):
    """OSM address search. Never accept a POI as an exact farm address."""
    key = 'weather_photon_' + hashlib.sha256(repr((query, country, region, anchor['lat'], anchor['lon'])).encode()).hexdigest()
    cached = cache.get(key)
    if cached is not None:
        return cached
    # At most three serial queries per address lookup, cached and then persisted.
    # No autocomplete or bulk requests. A configurable endpoint supports self hosting.
    params = {'q': query, 'limit': 5, 'lang': 'en', 'lat': anchor['lat'], 'lon': anchor['lon']}
    url = getattr(settings, 'WEATHER_ADDRESS_GEOCODER_URL', 'https://photon.komoot.io/api/')
    logger.info('Geocode request provider=Photon query=%s', json.dumps(query[:200], ensure_ascii=True))
    try:
        request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers={'User-Agent': 'FarmSraAI/1.0 registered-location-weather', 'Accept': 'application/json'})
        with urllib.request.urlopen(request, timeout=getattr(settings, 'WEATHER_REQUEST_TIMEOUT_SECONDS', 5)) as response:
            payload = json.load(response)
            status = response.status
        accepted = []
        for feature in payload.get('features', []):
            props = feature.get('properties', {})
            coordinates = feature.get('geometry', {}).get('coordinates', [])
            if len(coordinates) != 2 or props.get('countrycode', '').upper() != (country or '').upper():
                continue
            try:
                point = {'lat': float(coordinates[1]), 'lon': float(coordinates[0])}
                from .services import valid_coordinates
                if not valid_coordinates(point['lat'], point['lon']) or distance_km(anchor, point) > 15:
                    continue
            except (TypeError, ValueError):
                continue
            # An administrative/place feature must agree with the verified town anchor.
            city = props.get('city', '')
            if city and canonical(city) != canonical(anchor['name']):
                continue
            if props.get('osm_key') != 'place' or props.get('osm_value') not in {'neighbourhood', 'suburb', 'quarter', 'village', 'hamlet'}:
                continue
            wanted = {canonical(part) for part in geographic_parts(query)}
            if canonical(props.get('name', '')) not in wanted:
                continue
            accepted.append({**point, 'name': props['name'], 'precision': 'neighbourhood', 'provider': 'Photon / OpenStreetMap'})
        result = GeocodeResults(accepted)
        logger.info('Geocode response provider=Photon http_status=%s returned=%s accepted=%s', status, len(payload.get('features', [])), len(accepted))
    except Exception as exc:
        # No raw HTTP bodies, headers, credentials, user identifiers or arbitrary error text.
        logger.warning('Geocode failure provider=Photon error_type=%s http_status=%s', type(exc).__name__, getattr(exc, 'code', None))
        result = GeocodeResults(unavailable=True)
    cache.set(key, result, 86400 if result else 60)
    return result


def resolve_hierarchical_address(location, country_code=None, region=None, town_hint=None):
    from .services import COUNTRY_CODES, normalize_region
    parts = geographic_parts(location)
    country = COUNTRY_CODES.get(parts[-1].casefold(), country_code) if parts else country_code
    if parts and (parts[-1].casefold() in COUNTRY_CODES):
        parts = parts[:-1]
    expected_region = parts[-1] if len(parts) >= 3 else region
    places = parts[:-1] if len(parts) >= 3 else parts
    town = next((part for part in places if canonical(part) == 'mekelle'), None)
    if not town:
        town = town_hint or (places[-1] if places else '')
    options = town_options(town, country, expected_region)
    if len(options) != 1:
        if getattr(options, 'unavailable', False):
            return None, LocationError(_('Geocoding service is temporarily unavailable. Your registered location has been kept. Select your farm on the map or try again later.'), 'geocoding_unavailable')
        return None, LocationError(_('The address could not be resolved precisely. Select your farm on the map.'))
    anchor = dict(options[0])
    from .services import valid_coordinates
    try:
        anchor['lat'], anchor['lon'] = float(anchor['lat']), float(anchor['lon'])
        if not valid_coordinates(anchor['lat'], anchor['lon']):
            raise ValueError('Invalid anchor')
    except (KeyError, TypeError, ValueError):
        return None, _('The address could not be resolved precisely. Select your farm on the map.')
    # Require country/region agreement even when a provider mock/cached payload is malformed.
    if country and anchor.get('country_code', country).upper() != country.upper():
        return None, _('The address could not be resolved precisely. Select your farm on the map.')
    if expected_region and normalize_region(anchor.get('admin1', '')) != normalize_region(expected_region):
        return None, _('The address could not be resolved precisely. Select your farm on the map.')
    # Try neighborhood spelling variants. Keep requests bounded; a verified town remains
    # explicitly approximate if OSM has only landmarks or no exact neighborhood feature.
    neighbourhood = next((part for part in places if canonical(part) == 'adihaki'), None)
    queries = [', '.join(geographic_parts(location))]
    if neighbourhood:
        queries += [f'{variant}, {town}, {expected_region or ""}, {country or ""}' for variant in ADI_HAKI[:2]]
    for query in dict.fromkeys(queries[:3]):
        candidates = photon_candidates(query, anchor, country, expected_region)
        if len(candidates) == 1:
            return candidates[0], None
        if getattr(candidates, 'unavailable', False):
            break
    return {**anchor, 'precision': 'town', 'provider': 'Open-Meteo geocoding'}, None
