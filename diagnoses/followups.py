from django.core.files.base import ContentFile
import logging

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.utils.translation import get_language

from users.models import normalize_language

from .models import CaseFollowUp, DiagnosisCase

logger = logging.getLogger(__name__)


def save_follow_up_observation(case, observation):
    """Serialize submissions and reserve the token before writing an optional photo.

    File storage is not transactional. Track this attempt's new storage names and
    remove them if either the upload or the database transaction fails.
    """
    upload = observation.image
    field = observation._meta.get_field('image')
    storage = field.storage
    written_names = set()
    try:
        with transaction.atomic():
            locked = DiagnosisCase.objects.select_for_update().get(pk=case.pk, farmer_id=case.farmer_id)
            if locked.parent_case_id or locked.status != DiagnosisCase.Status.COMPLETED:
                raise PermissionDenied
            existing = locked.follow_ups.filter(request_token=observation.request_token).first()
            if existing:
                return existing, False
            observation.diagnosis = locked
            observation.image = None
            # A conflicting globally unique token must fail before any file is written.
            observation.save(force_insert=True)
            if upload:
                name = storage.get_available_name(
                    field.generate_filename(observation, upload.name), max_length=field.max_length,
                )
                # Also clean a partially written file if storage.save raises before
                # returning. Never include an already-existing filename in cleanup.
                written_names.add(name)
                saved_name = storage.save(name, upload.file, max_length=field.max_length)
                written_names.add(saved_name)
                observation.image = saved_name
                observation.save(update_fields=['image'])
        return observation, True
    except Exception:
        for name in written_names:
            try:
                storage.delete(name)
            except Exception:
                logger.exception('Could not clean failed follow-up upload for observation %s', observation.pk)
        raise


class ReassessmentUnavailable(Exception):
    pass


def request_reassessment(follow_up_id, farmer):
    """Explicitly reassess a case from one follow-up.

    Returns (follow_up, new_case, advisory_job). A photo creates a pending child case that
    the existing classification pipeline processes; otherwise only an advisory job is queued.
    Repeated requests for the same follow-up return the first outcome without new work.
    """
    waiting = (
        CaseFollowUp.objects.filter(
            pk=follow_up_id, diagnosis__farmer=farmer, reassessment_requested_at__isnull=True,
            diagnosis__parent_case__isnull=True,
            diagnosis__status=DiagnosisCase.Status.COMPLETED,
        ).select_related("diagnosis", "diagnosis__farmer", "diagnosis__registered_crop").first()
    )
    if waiting and not waiting.image:
        from weather.services import refresh_case_weather
        refresh_case_weather(waiting.diagnosis)
    storage = None
    written_names = set()
    try:
        with transaction.atomic(durable=True):
            follow_up = (
                CaseFollowUp.objects.select_for_update()
                .select_related("diagnosis")
                .get(pk=follow_up_id, diagnosis__farmer=farmer)
            )
            case = follow_up.diagnosis
            if follow_up.reassessment_requested_at:
                return follow_up, follow_up.reassessment, None
            if case.parent_case_id or case.status != DiagnosisCase.Status.COMPLETED or not case.predicted_class:
                raise ReassessmentUnavailable
            new_case = None
            if follow_up.image:
                with follow_up.image.open("rb") as source:
                    data = source.read()
                new_case = DiagnosisCase(
                    farmer=farmer,
                    registered_crop=case.registered_crop,
                    parent_case=case,
                    crop=case.crop,
                    symptoms=follow_up.symptoms,
                    location=case.location,
                    location_source=case.location_source,
                    growing_location_snapshot=dict(case.growing_location_snapshot),
                )
                # Reserve the child before writing non-transactional storage. A failed
                # insert must not create a file, and the original photo is never moved.
                new_case.save(force_insert=True)
                field = new_case._meta.get_field('image')
                storage = field.storage
                name = storage.get_available_name(
                    field.generate_filename(new_case, follow_up.image.name.rsplit("/", 1)[-1]),
                    max_length=field.max_length,
                )
                written_names.add(name)
                saved_name = storage.save(name, ContentFile(data), max_length=field.max_length)
                written_names.add(saved_name)
                new_case.image = saved_name
                new_case.save(update_fields=['image'])
                follow_up.reassessment = new_case
            follow_up.reassessment_requested_at = timezone.now()
            follow_up.save(update_fields=["reassessment", "reassessment_requested_at"])
            job = None
            if new_case is None:
                from advisory.workflow import enqueue_for_case
                job = enqueue_for_case(case, farmer, normalize_language(get_language()))
    except Exception:
        # Run after rollback. If a commit succeeded but its acknowledgement was
        # lost, preserve any image referenced by the successfully saved records.
        for name in written_names:
            try:
                referenced = (DiagnosisCase.objects.filter(image=name).exists()
                              or CaseFollowUp.objects.filter(image=name).exists())
                if not referenced:
                    storage.delete(name)
            except Exception:
                # A storage/DB outage must not mask the original failure or risk
                # deleting an image whose references cannot currently be checked.
                logger.exception('Could not clean failed reassessment upload for follow-up %s', follow_up_id)
        raise
    return follow_up, new_case, job
