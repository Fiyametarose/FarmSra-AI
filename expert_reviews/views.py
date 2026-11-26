from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.http import FileResponse

from django import forms
from django.db import transaction, IntegrityError
from diagnoses.models import DiagnosisCase
from users.models import User
from users.forms import FarmerAccountForm
from .models import ExpertMessage, ExpertProfile, ExpertReferral, ExpertReview
from .forms import ExpertMessageForm, ExpertProfileForm, RequestReviewForm
from .services import notify, notify_assignment, notify_coordinators
from notifications.models import Notification
from django.contrib import messages


from django.utils.translation import gettext_lazy as _

def farmer_required(view_func):
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.FARMER:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapped


def expert_required(view_func):
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.EXPERT:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapped


# --- Farmer Endpoints ---

@farmer_required
@require_POST
def request_review(request, case_id):
    case = get_object_or_404(DiagnosisCase, id=case_id, farmer=request.user)
    if case.status != DiagnosisCase.Status.COMPLETED:
        raise PermissionDenied(_("Case is not completed."))
    form = RequestReviewForm(request.POST)
    if not form.is_valid():
        from django.http import HttpResponseBadRequest
        return HttpResponseBadRequest(form.errors.as_text())

    try:
        with transaction.atomic():
            # Check if there is an active referral
            active_referral = case.expert_referrals.exclude(state=ExpertReferral.State.REVOKED).select_for_update().first()
            if active_referral:
                return redirect('case-detail', case_id=case.id)

            selected_expert = form.cleaned_data["recipient"]
            referral = ExpertReferral.objects.create(
                diagnosis=case,
                state=ExpertReferral.State.ASSIGNED if selected_expert else ExpertReferral.State.REQUESTED,
                recipient_choice=(ExpertReferral.RecipientChoice.SPECIFIC if selected_expert else ExpertReferral.RecipientChoice.ANY),
                selected_expert=selected_expert,
                assigned_expert=selected_expert,
                assigned_at=timezone.now() if selected_expert else None,
            )
            if selected_expert:
                notify_assignment(referral, f"referral_{referral.id}_direct_assignment")
            else:
                notify_coordinators(referral)
    except IntegrityError:
        pass

    return redirect('case-detail', case_id=case.id)


@farmer_required
@require_POST
def revoke_review(request, case_id):
    case = get_object_or_404(DiagnosisCase, id=case_id, farmer=request.user)

    with transaction.atomic():
        active_referral = case.expert_referrals.exclude(state=ExpertReferral.State.REVOKED).select_for_update().first()

        if active_referral:
            active_referral.state = ExpertReferral.State.REVOKED
            active_referral.revoked_at = timezone.now()
            active_referral.save(update_fields=['state', 'revoked_at'])

            if active_referral.assigned_expert:
                from notifications.models import Notification
                Notification.objects.get_or_create(
                    recipient=active_referral.assigned_expert,
                    event_type=Notification.EventType.CONSENT_REVOKED,
                    event_key=f"referral_{active_referral.id}_revoked",
                    defaults={'metadata': {'diagnosis_id': str(case.id)}}
                )

    return redirect('case-detail', case_id=case.id)


# --- Expert Endpoints ---

@expert_required
def dashboard(request):
    active_referrals = request.user.assigned_referrals.exclude(
        state=ExpertReferral.State.REVOKED
    ).select_related('diagnosis').order_by('-assigned_at')
    pending_referrals = active_referrals.filter(state=ExpertReferral.State.ASSIGNED)
    completed_reviews_count = request.user.submitted_reviews.count()

    return render(
        request,
        "expert_reviews/dashboard.html",
        {
            "referrals": pending_referrals,
            "active_referrals": active_referrals,
            "pending_count": pending_referrals.count(),
            "completed_count": completed_reviews_count,
            "total_assigned_count": active_referrals.count(),
        },
    )


@expert_required
def assigned_cases(request):
    referrals = request.user.assigned_referrals.exclude(
        state=ExpertReferral.State.REVOKED
    ).select_related('diagnosis').order_by('-assigned_at')
    filter_state = request.GET.get('state', 'all')
    if filter_state == 'pending':
        filtered = referrals.filter(state=ExpertReferral.State.ASSIGNED)
    elif filter_state == 'reviewed':
        filtered = referrals.filter(state=ExpertReferral.State.REVIEWED)
    else:
        filtered = referrals

    return render(
        request,
        "expert_reviews/assigned_cases.html",
        {
            "referrals": filtered,
            "filter_state": filter_state,
            "total_count": referrals.count(),
            "pending_count": referrals.filter(state=ExpertReferral.State.ASSIGNED).count(),
            "reviewed_count": referrals.filter(state=ExpertReferral.State.REVIEWED).count(),
        },
    )


