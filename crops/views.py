from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Count, Q
from django.urls import reverse
from urllib.parse import urlencode
from users.models import User
from .models import Crop, Farm
from .forms import CropForm, FarmForm
from django.utils import timezone
from django.db import transaction
from django.contrib import messages
from django.utils.translation import gettext as _

def farmer_required(view_func):
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.FARMER:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapped

def owned_crop(request, crop_id):
    return get_object_or_404(Crop, id=crop_id, farmer=request.user)


def selected_owned_farm(request, active=False):
    value=request.GET.get('farm','')
    if not value:
        return None
    try:
        return get_object_or_404(Farm,pk=value,farmer=request.user,**({'archived_at__isnull':True} if active else {}))
    except (ValidationError,ValueError):
        raise Http404 from None

@farmer_required
def crop_list(request):
    owned=request.user.registered_crops.all()
    farm=selected_owned_farm(request)
    species=request.GET.get('species','')
    state=request.GET.get('state','active')
    if species and species not in Crop.Species.values:
        return HttpResponseBadRequest(_('Select a valid crop species.'))
    if state not in ('active','archived','all'):
        return HttpResponseBadRequest(_('Select a valid registration status.'))
    crops=owned.select_related('farm')
    if state!='all':
        crops=crops.filter(archived_at__isnull=state=='active')
    if farm:
        crops=crops.filter(farm=farm)
    if species:
        crops=crops.filter(species=species)
    return render(request, 'crops/crop_list.html', {'crops':crops,'farms':request.user.farms.all(),
        'selected_farm':farm,'selected_species':species,'selected_state':state,'species_choices':Crop.Species.choices,
        'archived_count':owned.filter(archived_at__isnull=False).count(),'has_registered_crops':owned.exists()})

@farmer_required
def crop_add(request):
    farm=selected_owned_farm(request,active=True)
    form = CropForm(request.POST if request.method=='POST' else None, farmer=request.user,
                    instance=Crop(farmer=request.user),initial={'farm':farm.pk} if farm else None)
    if request.method == "POST" and form.is_valid():
        crop = form.save(commit=False)
        crop.farmer = request.user
        crop.save()
        messages.success(request,_('Crop registered successfully.'))
        return redirect('crop-list')
    return render(request, "crops/crop_form.html", {"form": form, "is_edit": False})

@farmer_required
def crop_detail(request, crop_id):
    crop = owned_crop(request, crop_id)
    diagnoses = crop.diagnoses.filter(farmer=request.user)
    return render(request, "crops/crop_detail.html", {"crop": crop, "diagnoses": diagnoses})

@farmer_required
def crop_edit(request, crop_id):
    crop = owned_crop(request, crop_id)
    form = CropForm(request.POST or None, instance=crop, farmer=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request,_('Crop changes saved.'))
        return redirect('crop-list')
    return render(request, "crops/crop_form.html", {"form": form, "is_edit": True, "crop": crop})


@farmer_required
def farm_list(request):
    farms=request.user.farms.annotate(crop_count=Count('crops',filter=Q(crops__farmer=request.user),distinct=True))
    return render(request, 'crops/farm_list.html', {'farms':farms})


@farmer_required
def farm_edit(request, farm_id=None):
    farm = get_object_or_404(Farm, pk=farm_id, farmer=request.user) if farm_id else Farm(farmer=request.user)
    form = FarmForm(request.POST or None, instance=farm)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        messages.success(request, _('Farm changes saved.') if farm_id else _('Farm saved.'))
        if request.GET.get('return_to') == 'crop':
            return redirect(reverse('crop-add')+'?'+urlencode({'farm':saved.pk}))
        return redirect('farm-list')
    return render(request, 'crops/farm_form.html', {'form':form, 'farm':farm, 'is_edit':bool(farm_id), 'return_to_crop':request.GET.get('return_to')=='crop'})


@farmer_required
def farm_archive(request, farm_id):
    farm = get_object_or_404(Farm, pk=farm_id, farmer=request.user)
    if request.method == 'POST':
        with transaction.atomic():
            farm.archived_at = timezone.now()
            farm.save(update_fields=['archived_at'])
            farm.crops.filter(farmer=request.user, archived_at__isnull=True).update(archived_at=farm.archived_at)
        return redirect('farm-list')
    return render(request, 'crops/archive_confirm.html', {'object':farm, 'is_farm':True})


@farmer_required
def crop_archive(request, crop_id):
    crop = owned_crop(request, crop_id)
    if request.method == 'POST':
        crop.archived_at = timezone.now()
        crop.save(update_fields=['archived_at'])
        messages.success(request,_('Crop archived. Diagnosis history is preserved.'))
        return redirect('crop-list')
    return render(request, 'crops/archive_confirm.html', {'object':crop})


@farmer_required
def crop_restore(request,crop_id):
    crop=owned_crop(request,crop_id)
    if request.method=='POST':
        if not crop.farm_id or crop.farm.farmer_id!=request.user.pk or crop.farm.archived_at:
            messages.error(request,_('Reassign this crop to an active farm before restoring it.'))
            return redirect('crop-edit',crop_id=crop.pk)
        crop.archived_at=None
        crop.save(update_fields=['archived_at'])
        messages.success(request,_('Crop restored.'))
        return redirect('crop-list')
    return render(request,'crops/crop_restore_confirm.html',{'crop':crop})


@farmer_required
def farm_delete(request, farm_id):
    farm=get_object_or_404(Farm,pk=farm_id,farmer=request.user)
    if request.method=='POST':
        with transaction.atomic():
            farm=Farm.objects.select_for_update().get(pk=farm.pk,farmer=request.user)
            if farm.crops.exists():
                farm.archived_at=timezone.now()
                farm.save(update_fields=['archived_at'])
                farm.crops.filter(farmer=request.user,archived_at__isnull=True).update(archived_at=farm.archived_at)
                messages.success(request,_('Farm archived to preserve its crops and diagnosis history.'))
            else:
                farm.delete()
                messages.success(request,_('Farm deleted.'))
        return redirect('farm-list')
    return render(request,'crops/farm_delete_confirm.html',{'farm':farm,'has_crops':farm.crops.exists()})
