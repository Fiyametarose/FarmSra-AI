import urllib.request
import urllib.parse
import json
import logging
import math
import hashlib
from datetime import timedelta, timezone as datetime_timezone
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _, gettext_noop
from .geocoding import GeocodeResults, LocationError, geographic_parts, town_options, resolve_hierarchical_address

logger = logging.getLogger(__name__)

REFRESH_MIN_INTERVAL = timedelta(seconds=60)
LAST_GOOD_TTL = 7 * 24 * 3600

COUNTRY_CODES = {
    "ethiopia": "ET",
    "et": "ET",
    "kenya": "KE",
    "ke": "KE",
    "rwanda": "RW",
    "rw": "RW",
    "somalia": "SO",
    "so": "SO",
    "south sudan": "SS",
    "ss": "SS",
    "tanzania": "TZ",
    "tz": "TZ",
    "uganda": "UG",
    "ug": "UG",
}


def normalize_region(value):
    words = (value or "").casefold().replace("-", " ").split()
    return " ".join(word for word in words if word not in {"county", "region", "state"})

def geocode_town(town, country_code=None, region=None):
    key = 'weather_geo_' + hashlib.sha256(repr((town, country_code, region)).encode()).hexdigest()
    cached = cache.get(key)
    if cached is not None:
        return cached
    result = _geocode_town(town, country_code, region)
    cache.set(key, result, 86400 if result else 60)
    return result


def _geocode_town(town, country_code=None, region=None):
    if not town:
        return []

    try:
        params = {'name': town, 'count': 10, 'format': 'json'}
        if country_code:
            params['countryCode'] = country_code
        geo_url = 'https://geocoding-api.open-meteo.com/v1/search?' + urllib.parse.urlencode(params)
        logger.info('Geocode request provider=Open-Meteo query=%s country=%s region=%s', json.dumps(town[:200]), country_code, json.dumps((region or '')[:100]))
        req = urllib.request.Request(geo_url, headers={'User-Agent': 'FarmSra AI'})
        with urllib.request.urlopen(req, timeout=getattr(settings, "WEATHER_REQUEST_TIMEOUT_SECONDS", 5)) as response:
            geo_data = json.loads(response.read().decode())
            logger.info('Geocode response provider=Open-Meteo http_status=%s returned=%s', response.status, len(geo_data.get('results', [])))

        results = geo_data.get('results', [])
        options = []
        for r in results:
            if country_code and r.get('country_code', '').upper() != country_code.upper():
                continue
            options.append({
                'id': r.get('id'),
                'name': r.get('name'),
                'admin1': r.get('admin1', ''),
                'country': r.get('country', ''),
                'country_code': r.get('country_code', ''),
                'feature_code': r.get('feature_code', ''),
                'lat': r.get('latitude'),
                'lon': r.get('longitude'),
            })

        if region:
            expected_region = normalize_region(region)
            region_matches = [
                option for option in options
                if normalize_region(option['admin1']) == expected_region
            ]
            return region_matches
        return options
    except Exception as e:
        logger.warning('Geocode failure provider=Open-Meteo error_type=%s http_status=%s', type(e).__name__, getattr(e, 'code', None))
        return GeocodeResults(unavailable=True)

def weather_fetched_at(data):
    return parse_datetime((data or {}).get("fetched_at") or "")


def weather_is_stale(data):
    """True when the data is a retained earlier observation or older than the stale limit."""
    if not data:
        return False
    if data.get("stale"):
        return True
    fetched_at = weather_fetched_at(data)
    if fetched_at is None:
        return False
    limit = timedelta(minutes=getattr(settings, "WEATHER_STALE_AFTER_MINUTES", 60))
    return timezone.now() - fetched_at > limit


def weather_request_parameters(lat, lon):
    return {'latitude':float(lat), 'longitude':float(lon),
            'current':'temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code',
            'daily':'weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum',
            'timezone':'auto', 'forecast_days':4, 'temperature_unit':'celsius',
            'wind_speed_unit':'kmh', 'precipitation_unit':'mm'}


def weather_cache_keys(lat, lon, now=None):
    params = weather_request_parameters(lat, lon)
    signature = hashlib.sha256(json.dumps({'provider':'https://api.open-meteo.com/v1/forecast', 'parameters':params}, sort_keys=True).encode()).hexdigest()
    window = int((now or timezone.now()).timestamp()) // settings.WEATHER_CACHE_SECONDS
    return f'weather:v5:{signature}:{window}', f'weather:last:v5:{signature}'


