from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Crop, Farm
from weather.admin_forms import AdministrativeLocationMixin

class CropForm(forms.ModelForm):
    class Meta:
        model = Crop
        fields = ("name", "species", "planting_date", "farm")
        labels = {'name': _('Crop name'), 'species': _('Species'), 'planting_date': _('Planting date'), 'farm': _('Registered farm')}
        widgets = {
            "planting_date": forms.DateInput(format='%Y-%m-%d',attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, farmer=None, **kwargs):
        super().__init__(*args, **kwargs)
        owner = farmer or (self.instance.farmer if self.instance.farmer_id else None)
        self.fields['farm'].required = True
        self.fields['species'].choices=[(value,_(label)) for value,label in Crop.Species.choices]
        self.fields['farm'].queryset = Farm.objects.filter(farmer=owner, archived_at__isnull=True) if owner else Farm.objects.none()
        self.fields['farm'].label_from_instance=lambda farm: ' — '.join(value for value in (farm.name or str(_('Registered farm')),farm.location) if value)
        if not self.is_bound and not self.instance.farm_id:
            farms = list(self.fields['farm'].queryset[:2])
            if len(farms) == 1:
                self.initial['farm'] = farms[0].pk

    def clean(self):
        values = super().clean()
        return values

    def save(self, commit=True):
        crop = super().save(commit=False)
        # Retain legacy address/coordinates for audit; normal UI always references a farm.
        crop.growing_location_mode = 'farm'
        if commit:
            crop.save()
        return crop

    def clean_species(self):
        species = self.cleaned_data.get("species")
        if self.instance and self.instance.pk:
            if species != self.instance.species and self.instance.diagnoses.exists():
                raise forms.ValidationError(_("Cannot change the species of a crop that has associated diagnosis cases."))
        return species

    def clean_planting_date(self):
        planting_date = self.cleaned_data.get("planting_date")
        if planting_date:
            from datetime import date
            if planting_date > date.today():
                raise forms.ValidationError(_("Planting date cannot be in the future."))
        return planting_date


class FarmForm(AdministrativeLocationMixin, forms.ModelForm):
    class Meta:
        model = Farm
        fields = ('name', 'country')

    def clean_name(self):
        value = self.cleaned_data.get('name', '').strip()
        if not value:
            raise forms.ValidationError(_('Farm name is required.'))
        return value
