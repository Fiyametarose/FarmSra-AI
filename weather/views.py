from django.contrib import messages
from django import forms
from django.urls import reverse
from django.conf import settings
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponseForbidden, HttpResponseNotAllowed
from django.views.decorators.http import require_POST
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as lazy_
from django.utils import timezone
from datetime import timedelta
from django.core.cache import cache
from django.db import DatabaseError
from .case_state import attempt_key, record_attempt, provider_failure_status

from diagnoses.models import DiagnosisCase

from .models import WeatherContext
from .services import (
    case_weather_values,
    registered_weather_location,
    get_weather_by_coords,
    persist_weather_snapshot,
    weather_fetched_at,
    weather_observed_at,
    weather_point_is_usable,
)
from users.models import User
from .maps import map_options

@login_required
def weather_widget(request):
    if request.user.role != User.Role.FARMER:
        return HttpResponseForbidden(_("Only farmers can access weather."))

    if request.method not in {"GET", "POST"}:
        return HttpResponseNotAllowed(["GET", "POST"])
    crops = list(request.user.registered_crops.filter(archived_at__isnull=True))
    farms = list(request.user.farms.filter(archived_at__isnull=True))
    params = request.POST if request.method == "POST" else request.GET
    token = params.get('selection')
    if token is None and 'crop' not in params:
        token = request.session.get('weather_selection')
    selected_farm = None
    if token and token.startswith('farm:'):
        selected_farm = next((farm for farm in farms if str(farm.pk) == token[5:]), None)
        if selected_farm is None and 'selection' in params:
            return HttpResponseBadRequest(_("Select one of your registered farms."))
    if token == 'profile':
        selected = None if farms else ''
    elif token and token.startswith('crop:'):
        selected = token[5:]
    elif selected_farm:
        selected = ''
    else:
        selected = params.get("crop")
    if token and token != 'profile' and not token.startswith(('farm:','crop:')):
        if 'selection' in params:
            return HttpResponseBadRequest(_("Invalid location selection."))
        token = None
    if selected is None:
        selected = request.session.get("weather_crop")
    crop = next((crop for crop in crops if str(crop.pk) == selected), None)
    if crop and crop.growing_location_mode == 'farm' and crop.farm_id:
        selected_farm = next((farm for farm in farms if farm.pk == crop.farm_id), None)
        if selected_farm is None:
            return HttpResponseBadRequest(_("Select one of your registered farms."))
        crop = None
        selected = ''
    if selected and crop is None:
        if "crop" in params or 'selection' in params:
            return HttpResponseBadRequest(_("Invalid registered crop."))
        selected = None
    if selected is None and crops:
        crop = crops[0]
    if selected is None and farms:
        selected_farm, crop = farms[0], None
    selected_token = 'farm:'+str(selected_farm.pk) if selected_farm else ('crop:'+str(crop.pk) if crop else 'profile')
    request.session['weather_selection'] = selected_token
    request.session["weather_crop"] = str(crop.pk) if crop else ""
    resolved, source, error = registered_weather_location(request.user, crop, farm=selected_farm)
    data = None
    if resolved and not weather_point_is_usable(resolved):
        from .geocoding import LocationError
        error = LocationError(_("Confirm this farm's actual map pin before requesting farm-specific weather."), 'needs_confirmation')
    if resolved and not error:
        data = get_weather_by_coords(
            resolved["lat"], resolved["lon"], resolved["name"],
            force_refresh=params.get("refresh") == "1",
        )
    context = {
        "weather": data, "town": selected_farm.location if selected_farm else (crop.farm.location if crop and crop.growing_location_mode == 'farm' and crop.farm else (crop.location if crop else request.user.farm_location)),
        "farms":farms, 'selected_farm':selected_farm, 'selected_token':selected_token,
        "weather_location": resolved['name'] if resolved else '',
        "location_status": getattr(error, 'code', 'geocoding_failed') if error else ('available' if data else 'weather_unavailable'),
        "precision": resolved.get('precision', 'town') if resolved else '',
        "latitude": resolved['lat'] if resolved else None,
        "longitude": resolved['lon'] if resolved else None,
        "coordinate_source": resolved.get('coordinate_source', '') if resolved else '',
        "picker_url": reverse('weather:registered-farm-location', args=[selected_farm.pk]) if selected_farm else (reverse('weather:crop-location', args=[crop.pk]) if crop else reverse('weather:farm-location')),
        "source": source, "error": error, "crops": crops, "selected_crop": crop,
        "observed_label": weather_observed_at(data) if data else None,
        "last_update": weather_fetched_at(data),
    }
    response = render(request, "weather/widget.html", context)
    response["Cache-Control"] = "private, no-store"
    return response