def get_weather_by_coords(lat, lon, name, force_refresh=False, allow_stale=False):
    """Fetch current weather using the configured short cache and refresh interval.

    force_refresh respects the configured minimum interval. allow_stale returns the last
    successful observation, flagged stale, when the provider fails; case capture never uses it.
    """
    lat, lon = float(lat), float(lon)
    if not valid_coordinates(lat, lon):
        return None
    cache_key, last_key = weather_cache_keys(lat, lon)
    cached = cache.get(cache_key)
    if force_refresh and cached is None:
        last = cache.get(last_key)
        fetched = weather_fetched_at(last)
        if fetched and timezone.now()-fetched < timedelta(seconds=settings.WEATHER_REFRESH_MIN_SECONDS):
            cached = last
    if cached:
        fetched_at = weather_fetched_at(cached)
        recently_fetched = fetched_at is not None and timezone.now() - fetched_at < timedelta(seconds=settings.WEATHER_REFRESH_MIN_SECONDS)
        observed = weather_observed_at(cached)
        current_enough = observed is not None and abs(timezone.now() - observed) <= timedelta(minutes=getattr(settings, "WEATHER_STALE_AFTER_MINUTES", 60))
        if current_enough and (not force_refresh or recently_fetched):
            return {**cached, "town": name, 'cached': True, 'refresh_limited': bool(force_refresh and recently_fetched)}

    def failed():
        cache.set(cache_key + "_failed", True, 60)
        last = cache.get(last_key) if allow_stale else None
        return {**last, "stale": True, "town": name} if last else None

    if cache.get(cache_key + "_failed"):
        last = cache.get(last_key) if allow_stale else None
        return {**last, "stale": True, "town": name} if last else None

    try:
        weather_url = 'https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(weather_request_parameters(lat, lon))
        req = urllib.request.Request(weather_url, headers={'User-Agent': 'FarmSra AI'})
        with urllib.request.urlopen(req, timeout=getattr(settings, "WEATHER_REQUEST_TIMEOUT_SECONDS", 5)) as response:
            weather_data = json.loads(response.read().decode())

        current = weather_data.get('current', {})
        daily = weather_data.get('daily', {})
        if not current:
            return failed()

        wmo_codes = {
            0: gettext_noop("Clear sky"), 1: gettext_noop("Mainly clear"), 2: gettext_noop("Partly cloudy"), 3: gettext_noop("Overcast"),
            45: gettext_noop("Fog"), 48: gettext_noop("Depositing rime fog"),
            51: gettext_noop("Light drizzle"), 53: gettext_noop("Moderate drizzle"), 55: gettext_noop("Dense drizzle"),
            56: gettext_noop("Light freezing drizzle"), 57: gettext_noop("Dense freezing drizzle"),
            61: gettext_noop("Slight rain"), 63: gettext_noop("Moderate rain"), 65: gettext_noop("Heavy rain"),
            66: gettext_noop("Light freezing rain"), 67: gettext_noop("Heavy freezing rain"),
            71: gettext_noop("Slight snow"), 73: gettext_noop("Moderate snow"), 75: gettext_noop("Heavy snow"),
            77: gettext_noop("Snow grains"),
            80: gettext_noop("Slight rain showers"), 81: gettext_noop("Moderate rain showers"), 82: gettext_noop("Violent rain showers"),
            85: gettext_noop("Slight snow showers"), 86: gettext_noop("Heavy snow showers"),
            95: gettext_noop("Thunderstorm"),
            96: gettext_noop("Thunderstorm with slight hail"), 99: gettext_noop("Thunderstorm with heavy hail")
        }

        def daily_value(key, index):
            values = daily.get(key) or []
            return values[index] if index < len(values) else None

        def measurement(value, minimum=None, maximum=None):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                return None
            if (minimum is not None and value < minimum) or (maximum is not None and value > maximum):
                return None
            return value

        forecast = []
        if 'time' in daily:
            for i in range(1, min(4, len(daily['time']))):
                forecast.append({
                    'date': daily['time'][i],
                    'temp_max': measurement(daily_value('temperature_2m_max', i)),
                    'temp_min': measurement(daily_value('temperature_2m_min', i)),
                    'precip': measurement(daily_value('precipitation_sum', i), minimum=0),
                    'condition': wmo_codes.get(daily_value('weather_code', i), gettext_noop("Unknown"))
                })

        data = {
            'temperature': current.get('temperature_2m'),
            'humidity': current.get('relative_humidity_2m'),
            'precipitation': current.get('precipitation'),
            'wind_speed': current.get('wind_speed_10m'),
            'condition': wmo_codes.get(current.get('weather_code'), gettext_noop("Unknown")),
            'weather_code': current.get('weather_code'),
            'town': name,
            'forecast': forecast,
            'provider': 'Open-Meteo',
            'timestamp': current.get('time', weather_data.get('current_weather', {}).get('time', '')),
            'utc_offset_seconds': weather_data.get('utc_offset_seconds'),
            'timezone': weather_data.get('timezone', ''),
            'timezone_abbreviation': weather_data.get('timezone_abbreviation', ''),
            'fetched_at': timezone.now().isoformat(),
        }
        observed = weather_observed_at(data)
        if observed is None or abs(timezone.now() - observed) > timedelta(minutes=getattr(settings, "WEATHER_STALE_AFTER_MINUTES", 60)):
            return failed()
        data["temperature"] = measurement(data["temperature"])
        data["humidity"] = measurement(data["humidity"], 0, 100)
        data["precipitation"] = measurement(data["precipitation"], minimum=0)
        from .presentation import wind_in_kmh, WEATHER_UNITS
        data['wind_speed'] = wind_in_kmh(data['wind_speed'], weather_data.get('current_units', {}).get('wind_speed_10m', 'km/h'))
        data['units'] = dict(WEATHER_UNITS)
        if all(data[field] is None for field in ("temperature", "humidity", "precipitation", "wind_speed")):
            return failed()
        shared_data = {field:value for field,value in data.items() if field != 'town'}
        cache.set(cache_key, shared_data, settings.WEATHER_CACHE_SECONDS)
        cache.set(last_key, shared_data, LAST_GOOD_TTL)
        return {**data, 'cached': False, 'refresh_limited': False}

    except Exception as e:
        import socket
        reason = getattr(e, 'reason', e)
        cache.set(cache_key + '_failure_reason',
                  'provider_timeout' if isinstance(reason, (TimeoutError, socket.timeout)) else 'provider_failure', 60)
        logger.warning('Weather failure provider=Open-Meteo error_type=%s http_status=%s', type(e).__name__, getattr(e, 'code', None))
        return failed()


