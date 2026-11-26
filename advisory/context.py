from django.core.exceptions import PermissionDenied
from django.conf import settings
from datetime import timedelta

from diagnoses.models import DiagnosisCase
from users.models import User

from .models import AdvisoryVersion, RecommendationAction


def _bounded(value, length=1000):
    return (value or "").strip()[:length]


def _follow_up_context(root, case):
    follow_ups = list(root.follow_ups.order_by("-observed_at", "-created_at")[:10])
    reassessment = None
    if case.parent_case_id:
        reassessment = {"kind": "photo", "new_image_classified": True}
    else:
        pending = next(
            (item for item in follow_ups
             if item.reassessment_requested_at and item.reassessment_id is None),
            None,
        )
        if pending:
            reassessment = {"kind": "symptoms_only", "new_image_classified": False}
    return {
        "follow_ups": [
            {
                "observed_at": item.observed_at.isoformat(),
                "crop_condition": item.condition,
                "symptoms": _bounded(item.symptoms, 500),
                "notes": _bounded(item.notes, 500),
                "actions_taken": _bounded(item.actions_taken, 500),
                "has_photo": bool(item.image),
                "reassessment_requested": item.reassessment_requested_at is not None,
            }
            for item in reversed(follow_ups)
        ],
        "reassessment": reassessment,
    }


def _snapshot_id(case, weather):
    from weather.models import WeatherSnapshot

    snapshot = WeatherSnapshot.objects.filter(
        diagnosis=case, observed_at=weather.observed_at,
        latitude=weather.latitude, longitude=weather.longitude,
    ).first()
    return str(snapshot.id) if snapshot else None


def _weather_history(case, family_ids, current):
    from weather.models import WeatherSnapshot

    snapshots = WeatherSnapshot.objects.filter(diagnosis_id__in=family_ids).order_by("-observed_at")
    if current is not None:
        snapshots = snapshots.exclude(
            diagnosis=case, observed_at=current.observed_at,
            latitude=current.latitude, longitude=current.longitude,
        )
    return [
        {
            "case_reference": str(item.diagnosis.reference),
            "location": item.location_name,
            "latitude": item.latitude, "longitude": item.longitude,
            "location_precision": item.location_precision,
            "observed_at": item.observed_at.isoformat(),
            "temperature": item.temperature,
            "humidity": item.humidity,
            "precipitation": item.precipitation,
            "condition": item.condition,
        }
        for item in snapshots.select_related("diagnosis")[:3]
    ]


def _tracking_context(user, case, root, family_ids):
    actions = RecommendationAction.objects.filter(
        farmer=user, advisory_version__diagnosis_id__in=family_ids
    ).select_related("advisory_version").order_by("-created_at")[:20]
    versions = AdvisoryVersion.objects.filter(
        diagnosis_id__in=family_ids, status=AdvisoryVersion.Status.SUCCEEDED
    ).select_related("diagnosis").order_by("-completed_at", "-version")[:3]
    assessments = DiagnosisCase.objects.filter(
        id__in=family_ids, status=DiagnosisCase.Status.COMPLETED
    ).exclude(id=case.id).order_by("completed_at")
    return {
        "recommended_actions": [
            {
                "advisory_version": action.advisory_version.version,
                "section": action.section_key,
                "recommendation": _bounded(action.recommendation, 300),
                "status": action.status,
                "farmer_notes": _bounded(action.farmer_notes, 300),
                "status_changed_at": action.status_changed_at.isoformat(),
            }
            for action in actions
        ],
        "previous_advisories": [
            {
                "case_reference": str(version.diagnosis.reference),
                "version": version.version,
                "language": version.language,
                "created_at": version.created_at.isoformat(),
                "diagnosis_summary": _bounded(version.sections.get("diagnosis_summary"), 400),
                "immediate_actions": _bounded(version.sections.get("immediate_actions"), 400),
                "monitoring": _bounded(version.sections.get("monitoring"), 300),
            }
            for version in versions
        ],
        "previous_assessments": [
            {
                "case_reference": str(item.reference),
                "type": "original" if item.id == root.id else "photo_reassessment",
                "predicted_class": item.predicted_class,
                "confidence": item.model_confidence,
                "assessed_at": item.completed_at.isoformat() if item.completed_at else None,
            }
            for item in assessments
        ],
    }


