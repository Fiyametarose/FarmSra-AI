"""Current observations for an immutable diagnosis location; history is append-only."""
import logging
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from . import services
from .case_state import attempt_key, record_attempt, provider_failure_status

logger = logging.getLogger(__name__)


def observation_is_current(weather):
    return bool(weather and weather.observed_at and
                abs(timezone.now()-weather.observed_at) <= timedelta(minutes=settings.WEATHER_STALE_AFTER_MINUTES))


def save_current_observation(case, values):
    """Serialize the current pointer; never overwrite or duplicate a historical row."""
    from .models import WeatherContext, WeatherSnapshot
    with transaction.atomic():
        type(case).objects.select_for_update().get(pk=case.pk)
        existing = WeatherContext.objects.filter(diagnosis=case).first()
        if existing:
            history = {f.name:getattr(existing, f.name) for f in WeatherSnapshot._meta.fields
                       if f.name not in {'id', 'diagnosis', 'created_at'}}
            keys = {key:history.pop(key) for key in ('latitude', 'longitude', 'observed_at')}
            WeatherSnapshot.objects.get_or_create(diagnosis=case, **keys, defaults=history)
            if (existing.latitude == values['latitude'] and existing.longitude == values['longitude']
                    and existing.observed_at >= values['observed_at']):
                return existing, False
        current, _ = services.persist_weather_snapshot(case, values, replace=True)
    return current, True


def current_case_weather(case, *, force_refresh=False):
    """Provider cache, not the historical database observation, controls freshness."""
    point, source, error = services.registered_weather_location(case.farmer, case.registered_crop, case, resolve_missing=False)
    if case.growing_location_snapshot.get('version') != 1:
        # Old standalone cases must not acquire today's profile/selected farm
        # merely because they predate frozen upload snapshots.
        if not case.registered_crop_id and (not case.location.strip() or case.location_source == 'browser_geolocation'):
            return dict(status='missing_location', weather=None, point_unavailable=True)
        if (point and case.location.strip() and case.location_source != 'browser_geolocation'
                and point['name'].strip().casefold() != case.location.strip().casefold()):
            return dict(status='coordinates_unavailable', weather=None, point_unavailable=True)
    if error or not services.weather_point_is_usable(point):
        return dict(status='coordinates_unavailable', weather=None, point_unavailable=True)
    lock = attempt_key(case) + ':running'
    if not cache.add(lock, True, max(30, getattr(settings, 'WEATHER_REQUEST_TIMEOUT_SECONDS', 5)+10)):
        return dict(status='pending', weather=None)
    record_attempt(case, 'pending')
    try:
        try:
            data = services.get_weather_by_coords(point['lat'], point['lon'], point['name'], force_refresh=force_refresh)
        except (TimeoutError, OSError):
            record_attempt(case, 'provider_timeout')
            return dict(status='provider_timeout', weather=None)
        except Exception:
            logger.exception('Current weather provider lookup failed for case %s', case.pk)
            record_attempt(case, 'provider_failure')
            return dict(status='provider_failure', weather=None)
        if not data or data.get('stale') or services.weather_observed_at(data) is None:
            status = provider_failure_status(case)
            record_attempt(case, status)
            return dict(status=status, weather=None)
        values = services.case_weather_values(data, point, source)
        # Independently reject stale mocked/malformed transports too.
        from types import SimpleNamespace
        if not observation_is_current(SimpleNamespace(observed_at=values['observed_at'])):
            record_attempt(case, 'provider_failure')
            return dict(status='provider_failure', weather=None)
        try:
            weather, updated = save_current_observation(case, values)
        except Exception:
            logger.exception('Current weather snapshot persistence failed for case %s', case.pk)
            record_attempt(case, 'persistence_failure')
            return dict(status='persistence_failure', weather=None)
        record_attempt(case, 'available')
        case._state.fields_cache.pop('weather_context', None)
        return dict(status='available', weather=weather, updated=updated,
                    cached=bool(data.get('cached')), refresh_limited=bool(data.get('refresh_limited')))
    finally:
        cache.delete(lock)