def valid_coordinates(latitude, longitude):
    return (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    )


def resolve_location(location, country_code=None, region=None, search_name=None):
    location = (location or "").strip()
    if not location:
        return None, _("Location is unavailable. Enter the case location and try again.")

    parts = geographic_parts(location)
    if len(parts) >= 4 and not search_name:
        return resolve_hierarchical_address(location, country_code, region, search_name)
    if len(parts) == 2:
        numeric_values = []
        for part in parts:
            try:
                numeric_values.append(float(part))
            except ValueError:
                numeric_values.append(None)
        if all(value is not None for value in numeric_values):
            latitude, longitude = numeric_values
            if valid_coordinates(latitude, longitude):
                return {
                    "name": location,
                    "lat": latitude,
                    "lon": longitude,
                    "precision": "farm",
                    "coordinate_source": "address_coordinates",
                }, None
            return None, _("The supplied coordinates are invalid.")
        if any(value is not None for value in numeric_values):
            return None, _("The coordinate pair is malformed. Enter latitude and longitude as numbers.")

    searchable_place = search_name or (parts[0] if parts else location)
    place_parts = [] if search_name else parts[1:]
    parsed_country_code = country_code
    if place_parts:
        country_hint = COUNTRY_CODES.get(place_parts[-1].casefold())
        if not country_hint and len(place_parts[-1]) == 2 and place_parts[-1].isalpha():
            country_hint = place_parts[-1].upper()
        if country_hint:
            parsed_country_code = country_hint
            place_parts = place_parts[:-1]
        elif len(place_parts) >= 2:
            return None, _("The country in this location was not recognized. Enter a country name or two-letter country code.")
    parsed_region = place_parts[0] if place_parts else region

    options = town_options(searchable_place, parsed_country_code, parsed_region)
    if not options:
        if getattr(options, 'unavailable', False):
            return None, LocationError(_("Geocoding service is temporarily unavailable. Your registered location has been kept. Select your farm on the map or try again later."), 'geocoding_unavailable')
        return None, _("Location could not be found. Check the case location and try again.")
    if len(options) != 1:
        return None, _("Location is ambiguous. Enter a more specific town, region, and country.")
    option = options[0]
    try:
        latitude = float(option["lat"])
        longitude = float(option["lon"])
    except (KeyError, TypeError, ValueError):
        return None, _("The supplied coordinates are invalid.")
    if not valid_coordinates(latitude, longitude):
        return None, _("The supplied coordinates are invalid.")
    option["lat"] = latitude
    option["lon"] = longitude
    option.setdefault('precision', 'town')
    return option, None