def build_case_context(user, case):
    if (
        not user.is_authenticated
        or user.role != User.Role.FARMER
        or case.farmer_id != user.id
    ):
        raise PermissionDenied

    linked_farm = (case.registered_crop.farm if case.registered_crop and
                   case.registered_crop.growing_location_mode == 'farm' and case.registered_crop.farm_id else None)
    if linked_farm and linked_farm.farmer_id != user.pk:
        raise PermissionDenied
    if case.registered_crop and case.registered_crop.farmer_id != user.pk:
        raise PermissionDenied
    growing_location = linked_farm.location if linked_farm else (case.registered_crop.location if case.registered_crop else None)
    if not case.registered_crop:
        active_farms = list(user.farms.filter(archived_at__isnull=True)[:2])
        growing_location = (active_farms[0].location if len(active_farms) == 1 else
                            (user.farm_location if not user.farms.exists() else None))
    location_snapshot = case.growing_location_snapshot
    if location_snapshot.get('version') == 1:
        growing_location = location_snapshot.get('name')
    weather = getattr(case, "weather_context", None)
    from weather.services import current_case_coordinates, weather_matches_point
    current_point = current_case_coordinates(case)
    coordinates_unavailable = current_point is None
    location_mismatch = bool(weather and not weather_matches_point(weather, current_point))
    if location_mismatch:
        weather = None
    weather_timing = None
    if weather is not None:
        capture_window = timedelta(minutes=settings.CASE_WEATHER_AUTO_CAPTURE_MAX_AGE_MINUTES)
        if case.completed_at is None:
            weather_timing = "completion_time_unknown"
        elif abs(weather.observed_at - case.completed_at) <= capture_window:
            weather_timing = "near_completion"
        else:
            weather_timing = "later_observation"
    root = case.parent_case or case
    family_ids = [root.id, *root.reassessments.values_list("id", flat=True)]
    history = (
        DiagnosisCase.objects.filter(
            farmer=user,
            crop=case.crop,
            status=DiagnosisCase.Status.COMPLETED,
            parent_case__isnull=True,
        )
        .exclude(id__in=family_ids)
        .order_by("-created_at")[:5]
    )
    return {
        **_follow_up_context(root, case),
        **_tracking_context(user, case, root, family_ids),
        "crop": case.crop,
        "image_reference": case.image.name if case.image else None,
        "case_location": _bounded(growing_location if location_snapshot.get('version') == 1 or case.registered_crop else (case.location if case.location_source != 'browser_geolocation' else ''), 500) or None,
        "farm_location": _bounded(growing_location, 500) or None,
        "registered_crop": None if case.registered_crop is None else {
            "name": case.registered_crop.name,
            "location": _bounded(growing_location, 500) or None,
            "growing_location_mode": case.registered_crop.growing_location_mode,
            "farm": location_snapshot.get('farm') if location_snapshot.get('version') == 1 else (None if linked_farm is None else {'name':linked_farm.name, 'location':linked_farm.location,
                        'latitude':linked_farm.latitude, 'longitude':linked_farm.longitude,
                        'country':linked_farm.country, 'admin_area_id':linked_farm.admin_area_id}),
            "planting_date": (
                case.registered_crop.planting_date.isoformat()
                if case.registered_crop.planting_date else None
            ),
            "notes": _bounded(case.registered_crop.notes, 500) or None,
        },
        "symptoms": _bounded(case.symptoms),
        "predicted_class": case.predicted_class,
        "confidence": case.model_confidence,
        "is_uncertain": case.is_uncertain,
        "weather": None if weather is None else {
            "location": weather.location_name,
            "location_source": weather.location_source,
            "latitude": weather.latitude,
            "longitude": weather.longitude,
            "location_precision": weather.location_precision,
            "coordinate_source": weather.coordinate_source,
            "accuracy_note": 'Approximate administrative-area weather, not an exact farm observation.' if weather.location_precision=='administrative' else None,
            "location_source_label": str(weather.get_location_source_display()),
            "provider": weather.provider,
            "observed_at": weather.observed_at.isoformat(),
            "temperature": weather.temperature,
            "humidity": weather.humidity,
            "precipitation": weather.precipitation,
            "wind_speed": weather.wind_speed,
            "condition": weather.condition,
            "forecast": weather.forecast,
            "timing": weather_timing,
            "is_historical_context": weather_timing == "near_completion",
            "snapshot_id": _snapshot_id(case, weather),
            "previous_observations": _weather_history(case, family_ids, weather),
        },
        "weather_location_mismatch": location_mismatch,
        "weather_coordinates_unavailable": coordinates_unavailable,
        "weather_location_note": (
            'Current growing-location coordinates are unavailable; saved weather cannot be verified for this location.'
            if coordinates_unavailable else
            ('Saved weather belongs to an earlier coordinate and is not current growing-location weather.' if location_mismatch else None)
        ),
        "history": [
            {
                "crop": previous.crop,
                "predicted_class": previous.predicted_class,
                "confidence": previous.model_confidence,
                "symptoms": _bounded(previous.symptoms, 300),
                "created_at": previous.created_at.isoformat(),
            }
            for previous in history
        ],
        "missing": {
            "registered_crop": case.registered_crop_id is None,
            "symptoms": not bool(case.symptoms.strip()),
            "weather": weather is None,
            "history": not history.exists(),
        },
    }


def retrieval_query_texts(case_context):
    parts = [case_context["crop"], case_context["predicted_class"]]
    weather = case_context["weather"]
    if weather:
        parts.append(
            f"Weather: {str(weather['condition'])[:12]}; {weather['temperature']}C; "
            f"RH {weather['humidity']}%; rain {weather['precipitation']}mm"
        )
        parts.append({
            "near_completion": "Weather timing: near diagnosis completion",
            "later_observation": "Weather timing: later observation, not diagnosis-time",
            "completion_time_unknown": "Weather timing: diagnosis completion unknown",
        }.get(weather.get("timing"), "Weather timing: unknown"))
    if case_context["symptoms"]:
        parts.append(f"Observed symptoms: {case_context['symptoms'][:60]}")
    return parts