@expert_required
def history(request):
    reviews = request.user.submitted_reviews.select_related('referral__diagnosis').order_by('-submitted_at')
    return render(request, "expert_reviews/history.html", {"reviews": reviews})


@expert_required
def case_detail(request, referral_id):
    return render_expert_case_detail(request, referral_id)


def render_expert_case_detail(request, referral_id, *, message_form=None, review_form=None, status=200):
    """Use the full case context only after checking current assignment and consent."""
    if request.user.role != User.Role.EXPERT:
        raise PermissionDenied
    referral = get_object_or_404(
        ExpertReferral,
        id=referral_id,
        assigned_expert=request.user
    )
    if referral.state == ExpertReferral.State.REVOKED:
        raise PermissionDenied(_("Farmer has revoked consent for this case."))

    if referral.state not in (ExpertReferral.State.ASSIGNED, ExpertReferral.State.REVIEWED):
        raise PermissionDenied
    case = referral.diagnosis
    root_case = case.parent_case or case
    family_ids = [root_case.id, *root_case.reassessments.values_list("id", flat=True)]
    from advisory.models import AdvisoryVersion, RecommendationAction
    from weather.models import WeatherSnapshot
    referral.messages.exclude(sender=request.user).filter(read_at__isnull=True).update(read_at=timezone.now())
    return render(request, "expert_reviews/case_detail.html", {
        "referral": referral,
        "case": case,
        "language_switch_url": reverse("expert-case-detail", args=[referral.pk]),
        "expert_messages": referral.messages.select_related("sender"),
        "message_form": message_form if message_form is not None else ExpertMessageForm(),
        "review_form": review_form if review_form is not None else SubmitReviewForm(),
        "follow_ups": root_case.follow_ups.select_related("reassessment"),
        "assessments": [root_case, *root_case.reassessments.order_by("created_at")],
        "advisory_versions": AdvisoryVersion.objects.filter(
            diagnosis_id__in=family_ids, status="succeeded"
        ).select_related("diagnosis").order_by("-created_at"),
        "action_progress": RecommendationAction.objects.filter(
            farmer=case.farmer,
            advisory_version__diagnosis_id__in=family_ids,
        ).select_related("advisory_version", "advisory_version__diagnosis").order_by("-updated_at"),
        "weather_observations": WeatherSnapshot.objects.filter(
            diagnosis_id__in=family_ids
        ).select_related("diagnosis").order_by("-observed_at"),
    }, status=status)


@expert_required
def follow_up_image(request, referral_id, follow_up_id):
    referral=get_object_or_404(ExpertReferral,pk=referral_id,assigned_expert=request.user)
    if referral.state not in (ExpertReferral.State.ASSIGNED,ExpertReferral.State.REVIEWED):
        raise PermissionDenied
    case=referral.diagnosis.parent_case or referral.diagnosis
    from diagnoses.models import CaseFollowUp
    from diagnoses.views import image_response
    from django.http import Http404
    observation=get_object_or_404(CaseFollowUp,pk=follow_up_id,diagnosis=case)
    if not observation.image:
        raise Http404
    response=image_response(observation.image)
    response['Cache-Control']='private, no-store'
    return response


def _message_referral_for(request, referral_id):
    referral = get_object_or_404(ExpertReferral.objects.select_related("diagnosis__farmer"), id=referral_id)
    is_farmer = request.user.id == referral.diagnosis.farmer_id
    is_expert = request.user.id == referral.assigned_expert_id
    if not (is_farmer or is_expert) or referral.state not in (ExpertReferral.State.ASSIGNED, ExpertReferral.State.REVIEWED):
        raise PermissionDenied
    return referral, is_farmer