def weather_observed_at(weather_data):
    observed_at = parse_datetime(weather_data.get("timestamp", ""))
    if observed_at is None:
        return None
    if timezone.is_naive(observed_at):
        try:
            utc_offset_seconds = int(weather_data["utc_offset_seconds"])
        except (KeyError, TypeError, ValueError):
            return None
        if not -18 * 3600 <= utc_offset_seconds <= 18 * 3600:
            return None
        observed_at = observed_at.replace(
            tzinfo=datetime_timezone(timedelta(seconds=utc_offset_seconds))
        )
    return observed_at


def case_weather_values(data, resolved, source):
    return {
        "location_precision": resolved.get('precision', ''),
        "coordinate_source": resolved.get('coordinate_source', 'geocoded'),
        "location_name": resolved["name"],
        "location_source": source,
        "latitude": resolved["lat"],
        "longitude": resolved["lon"],
        "provider": data["provider"],
        "observed_at": weather_observed_at(data),
        "temperature": data.get("temperature"),
        "humidity": data.get("humidity"),
        "precipitation": data.get("precipitation"),
        "wind_speed": data.get("wind_speed"),
        "condition": data.get("condition", ""),
        "weather_code": data.get("weather_code"),
        "forecast": data.get("forecast", []),
    }


def persist_weather_snapshot(case, values, replace=False):
    """Save the latest observation in WeatherContext and append it to the case history."""
    from .models import WeatherContext, WeatherSnapshot

    created = False
    with transaction.atomic():
        context = None
        if replace:
            context = WeatherContext.objects.select_for_update().filter(diagnosis=case).first()
            if context:
                for field, value in values.items():
                    setattr(context, field, value)
                context.save(update_fields=list(values))
        if context is None:
            context, created = WeatherContext.objects.get_or_create(diagnosis=case, defaults=values)
        if replace or created:
            history = {k: v for k, v in values.items() if k not in {"observed_at", "latitude", "longitude"}}
            WeatherSnapshot.objects.get_or_create(
                diagnosis=case, observed_at=values["observed_at"],
                latitude=values["latitude"], longitude=values["longitude"],
                defaults=history,
            )
    case._state.fields_cache.pop('weather_context', None)
    return context, created


def administrative_farm_point(farm):
    """A reference point within a selected boundary, never an exact farm coordinate."""
    from .coordinates import saved_coordinates
    stored=saved_coordinates(farm)
    if stored and stored['precision']=='farm':
        return stored
    area=farm.admin_area if farm.admin_area_id else None
    if area and area.country_code != farm.country:
        return None
    return administrative_weather_point(area, farm.location)


def administrative_area_point(area, name):
    """A sourced area's reference point, explicitly approximate and never a farm pin."""
    if not area or not area.active or area.level < 1 or not area.geometry:
        return None
    from .geography import representative_point, contains
    import hashlib
    import json
    digest=hashlib.sha256(json.dumps(area.geometry,sort_keys=True).encode()).hexdigest()
    key='administrative-weather-point:'+area.pk+':'+digest
    point=cache.get(key)
    if point is None:
        point=representative_point(area.geometry)
        if point:
            cache.set(key,point,86400)
    if not point or not contains(area.geometry,*point):
        return None
    return {'lat':point[0],'lon':point[1],'name':name,'precision':'administrative',
            'coordinate_source':'administrative_area','admin_area_id':area.pk}


