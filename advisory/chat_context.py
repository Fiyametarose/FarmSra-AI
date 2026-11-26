"""Minimal, read-only case facts for chat. No account data or precise coordinates."""
import re

from django.core.exceptions import PermissionDenied
from django.conf import settings
from .context import build_case_context
from .models import RecommendationAction
from expert_reviews.models import ExpertMessage
from expert_reviews.content import message_display,record_display
from django.utils import timezone, formats, translation


def location_label(value):
    text = str(value or "").strip()[:300]
    if re.search(r"[-+]?\d{1,3}\.\d+\s*,\s*[-+]?\d{1,3}\.\d+", text):
        return None
    return text or None


def build_chat_context(user, case, language):
    if not user.is_authenticated or user.role != "farmer" or case.farmer_id != user.pk:
        raise PermissionDenied
    if case.parent_case_id and case.parent_case.farmer_id != user.pk:
        raise PermissionDenied
    base = build_case_context(user, case)
    symptoms_display = record_display(case,'symptoms',language)
    if settings.DEBUG and getattr(settings,'LOCAL_DEMO_PRESENTATION',False):
        root=case.parent_case or case
        observations=list(root.follow_ups.order_by('-observed_at','-created_at')[:10])
        for serialized,observation in zip(base['follow_ups'],reversed(observations)):
            if serialized['observed_at']!=observation.observed_at.isoformat():
                continue
            for field in ('symptoms','notes','actions_taken'):
                if serialized[field]!=(getattr(observation,field) or '').strip()[:500]:
                    continue
                display=record_display(observation,field,language)
                if display['translated']:
                    serialized[field]=display['text'][:500]
                    serialized['display_translated']=True
    versions = case.advisory_versions.all()
    advisory = versions.filter(language=language, status="succeeded").order_by("-version").first()
    if advisory is None:
        advisory = versions.filter(status="succeeded").order_by("-version").first()
    latest = versions.filter(language=language).order_by("-version").first()
    reviews = case.expert_referrals.exclude(state="revoked").filter(
        state="reviewed", review__isnull=False, revoked_at__isnull=True,
    ).select_related("review").order_by("-review__submitted_at")[:3]
    referral = case.expert_referrals.exclude(state='revoked').filter(
        revoked_at__isnull=True).select_related('assigned_expert').first()
    revoked = referral is None and case.expert_referrals.filter(state='revoked').exists()
    expert_messages = []
    if referral and referral.state in ('assigned','reviewed') and referral.assigned_expert_id:
        messages = ExpertMessage.objects.filter(
            referral=referral, sender__role='expert',
            referral__diagnosis__farmer=user,
            referral__state__in=('assigned','reviewed'), referral__revoked_at__isnull=True,
        ).select_related('sender').order_by('-created_at','-id')[:5]
        for message in messages:
            display = message_display(message,language)
            with translation.override(language):
                sent_at = formats.date_format(timezone.localtime(message.created_at),'DATETIME_FORMAT')
            expert_messages.append({'author':message.sender.get_full_name(),
                'text':display['text'],'translated':display['translated'],
                'sent_at':sent_at})
    actions = RecommendationAction.objects.filter(
        farmer=user, advisory_version__diagnosis=case,
    ).select_related("advisory_version").order_by("-created_at")[:10]
    previous_versions = versions.filter(
        status="succeeded", language=advisory.language if advisory else language,
    ).order_by("-version")[:3]
    weather = base.get("weather")
    if weather:
        weather = {key: weather.get(key) for key in (
            "location", "location_precision", "accuracy_note", "provider", "observed_at",
            "temperature", "humidity", "precipitation", "wind_speed", "condition", "timing",
        )}
        weather["location"] = location_label(weather["location"])
        # Saved weather is an observation, never a claim about the current sky.
        weather["is_saved_observation"] = True
        from weather.presentation import case_timezone
        weather['timezone'] = case_timezone(case)
    registered = base.get("registered_crop")
    crop = None if not registered else {
        "name": registered["name"],
        "location": location_label(registered.get("location")),
        "farm": None if not registered.get("farm") else {
            "name": registered["farm"].get("name"),
            "location": location_label(registered["farm"].get("location")),
        },
    }
    if crop and crop['farm'] and case.registered_crop.farm_id:
        farm = case.registered_crop.farm
        recorded_farm = registered.get('farm') or {}
        # A renamed registered farm keeps its identity. Show its current name
        # without replacing historical location/coordinate evidence in the case.
        if farm.farmer_id == user.pk and str(recorded_farm.get('id')) == str(farm.pk):
            crop['farm']['name'] = farm.name
    return {
        "case_reference": case.reference, "crop": case.crop,
        "registered_crop": crop, "case_location": location_label(base.get("case_location")),
        "predicted_class": case.predicted_class, "confidence": case.model_confidence,
        "confidence_percent": case.confidence_percent, "is_uncertain": case.is_uncertain,
        "symptoms": symptoms_display['text'][:1000] if symptoms_display['translated'] else base["symptoms"],
        'symptoms_translated':symptoms_display['translated'], "follow_ups": base["follow_ups"],
        "advisory": None if advisory is None else {
            "version": advisory.version, "language": advisory.language,
            "status": advisory.status, "sections": {str(k): str(v)[:1200] for k, v in list(advisory.sections.items())[:10]},
            "content": advisory.content[:6000],
        },
        "latest_advisory_status": latest.status if latest else "missing",
        "recommended_actions": [{
            "advisory_version": item.advisory_version.version, "section": item.section_key,
            "recommendation": item.recommendation[:300], "status": item.status,
            "farmer_notes": item.farmer_notes[:300],
        } for item in actions],
        "previous_advisories": [{
            "version": item.version, "language": item.language,
            "is_displayed_version": bool(advisory and item.pk == advisory.pk),
            "diagnosis_summary": str(item.sections.get("diagnosis_summary", ""))[:400],
            "immediate_actions": str(item.sections.get("immediate_actions", ""))[:400],
            "monitoring": str(item.sections.get("monitoring", ""))[:300],
        } for item in previous_versions],
        "expert_reviews": [{
            "outcome": item.review.outcome, "findings": record_display(item.review,'findings',language)['text'][:2000],
            "next_steps": record_display(item.review,'next_steps',language)['text'][:2000],
            'display_translated':record_display(item.review,'findings',language)['translated'],
            "submitted_at": item.review.submitted_at.isoformat(),
        } for item in reviews],
        "expert_messages": expert_messages,
        "consultation": {'status':referral.state if referral else ('revoked' if revoked else 'missing'),
            'expert':referral.assigned_expert.get_full_name() if referral and referral.assigned_expert_id else None,
            'formal_review':bool(referral and any(item.pk == referral.pk for item in reviews))},
        "weather": weather,
        "weather_location_mismatch": base["weather_location_mismatch"],
        "weather_coordinates_unavailable": base["weather_coordinates_unavailable"],
    }
