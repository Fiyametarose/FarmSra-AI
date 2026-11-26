from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.utils.translation import get_language
from django.urls import reverse
from datetime import timedelta
from django.db.models import Q
from django.db import DatabaseError, IntegrityError

from users.models import User, normalize_language
from expert_reviews.models import ExpertMessage, ExpertReferral
from expert_reviews.forms import ExpertMessageForm, RequestReviewForm

from django.contrib import messages
from django.http import Http404
from django.utils.translation import gettext as _

from .followups import ReassessmentUnavailable, request_reassessment, save_follow_up_observation
from .forms import CaseFollowUpForm, DiagnosisUploadForm
from .inference import InferenceError, ModelUnavailableError, predict
from .models import CaseFollowUp, DiagnosisCase
from .processing import (
    claim_case,
    complete_case,
    fail_case,
    recover_stale_case,
    stale_before,
)


IMAGE_MIME_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def farmer_required(view_func):
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.FARMER:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped


def owned_case(request, case_id):
    case = get_object_or_404(DiagnosisCase, id=case_id, farmer=request.user)
    if case.registered_crop and case.registered_crop.farmer_id != request.user.pk:
        raise PermissionDenied
    return case


@farmer_required
def dashboard(request):
    recent_cases = request.user.diagnosis_cases.filter(
        status=DiagnosisCase.Status.COMPLETED, parent_case__isnull=True
    )[:3]
    recent_crops = request.user.registered_crops.filter(archived_at__isnull=True)[:3]
    crop_count = request.user.registered_crops.filter(archived_at__isnull=True).count()
    total_diagnoses_count = request.user.diagnosis_cases.filter(parent_case__isnull=True).count()
    return render(request, "diagnoses/dashboard.html", {
        "recent_cases": recent_cases,
        "recent_crops": recent_crops,
        "crop_count": crop_count,
        "total_diagnoses_count": total_diagnoses_count,
    })


@farmer_required
def select_crop(request):
    return render(request, "diagnoses/select_crop.html", {"crops": DiagnosisCase.Crop})


@farmer_required
def upload(request, crop):
    if crop not in DiagnosisCase.Crop.values:
        raise PermissionDenied
    registered_crops = request.user.registered_crops.filter(archived_at__isnull=True, species=crop).filter(Q(farm__isnull=True)|Q(farm__farmer=request.user,farm__archived_at__isnull=True)).select_related('farm')
    selected_crop=None
    if request.GET.get('registered_crop'):
        try:
            selected_crop=get_object_or_404(registered_crops,pk=request.GET['registered_crop'])
        except (ValidationError,ValueError):
            raise Http404 from None
    form = DiagnosisUploadForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        farmer=request.user,
        crop_species=crop,
        initial={'registered_crop':selected_crop.pk} if selected_crop else None,
    )
    if request.method == "POST" and form.is_valid():
        case = form.save(commit=False)
        case.farmer = request.user
        case.crop = crop
        case.save()
        return redirect("case-analyzing", case_id=case.id)
    return render(
        request,
        "diagnoses/upload.html",
        {
            "form": form,
            "crop": crop,
            "crop_name": DiagnosisCase.Crop(crop).label,
            "crop_locations": {str(item.pk): (item.farm.location if item.farm_id else item.location) for item in registered_crops},
        },
    )


@farmer_required
def analyzing(request, case_id):
    case = owned_case(request, case_id)
    if case.status in {DiagnosisCase.Status.COMPLETED, DiagnosisCase.Status.FAILED}:
        return redirect("case-detail", case_id=case.id)
    recovery_available = (
        case.status == DiagnosisCase.Status.PROCESSING
        and case.updated_at <= stale_before()
    )
    return render(
        request,
        "diagnoses/analyzing.html",
        {
            "case": case,
            "should_submit": case.status == DiagnosisCase.Status.PENDING,
            "recovery_available": recovery_available,
            "stale_minutes": settings.PROCESSING_STALE_AFTER_SECONDS // 60,
        },
    )