class MapLocationForm(forms.Form):
    latitude = forms.FloatField(min_value=-90, max_value=90, label=lazy_("Latitude"))
    longitude = forms.FloatField(min_value=-180, max_value=180, label=lazy_("Longitude"))
    confirm = forms.BooleanField(label=lazy_("I confirm this pin marks my registered farm or crop growing location."))

    def clean(self):
        from .services import valid_coordinates
        values = super().clean()
        if 'latitude' in values and 'longitude' in values and not valid_coordinates(values['latitude'], values['longitude']):
            raise forms.ValidationError(_("The supplied coordinates are invalid."))
        return values


@login_required
def location_picker(request, crop_id=None, farm_id=None):
    """Only explicitly confirmed saved farm pins drive weather; map centers never do."""
    from crops.models import Crop, Farm
    from .coordinates import address_for, saved_coordinates, save_coordinates
    if request.user.role != User.Role.FARMER:
        return HttpResponseForbidden(_("Only farmers can access weather."))
    if request.method not in {'GET', 'POST'}:
        return HttpResponseNotAllowed(['GET', 'POST'])
    target = get_object_or_404(Farm, pk=farm_id, farmer=request.user) if farm_id else (get_object_or_404(Crop, pk=crop_id, farmer=request.user) if crop_id else request.user)
    if crop_id and target.growing_location_mode == 'farm' and target.farm_id:
        if target.farm.farmer_id != request.user.pk:
            return HttpResponseForbidden()
        return redirect('weather:registered-farm-location', farm_id=target.farm_id)
    stored = saved_coordinates(target)
    initial = {'latitude': stored['lat'], 'longitude': stored['lon']} if stored and stored['precision'] == 'farm' else None
    form = MapLocationForm(request.POST if request.method == 'POST' else None, initial=initial)
    valid = request.method == 'POST' and form.is_valid()
    check_area = getattr(target, 'admin_area', None)
    if check_area is None:
        from .models import AdministrativeArea
        from .services import COUNTRY_CODES
        country = getattr(target,'country','')
        if not country:
            last = address_for(target).split(',')[-1].strip()
            country = COUNTRY_CODES.get(last.casefold(), last.upper() if len(last)==2 else '')
        check_area = AdministrativeArea.objects.filter(level=0,country_code=country).first()
    if valid and check_area and check_area.geometry:
        from .geography import contains
        if not contains(check_area.geometry, form.cleaned_data['latitude'], form.cleaned_data['longitude']):
            form.add_error(None, _("The pin is outside the selected administrative area. Correct the selection or select a less detailed area."))
            valid = False
    if valid:
        save_coordinates(target, form.cleaned_data['latitude'], form.cleaned_data['longitude'], 'map_confirmed', 'farm')
        request.session['weather_crop'] = str(crop_id) if crop_id else ''
        request.session['weather_selection'] = 'farm:'+str(farm_id) if farm_id else ('crop:'+str(crop_id) if crop_id else 'profile')
        if not crop_id and not farm_id:
            from crops.farms import sync_profile_farm
            sync_profile_farm(target)
        messages.success(request, _("Farm coordinates saved. Weather will use this confirmed location."))
        return redirect('dashboard')
    # A saved approximate town point may center the map, but cannot become a farm pin
    # until the farmer explicitly clicks/types and confirms it.
    center = [stored['lat'], stored['lon']] if stored else None
    if center is None:
        country = request.user.country
        # Map extent only, without a selected marker or submitted coordinates.
        center = {'ET': [9, 39], 'KE': [0, 38]}.get(country, [0, 0])
    response = render(request, 'weather/location_picker.html', {
        'form': form, 'crop': target if crop_id or farm_id else None,
        'recorded_location': address_for(target),
        'map_config': {**map_options(), 'center': center, 'zoom': 13 if stored else 5,
                       'pin': [stored['lat'], stored['lon']] if stored and stored['precision'] == 'farm' else None},
    })
    response['Cache-Control'] = 'private, no-store'
    return response