def administrative_weather_point(area, name):
    """Use the selected boundary or its nearest verified parent, never another locality."""
    if not area or not area.active:
        return None
    chain = area.ancestors()
    if any(not node.active or node.country_code != area.country_code for node in chain):
        return None
    for node in reversed(chain):
        point = administrative_area_point(node, name if node.pk == area.pk else node.name)
        if point:
            return {**point, 'selected_admin_area_id': area.pk,
                    'reference_area_name': node.name, 'parent_approximation': node.pk != area.pk}
    return None


def weather_point_is_usable(point):
    return bool(point and (point.get('precision')=='farm' or
                (point.get('precision')=='administrative' and point.get('coordinate_source')=='administrative_area')))


def current_case_coordinates(case):
    """Registered point only; no session, geocoding or network during context reads."""
    point, _source, error = registered_weather_location(
        case.farmer, case.registered_crop, case, resolve_missing=False,
    )
    return point if not error and weather_point_is_usable(point) else None


def weather_matches_point(weather, point):
    """A saved observation needs a usable current point, including its precision."""
    return bool(weather and point and
                abs(weather.latitude-point['lat']) <= 1e-7 and
                abs(weather.longitude-point['lon']) <= 1e-7 and
                (not weather.location_precision or weather.location_precision == point.get('precision')))


def ensure_case_weather_location(case):
    """Explicit advisory requests capture a corrected pin; old observations remain history."""
    point = current_case_coordinates(case)
    if not point or case.status != case.Status.COMPLETED:
        return
    from .current import current_case_weather
    result = current_case_weather(case)
    case._state.fields_cache.pop('weather_context',None)
    return result


def registered_weather_location(farmer, crop=None, case=None, farm=None, *, resolve_missing=True):
    """Crop first, then the explicitly labeled registered-farm fallback.

    Legacy manually entered case locations apply only without a crop or farm town.
    Device coordinates and dashboard session coordinates are never candidates.
    """
    from .models import WeatherContext
    from .coordinates import saved_coordinates, save_coordinates

    snapshot = case.growing_location_snapshot if case else {}
    if snapshot.get('version') == 1:
        if case.farmer_id != farmer.pk or (case.registered_crop_id and case.registered_crop.farmer_id != farmer.pk):
            return None, None, LocationError(_("Select one of your registered crops."), 'invalid_owner')
        point = snapshot.get('point')
        source = (WeatherContext.LocationSource.REGISTERED_FARM if snapshot.get('farm') else
                  WeatherContext.LocationSource.REGISTERED_CROP if snapshot.get('crop_id') else WeatherContext.LocationSource.EXPLICIT)
        if point and weather_point_is_usable(point) and valid_coordinates(point['lat'], point['lon']):
            return point, source, None
        if snapshot.get('admin_area_id') and snapshot.get('country'):
            from .models import AdministrativeArea
            area = AdministrativeArea.objects.filter(pk=snapshot['admin_area_id'], country_code=snapshot['country'], active=True).first()
            point = administrative_weather_point(area, snapshot.get('name', ''))
            if point:
                return point, source, None
        code = 'coordinates_unavailable' if snapshot.get('name') or snapshot.get('admin_area_id') or snapshot.get('country') else 'missing_registration'
        return None, source, LocationError(_("Weather is unavailable because this diagnosis has no usable growing location."), code)

    if crop and crop.farmer_id != farmer.pk:
        return None, None, LocationError(_("Select one of your registered crops."), 'invalid_owner')
    if crop and crop.archived_at:
        return None, None, LocationError(_("Select one of your registered crops."), 'missing_registration')
    if crop and crop.growing_location_mode == 'farm':
        farm = crop.farm
        if farm is None:
            return None, None, LocationError(_("Select one of your registered farms."), 'missing_registration')
    if farm is not None:
        if farm.farmer_id != farmer.pk:
            return None, None, LocationError(_("Select one of your registered farms."), 'invalid_owner')
        if farm.archived_at:
            return None, None, LocationError(_("Select one of your registered farms."), 'missing_registration')
        point = administrative_farm_point(farm)
        if point:
            return point, WeatherContext.LocationSource.REGISTERED_FARM, None
        return None, WeatherContext.LocationSource.REGISTERED_FARM, LocationError(_("Weather coordinates are unavailable for this administrative selection. Choose a valid location in My Farms."), 'geocoding_failed')

    if not crop and farmer.farms.exists():
        active = list(farmer.farms.filter(archived_at__isnull=True)[:2])
        if len(active) == 1:
            return registered_weather_location(farmer, farm=active[0], resolve_missing=resolve_missing)
        return None, None, LocationError(_("Select one of your registered farms."), 'missing_registration')

    candidates = []
    if crop and (crop.location.strip() or saved_coordinates(crop)):
        candidates.append((crop.location, WeatherContext.LocationSource.REGISTERED_CROP, crop))
    if (not crop or not crop.location.strip()) and (farmer.town.strip() or saved_coordinates(farmer)):
        candidates.append((farmer.farm_location, WeatherContext.LocationSource.FARM_PROFILE, farmer))
    elif not crop and case and case.location_source != "browser_geolocation" and case.location.strip():
        candidates.append((case.location.strip(), WeatherContext.LocationSource.EXPLICIT, None))
    error = LocationError(_("Register a crop growing location or a farm town to view weather."), 'missing_registration')
    for location, source, owner in candidates:
        stored = saved_coordinates(owner) if owner is not None else None
        if stored:
            return stored, source, None
        if not resolve_missing:
            # Legacy explicit coordinate pairs can be checked locally. Do not
            # geocode a name or save provenance while merely building context.
            if owner is None:
                parts = geographic_parts(location)
                try:
                    lat, lon = map(float, parts)
                except (TypeError, ValueError):
                    continue
                if valid_coordinates(lat, lon):
                    return {'name': location, 'lat': lat, 'lon': lon,
                            'precision': 'farm', 'coordinate_source': 'address_coordinates'}, source, None
            continue
        farm = source == WeatherContext.LocationSource.FARM_PROFILE
        resolved, error = resolve_location(
            location, (farmer.country or None) if farm else None,
            farmer.region if farm else None,
            search_name=farmer.town if farm else None,
        )
        if resolved:
            if owner is not None:
                coordinate_pair = len(geographic_parts(location)) == 2
                try:
                    coordinate_pair = coordinate_pair and all(math.isfinite(float(p)) for p in geographic_parts(location))
                except ValueError:
                    coordinate_pair = False
                saved = save_coordinates(owner, resolved['lat'], resolved['lon'],
                                 'address_coordinates' if coordinate_pair else 'geocoded',
                                 'farm' if coordinate_pair else resolved.get('precision', 'town'),
                                 expected_address=location)
                if not saved:
                    owner.refresh_from_db()
                    current = saved_coordinates(owner)
                    if current:
                        return current, source, None
                    return None, None, LocationError(_("The address changed while resolving it. Please try again."))
                resolved = {**resolved, **(saved_coordinates(owner) or {})}
            return {**resolved, "name": location}, source, None
    return None, None, error