@farmer_required
@require_POST
def process_case(request, case_id):
    case = owned_case(request, case_id)
    generated_job = None
    claimed_at = claim_case(case.id, request.user.id)
    if claimed_at is None:
        case.refresh_from_db(fields=["status"])
        if case.status in {DiagnosisCase.Status.COMPLETED, DiagnosisCase.Status.FAILED}:
            return redirect("case-detail", case_id=case.id)
        return redirect("case-analyzing", case_id=case.id)

    try:
        prediction = predict(case.crop, case.image.path)
    except (ModelUnavailableError, InferenceError) as exc:
        fail_case(case.id, request.user.id, claimed_at, str(exc))
    else:
        completed = complete_case(case.id, request.user.id, claimed_at, prediction)
        if completed:
            case.refresh_from_db()
            from weather.services import capture_automatic_case_weather
            from advisory.workflow import enqueue_for_case
            capture_automatic_case_weather(case)
            generated_job = enqueue_for_case(case, request.user)
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        case.refresh_from_db()
        latest_job = generated_job or case.advisory_jobs.order_by("-created_at").first()
        return JsonResponse({
            "case_status": case.status,
            "advisory_status": latest_job.status if latest_job else None,
            "detail_url": request.build_absolute_uri(
                reverse("case-detail", args=[case.id])
            ),
        })
    return redirect("case-detail", case_id=case.id)


@farmer_required
@require_POST
def recover_case(request, case_id):
    case = owned_case(request, case_id)
    recover_stale_case(case.id, request.user.id)
    return redirect("case-analyzing", case_id=case.id)


@farmer_required
def case_detail(request, case_id):
    return render_case_detail(request, owned_case(request, case_id))


def render_case_detail(request, case, follow_up_form=None, status=200, *, message_form=None):
    from weather.case_state import case_weather_state
    advisory_language = normalize_language(get_language())
    from advisory.selection import advisory_state
    state = advisory_state(case, advisory_language, enqueue=True)
    advisory_version, latest_advisory_job = state["version"], state["job"]
    auto_capture_window = timedelta(
        minutes=settings.CASE_WEATHER_AUTO_CAPTURE_MAX_AGE_MINUTES
    )
    case_age = timezone.now() - case.completed_at if case.completed_at else None
    weather_auto_capture_eligible = (
        case.status == DiagnosisCase.Status.COMPLETED
        and case_age is not None
        and timedelta(0) <= case_age <= auto_capture_window
    )
    weather_context = getattr(case, "weather_context", None)
    weather_is_late_lookup = bool(
        weather_context
        and (
            case.completed_at is None
            or abs(weather_context.observed_at - case.completed_at) > auto_capture_window
        )
    )
    # Keep action records available to legacy routes, experts and case context;
    # the farmer page no longer needs per-action forms or history queries.
    from advisory.actions import ensure_actions
    if advisory_version:
        ensure_actions(advisory_version, request.user)
    root_case = case.parent_case or case
    follow_ups = list(root_case.follow_ups.select_related("reassessment"))
    assessments = [root_case, *root_case.reassessments.order_by("created_at")]
    advisory_updating = bool(
        advisory_version and latest_advisory_job
        and latest_advisory_job.status in {"pending", "running"}
    )

    active_referral = case.expert_referrals.exclude(state='revoked').first()
    revoked_referrals = case.expert_referrals.filter(state='revoked', review__isnull=False).order_by('-revoked_at')
    if active_referral:
        active_referral.messages.exclude(sender=request.user).filter(read_at__isnull=True).update(read_at=timezone.now())

    return render(
        request,
        "diagnoses/case_detail.html",
        {
            "case": case,
            "case_weather": case_weather_state(case, refresh=request.method == 'GET' and status == 200),
            "active_referral": active_referral,
            "language_switch_url": reverse("case-detail", args=[case.pk]),
            "revoked_referrals": revoked_referrals,
            "request_review_form": RequestReviewForm(),
            "expert_messages": active_referral.messages.select_related("sender") if active_referral else (),
            "revoked_messages": ExpertMessage.objects.filter(referral__diagnosis=case, referral__state=ExpertReferral.State.REVOKED).select_related("sender"),
            "message_form": message_form if message_form is not None else ExpertMessageForm(),
            "weather_snapshots": list(case.weather_snapshots.all()),
            "weather_auto_capture_eligible": weather_auto_capture_eligible,
            "weather_is_late_lookup": weather_is_late_lookup,
            "confidence_threshold_percent": round(
                settings.DIAGNOSIS_CONFIDENCE_THRESHOLD * 100, 1
            ),
            "advisory_version": advisory_version,
            "advisory_pending": state["pending"],
            "advisory_error": state["error"],
            "historical_advisory": state["historical"],
            "advisory_versions": case.advisory_versions.filter(status="succeeded"),
            "latest_advisory_job": latest_advisory_job,
            "root_case": root_case,
            "follow_ups": follow_ups,
            "follow_up_form": follow_up_form or (CaseFollowUpForm() if not case.parent_case_id else None),
            "assessments": assessments,
            "advisory_updating": advisory_updating,
        },
        status=status,
    )


