import warnings
import uuid
from datetime import timedelta

from django import forms
from django.conf import settings
from django.utils import timezone
from PIL import Image, UnidentifiedImageError
from django.utils.translation import gettext_lazy as _
from django.db.models import Q

from crops.models import Crop
from weather.models import AdministrativeArea

from .models import CaseFollowUp, DiagnosisCase


def validate_crop_image(upload):
    if upload.size > settings.MAX_UPLOAD_SIZE:
        limit = "10 MB" if settings.MAX_UPLOAD_SIZE == 10 * 1024 * 1024 else f"{settings.MAX_UPLOAD_SIZE} bytes"
        raise forms.ValidationError(_("The image must be %(limit)s or smaller.") % {"limit": limit})
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(upload)
            width, height = image.size
            image_format = image.format
            if width * height > settings.MAX_DECODED_IMAGE_PIXELS:
                raise forms.ValidationError(_("The decoded image dimensions are too large."))
            image.verify()
    except forms.ValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, UnidentifiedImageError, OSError, SyntaxError):
        raise forms.ValidationError(_("Upload a valid, uncorrupted image.")) from None
    finally:
        upload.seek(0)
    if image_format not in {"JPEG", "PNG", "WEBP"}:
        raise forms.ValidationError(_("Use a JPEG, PNG, or WebP image."))
    return upload


class DiagnosisUploadForm(forms.ModelForm):
    country = forms.ChoiceField(required=False, label=_("Country"))
    area_id = forms.ModelChoiceField(queryset=AdministrativeArea.objects.none(), required=False, widget=forms.HiddenInput(), label=_("Location"))

    class Meta:
        model = DiagnosisCase
        fields = ("registered_crop", "image", "symptoms")
        labels = {"registered_crop": _("Registered crop (optional)"), "symptoms": _("Additional Symptoms (optional)")}
        widgets = {
            "symptoms": forms.Textarea(attrs={"rows": 4, "placeholder": _("Describe visible changes (optional)")}),
            "image": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp", "aria-describedby": "photo-help"}),
        }

    def __init__(self, *args, farmer=None, crop_species=None, **kwargs):
        from weather.geography import country_choices
        self.farmer = farmer
        self.crop_species = crop_species
        super().__init__(*args, **kwargs)
        self.fields['image'].required = True
        self.fields['registered_crop'].required = False
        self.fields['registered_crop'].empty_label = _("No registered crop \u2014 Quick diagnosis")
        if farmer and crop_species:
            self.fields['registered_crop'].queryset = farmer.registered_crops.filter(
                archived_at__isnull=True, species=crop_species,
            ).filter(Q(farm__isnull=True) | Q(farm__farmer=farmer, farm__archived_at__isnull=True)).select_related('farm')
        else:
            self.fields['registered_crop'].queryset = Crop.objects.none()
        self.fields['registered_crop'].label_from_instance = lambda crop: ' - '.join(
            value for value in (crop.name, crop.farm.name if crop.farm_id else '') if value)
        self.fields['country'].choices = [('', _('Select country'))] + (country_choices() if farmer else [])
        self.fields['area_id'].queryset = AdministrativeArea.objects.filter(active=True, selectable=True, level__gt=0) if farmer else AdministrativeArea.objects.none()

    @property
    def location_config(self):
        from weather.models import AdministrativeArea
        value = self['area_id'].value()
        node = self.fields['area_id'].queryset.filter(pk=value).first() if value else None
        return {'country': self['country'].value(), 'chain': [p.pk for p in node.ancestors() if p.level] if node else [],
                'hierarchies': getattr(settings, 'FARM_ADMIN_HIERARCHIES', {})}

    @property
    def selected_crop(self):
        value = self['registered_crop'].value()
        try:
            return self.fields['registered_crop'].queryset.filter(pk=value).first() if value else None
        except (ValueError, forms.ValidationError):
            return None

    @property
    def selected_location_summary(self):
        from .locations import crop_location_name
        crop = self.selected_crop
        return crop_location_name(crop) if crop else ''

    def clean(self):
        from weather.models import AdministrativeArea
        values = super().clean()
        crop = values.get('registered_crop')
        if crop:
            if crop.farmer_id != getattr(self.farmer, 'pk', None):
                self.add_error('registered_crop', _('Select one of your registered crops.'))
            if crop.species != self.crop_species:
                self.add_error('registered_crop', _('The registered crop must match the selected species.'))
            return values
        country, area = values.get('country'), values.get('area_id')
        if area and (area.country_code != country or any(p.country_code != country or not p.active for p in area.ancestors())):
            self.add_error('area_id', _('The administrative area does not belong to the selected country.'))
        if country and not AdministrativeArea.objects.filter(country_code=country, level=0, active=True).exists():
            self.add_error('country', _('Country data is unavailable. Please ask the administrator to import the geography dataset.'))
        return values

    def save(self, commit=True):
        from .locations import upload_location_snapshot
        case = super().save(commit=False)
        case.growing_location_snapshot = upload_location_snapshot(
            self.farmer, self.cleaned_data.get('registered_crop'), self.cleaned_data.get('country'), self.cleaned_data.get('area_id'),
        )
        case.location = case.growing_location_snapshot['name']
        case.location_source = ''
        if commit:
            case.save()
        return case

    def clean_image(self):
        return validate_crop_image(self.cleaned_data['image'])


class CaseFollowUpForm(forms.ModelForm):
    request_token = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4,
        error_messages={'required':_('Reload the follow-up form and try again.'), 'invalid':_('Reload the follow-up form and try again.'), 'unique':_('Reload the follow-up form and try again.')})

    class Meta:
        model = CaseFollowUp
        fields = ("condition", "symptoms", "image", "observed_at", "notes", "actions_taken", "request_token")
        labels = {'condition':_('Crop condition'), 'symptoms':_('Changes in symptoms'),
                  'image':_('New crop photograph (optional)'), 'observed_at':_('Observation date and time'),
                  'actions_taken':_('Actions or treatments attempted (optional)')}
        error_messages = {'request_token':{'unique':_('Reload the follow-up form and try again.')},
                          'observed_at':{'required':_('Select an observation date and time.'), 'invalid':_('Enter a valid observation date and time.')}}
        widgets = {
            "observed_at": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "symptoms": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 2}),
            "actions_taken": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['condition'].required = True
        self.fields['condition'].choices = [('', _('Select the crop condition'))] + list(CaseFollowUp.Condition.choices)
        self.fields['condition'].error_messages.update(required=_('Select the crop condition'), invalid_choice=_('Select a valid crop condition.'))
        for name in ('condition','symptoms','image','observed_at','actions_taken'):
            self.fields[name].widget.attrs['class']='form-control'
        self.fields['image'].widget.attrs['accept'] = 'image/jpeg,image/png,image/webp'
        self.fields["observed_at"].widget.format = "%Y-%m-%dT%H:%M"
        self.fields["observed_at"].initial = lambda: timezone.localtime().replace(second=0, microsecond=0)

    def clean_image(self):
        upload = self.cleaned_data.get("image")
        return validate_crop_image(upload) if upload else None

    def clean_observed_at(self):
        observed_at = self.cleaned_data["observed_at"]
        if observed_at > timezone.now() + timedelta(minutes=5):
            raise forms.ValidationError(_("The observation time cannot be in the future."))
        return observed_at

    def clean(self):
        cleaned = super().clean()
        if not any(cleaned.get(field) for field in ("condition", "symptoms", "image", "notes", "actions_taken")):
            raise forms.ValidationError(_("Add symptoms, a photograph, notes, or actions taken."))
        return cleaned