def fetch_case_weather(case, force_refresh=False):
    resolved, source, error = registered_weather_location(case.farmer, case.registered_crop, case)
    if error or not resolved:
        logger.warning("Weather location unavailable for case %s: %s", case.pk, error)
        return None
    if not weather_point_is_usable(resolved):
        return None
    data = get_weather_by_coords(resolved["lat"], resolved["lon"], resolved["name"], force_refresh=force_refresh)
    if not data or weather_observed_at(data) is None:
        return None
    return case_weather_values(data, resolved, source)


def capture_automatic_case_weather(case):
    """Best-effort first snapshot; never raises and never replaces an existing one."""
    from .models import WeatherContext

    if WeatherContext.objects.filter(diagnosis=case).exists():
        return
    try:
        values = fetch_case_weather(case)
        if values:
            persist_weather_snapshot(case, values)
            from .case_state import record_attempt
            record_attempt(case, 'available')
        else:
            from .case_state import record_attempt, provider_failure_status
            record_attempt(case, provider_failure_status(case))
    except Exception:
        from .case_state import record_attempt
        record_attempt(case, 'persistence_failure')
        logger.exception("Automatic case weather capture failed")


def refresh_case_weather(case):
    """Best-effort new observation for a reassessment.

    On failure the previous observation is retained unchanged. Returns True when a new
    observation time was recorded.
    """
    from .models import WeatherSnapshot

    try:
        values = fetch_case_weather(case, force_refresh=True)
        if not values:
            return False
        known = WeatherSnapshot.objects.filter(
            diagnosis=case, observed_at=values["observed_at"],
            latitude=values["latitude"], longitude=values["longitude"],
        ).exists()
        persist_weather_snapshot(case, values, replace=True)
        return not known
    except Exception:
        logger.exception("Reassessment weather refresh failed")
        return False