def automatic_capture_allowed(case):
    case_age = timezone.now() - case.completed_at if case.completed_at else None
    return (
        case.status == DiagnosisCase.Status.COMPLETED
        and case_age is not None
        and timedelta(0) <= case_age
        <= timedelta(minutes=settings.CASE_WEATHER_AUTO_CAPTURE_MAX_AGE_MINUTES)
    )


@login_required
@require_POST
def refresh_case_weather(request, case_id):
    case = get_object_or_404(DiagnosisCase, pk=case_id, farmer=request.user)
    if request.user.role != User.Role.FARMER:
        return HttpResponseForbidden()
    from .current import current_case_weather
    result = current_case_weather(case, force_refresh=True)
    if result['status'] == 'available':
        text = (_('Updated weather observation saved.') if result['updated'] else
                _('The provider has no newer observation. The recorded observation time is unchanged.'))
        if result.get('refresh_limited'):
            text = _('Recently checked weather is shown to respect the refresh interval.')
        messages.success(request, text)
    elif result['status'] == 'pending':
        messages.info(request, _('Weather retrieval is in progress.'))
    elif result['status'] == 'persistence_failure':
        messages.error(request, _('Weather was retrieved but could not be saved. Please retry.'))
    elif result['status'] == 'coordinates_unavailable':
        messages.warning(request, _('The growing location is saved, but verified weather coordinates are unavailable.'))
    else:
        messages.warning(request, _('Current weather is unavailable. Previous observations remain in Weather History.'))
    return redirect('case-detail', case_id=case.pk)


@login_required
@require_POST
def capture_case_weather(request, case_id):
    case = get_object_or_404(
        DiagnosisCase.objects.select_related("farmer", "registered_crop"),
        id=case_id,
        farmer=request.user,
    )
    if request.user.role != User.Role.FARMER:
        return HttpResponseForbidden(_("Only the case owner can capture weather."))

    existing = getattr(case, "weather_context", None)
    replace = request.POST.get("replace") == "1"
    if existing and not replace:
        return redirect("case-detail", case_id=case.id)
    if request.POST.get("capture_mode") == "automatic" and not automatic_capture_allowed(case):
        messages.warning(request, _("Automatic weather capture is only available shortly after diagnosis completion."))
        return redirect("case-detail", case_id=case.id)

    resolved, source, error = registered_weather_location(case.farmer, case.registered_crop, case)

    if error:
        messages.warning(request, error)
        return redirect("case-detail", case_id=case.id)

    if not weather_point_is_usable(resolved):
        messages.warning(request, _("Confirm this farm's actual map pin before requesting farm-specific weather."))
        return redirect('weather:crop-location', crop_id=case.registered_crop_id) if case.registered_crop_id else redirect('weather:farm-location')

    lock_key = attempt_key(case) + ':running'
    if not cache.add(lock_key, True, 30):
        return redirect("case-detail", case_id=case.id)
    record_attempt(case, 'pending')
    try:
        weather_data = get_weather_by_coords(resolved["lat"], resolved["lon"], resolved["name"], force_refresh=True)
        observed_at = weather_observed_at(weather_data or {})
        if not weather_data or observed_at is None:
            record_attempt(case, provider_failure_status(case))
            messages.warning(request, _("Weather is currently unavailable for this case location."))
            return redirect("case-detail", case_id=case.id)
        values = case_weather_values(weather_data, resolved, source)
        try:
            persist_weather_snapshot(case, values, replace=replace)
        except DatabaseError:
            record_attempt(case, 'persistence_failure')
            messages.error(request, _("Weather was retrieved but could not be saved. Please retry."))
            return redirect("case-detail", case_id=case.id)
        record_attempt(case, 'available')
    except (TimeoutError, OSError):
        record_attempt(case, 'provider_timeout')
        messages.warning(request, _("The weather provider did not respond. Please retry."))
        return redirect("case-detail", case_id=case.id)
    finally:
        cache.delete(lock_key)

    messages.success(request, _("Case weather snapshot saved."))
    return redirect("case-detail", case_id=case.id)