@login_required
@require_POST
def send_message(request, referral_id):
    referral, is_farmer = _message_referral_for(request, referral_id)
    form = ExpertMessageForm(request.POST)
    if not form.is_valid():
        if is_farmer:
            # Recheck consent after validation, then reuse the farmer's normal
            # ownership-checked case page with the bound message form.
            referral, _is_farmer = _message_referral_for(request, referral_id)
            if request.user.role != User.Role.FARMER:
                raise PermissionDenied
            from diagnoses.views import owned_case, render_case_detail
            return render_case_detail(request, owned_case(request, referral.diagnosis_id),
                                      message_form=form, status=400)
        return render_expert_case_detail(request, referral_id, message_form=form, status=400)
    with transaction.atomic():
        locked = ExpertReferral.objects.select_for_update().get(pk=referral.pk)
        if locked.state not in (ExpertReferral.State.ASSIGNED, ExpertReferral.State.REVIEWED):
            raise PermissionDenied
        if request.user.id not in (locked.diagnosis.farmer_id, locked.assigned_expert_id):
            raise PermissionDenied
        message = form.save(commit=False)
        message.referral = locked
        message.sender = request.user
        message.save()
        recipient = locked.assigned_expert if is_farmer else locked.diagnosis.farmer
        path = reverse("expert-case-detail", args=[locked.id]) if is_farmer else reverse("case-detail", args=[locked.diagnosis_id])
        notify(recipient, Notification.EventType.NEW_MESSAGE, f"message_{message.id}",
               {"referral_id": str(locked.id), "diagnosis_id": str(locked.diagnosis_id), "message_id": str(message.id)},
               "New FarmSra AI message", "You have a new message about a crop-health case.", path)
    return redirect("case-detail", case_id=referral.diagnosis_id) if is_farmer else redirect("expert-case-detail", referral_id=referral.id)


class SubmitReviewForm(forms.ModelForm):
    class Meta:
        model = ExpertReview
        fields = ['outcome', 'findings', 'next_steps']

@expert_required
@require_POST
def submit_review(request, referral_id):
    with transaction.atomic():
        referral = get_object_or_404(
            ExpertReferral.objects.select_for_update(),
            id=referral_id,
            assigned_expert=request.user
        )

        if referral.state != ExpertReferral.State.ASSIGNED:
            raise PermissionDenied(_("Referral is not assigned or is already reviewed/revoked."))

        form = SubmitReviewForm(request.POST)
        if not form.is_valid():
            return render_expert_case_detail(request, referral.id, review_form=form, status=400)

        if not hasattr(referral, 'review'):
            review = form.save(commit=False)
            review.referral = referral
            review.expert = request.user
            review.save()

            notify(
                referral.diagnosis.farmer, Notification.EventType.EXPERT_REVIEWED,
                f"review_{review.id}_submitted",
                {'referral_id': str(referral.id), 'diagnosis_id': str(referral.diagnosis.id)},
                "FarmSra AI expert review submitted",
                "An expert has submitted a review for your crop-health case.",
                reverse("case-detail", args=[referral.diagnosis_id]),
            )

        referral.state = ExpertReferral.State.REVIEWED
        referral.save(update_fields=['state'])

    return redirect('expert-dashboard')


@expert_required
def case_image(request, referral_id):
    referral = get_object_or_404(
        ExpertReferral,
        id=referral_id,
        assigned_expert=request.user
    )
    if referral.state == ExpertReferral.State.REVOKED:
        raise PermissionDenied(_("Farmer has revoked consent for this case."))

    case = referral.diagnosis
    from PIL import Image

    IMAGE_MIME_TYPES = {
        "JPEG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }

    try:
        case.image.open("rb")
        try:
            with Image.open(case.image) as image:
                image_format = image.format
        finally:
            case.image.close()
    except (ValueError, FileNotFoundError, OSError):
        from django.http import Http404
        raise Http404("Image not found or unreadable.")

    content_type = IMAGE_MIME_TYPES.get(image_format)
    if content_type is None:
        raise PermissionDenied
    response = FileResponse(case.image.open("rb"), content_type=content_type)
    response["Content-Disposition"] = "inline"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response

@expert_required
def settings_account(request):
    profile, _created = ExpertProfile.objects.get_or_create(user=request.user)
    form = FarmerAccountForm(request.POST if request.method=='POST' else None, instance=request.user)
    data=request.POST.copy() if request.method=='POST' else None
    if data is not None and not data.get('profile_fields_present'):
        # Legacy account-only submissions must not erase unsubmitted profile data.
        for name in ExpertProfileForm.Meta.fields:
            if name not in data:data[name]=getattr(profile,name)
    profile_form = ExpertProfileForm(data, instance=profile)
    valid_account=form.is_valid() if request.method=='POST' else False
    valid_profile=profile_form.is_valid() if request.method=='POST' else False
    if request.method == "POST" and valid_account and valid_profile:
        with transaction.atomic():
            form.save()
            saved_profile=profile_form.save(commit=False)
            saved_profile.save(update_fields=ExpertProfileForm.Meta.fields)
        messages.success(request,_('Account and professional profile saved.'))
        return redirect("expert-settings")
    return render(request, "expert_reviews/settings_account.html", {
        "form": form,
        "profile_form": profile_form,
        "profile": profile,
    })


@expert_required
def settings_preferences(request):
    from users.views import preferences_page
    return preferences_page(request,'expert-settings-preferences')


@expert_required
def settings_notifications(request):
    return render(request,'users/settings_notifications.html')
