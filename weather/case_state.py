"""Location-scoped presentation, with optional current-weather retrieval on page views."""
import hashlib
import json
from django.core.cache import cache
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .services import registered_weather_location, weather_matches_point, weather_cache_keys


def resolved_case(case):
    return registered_weather_location(case.farmer, case.registered_crop, case, resolve_missing=False)


def attempt_key(case):
    point, _, _ = resolved_case(case)
    identity = (case.growing_location_snapshot, point)
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, default=str).encode()).hexdigest()
    return f'case-weather-attempt:{case.pk}:{digest}'


def record_attempt(case, status):
    cache.set(attempt_key(case), status, 60)


def provider_failure_status(case):
    point, _, _ = resolved_case(case)
    if not point:
        return 'coordinates_unavailable'
    key, _ = weather_cache_keys(point['lat'], point['lon'])
    return cache.get(key + '_failure_reason') or 'provider_failure'


def case_weather_state(case, *, refresh=False):
    lookup = None
    if refresh and case.status == 'completed':
        from .current import current_case_weather
        lookup = current_case_weather(case)
    point, source, error = resolved_case(case)
    if lookup and lookup.get('point_unavailable'):
        point = None
    snapshot = case.growing_location_snapshot
    name = snapshot.get('name') if snapshot.get('version') == 1 else (
        case.registered_crop.farm.location if case.registered_crop and case.registered_crop.farm_id else
        case.registered_crop.location if case.registered_crop else case.location)
    selected = bool(name or snapshot.get('country') or snapshot.get('admin_area_id') or point)
    saved = getattr(case, 'weather_context', None)
    weather = saved if weather_matches_point(saved, point) else None
    if lookup is not None:
        weather = lookup.get('weather')
    status = ('available' if weather else 'coordinates_unavailable' if not point else
              cache.get(attempt_key(case)) or ('location_mismatch' if saved else 'not_requested'))
    if point and cache.get(attempt_key(case) + ':running'):
        status = 'pending'
    if status == 'available' and not weather:
        status = 'not_requested'
    if lookup is not None:
        status = lookup['status']
    window = timedelta(minutes=settings.CASE_WEATHER_AUTO_CAPTURE_MAX_AGE_MINUTES)
    age = timezone.now() - case.completed_at if case.completed_at else None
    return dict(visible=selected, location=name or (point or {}).get('name'), point=point,
                weather=weather, status=status, source=source,
                cached=bool(lookup and lookup.get('cached')),
                historical=list(case.weather_snapshots.all()),
                late=bool(weather and (case.completed_at is None or abs(weather.observed_at-case.completed_at)>window)),
                automatic=False)