@farmer_required
@require_POST
def add_follow_up(request, case_id):
    case = owned_case(request, case_id)
    if case.parent_case_id or case.status != DiagnosisCase.Status.COMPLETED:
        raise PermissionDenied
    try:
        repeated = case.follow_ups.filter(request_token=request.POST.get("request_token")).exists()
    except (ValueError, ValidationError):
        repeated = False
    if repeated:
        return redirect(reverse("case-detail", args=[case.id]) + "#follow-ups")
    form = CaseFollowUpForm(request.POST, request.FILES)
    if not form.is_valid():
        # A concurrent request may have saved the token during form validation.
        # ModelForm uniqueness validation removes the token from cleaned_data.
        try:
            repeated = case.follow_ups.filter(request_token=request.POST.get('request_token')).exists()
        except (ValueError, ValidationError):
            repeated = False
        if repeated:
            return redirect(reverse("case-detail", args=[case.id]) + "#follow-ups")
        return render_case_detail(request, case, follow_up_form=form, status=400)
    follow_up = form.save(commit=False)
    follow_up.diagnosis = case
    try:
        follow_up, created = save_follow_up_observation(case, follow_up)
    except IntegrityError:
        # Recover outside the failed atomic block. Scope the lookup to the owned
        # case: a token used on another case must not expose that observation.
        follow_up = case.follow_ups.filter(request_token=follow_up.request_token).first()
        if follow_up is None:
            form.add_error('request_token', _('Reload the follow-up form and try again.'))
            return render_case_detail(request, case, follow_up_form=form, status=400)
        created = False
    except (OSError, DatabaseError):
        form.add_error(None, _('Reload the follow-up form and try again.'))
        return render_case_detail(request, case, follow_up_form=form, status=503)
    if created:
        messages.success(request, _("Follow-up observation saved."))
    return redirect(reverse("case-detail", args=[case.id]) + "#follow-ups")


@farmer_required
@require_POST
def reassess_case(request, case_id, follow_up_id):
    case = owned_case(request, case_id)
    get_object_or_404(CaseFollowUp, id=follow_up_id, diagnosis=case)
    try:
        follow_up, new_case, _job = request_reassessment(follow_up_id, request.user)
    except ReassessmentUnavailable:
        raise PermissionDenied
    if new_case is not None and new_case.status == DiagnosisCase.Status.PENDING:
        return redirect("case-analyzing", case_id=new_case.id)
    messages.info(request, _("Reassessment requested. Updated guidance will appear on this page when ready."))
    return redirect(reverse("case-detail", args=[case.id]) + "#follow-ups")


@farmer_required
def follow_up_image(request, case_id, follow_up_id):
    case = owned_case(request, case_id)
    follow_up = get_object_or_404(CaseFollowUp, id=follow_up_id, diagnosis=case)
    if not follow_up.image:
        raise Http404
    return image_response(follow_up.image)


@farmer_required
def history(request):
    return render(
        request,
        "diagnoses/history.html",
        {"cases": request.user.diagnosis_cases.filter(parent_case__isnull=True)},
    )


def image_response(field):
    from PIL import Image

    field.open("rb")
    try:
        with Image.open(field) as image:
            image_format = image.format
    finally:
        field.close()
    content_type = IMAGE_MIME_TYPES.get(image_format)
    if content_type is None:
        raise PermissionDenied
    response = FileResponse(field.open("rb"), content_type=content_type)
    response["Content-Disposition"] = "inline"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@farmer_required
def case_image(request, case_id):
    return image_response(owned_case(request, case_id).image)


@farmer_required
def case_guidance(request, case_id):
    case = owned_case(request, case_id)
    from weather.case_state import case_weather_state
    from advisory.selection import advisory_state
    state = advisory_state(case, normalize_language(get_language()), enqueue=True)
    return render(
        request,
        "diagnoses/guidance.html",
        {
            "case": case,
            "case_weather": case_weather_state(case, refresh=True),
            "advisory": state["version"],
            "advisory_pending": state["pending"],
            "advisory_error": state["error"],
            "historical_advisory": state["historical"],
            "latest_advisory_job": state["job"],
        },
    )



@farmer_required
def agricultural_experts(request):
    active_referrals = (
        ExpertReferral.objects.filter(diagnosis__farmer=request.user)
        .exclude(state=ExpertReferral.State.REVOKED)
        .select_related("diagnosis", "assigned_expert")
        .order_by("-created_at")
    )
    return render(
        request,
        "diagnoses/experts.html",
        {
            "active_referrals": active_referrals,
            "expert_users": User.objects.filter(role=User.Role.EXPERT, is_active=True).select_related("expert_profile").order_by("first_name", "last_name", "email"),
        },
    )
