from django import forms
from django.utils.translation import gettext_lazy as _
from .coordinates import saved_coordinates, save_coordinates
from .geography import country_choices, structured_values, formatted_address, contains
from .models import AdministrativeArea


class StructuredLocationMixin:
    """New browser forms use IDs + confirmed pin; old records remain a guided legacy path."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        initial_country = getattr(self.instance, 'country', '')
        choices = country_choices()
        if initial_country and initial_country not in dict(choices):
            choices.append((initial_country, initial_country))
        self.fields['country'] = forms.ChoiceField(choices=[('', _('Select country'))]+choices, required=False, label=_('Country'))
        self.fields['area_id'] = forms.ModelChoiceField(queryset=AdministrativeArea.objects.filter(active=True, level__gt=0), required=False, widget=forms.HiddenInput())
        self.fields['location_schema'] = forms.CharField(initial='structured-v1', required=False, widget=forms.HiddenInput())
        self.fields['pin_latitude'] = forms.FloatField(min_value=-90, max_value=90, required=False, label=_('Latitude'), widget=forms.NumberInput(attrs={'id':'id_latitude', 'step':'any'}))
        self.fields['pin_longitude'] = forms.FloatField(min_value=-180, max_value=180, required=False, label=_('Longitude'), widget=forms.NumberInput(attrs={'id':'id_longitude', 'step':'any'}))
        self.fields['pin_confirmed'] = forms.BooleanField(required=False, label=_('I confirm this pin marks my registered farm or crop growing location.'), widget=forms.CheckboxInput(attrs={'id':'id_confirm'}))
        for name in ('region', 'subcounty', 'ward', 'town', 'locality', 'location'):
            if name in self.fields:
                self.fields[name].required = False
                self.fields[name].widget = forms.HiddenInput()
        if getattr(self.instance, 'admin_area_id', None):
            self.initial['area_id'] = self.instance.admin_area_id
        self._pin = saved_coordinates(self.instance) if hasattr(self.instance, 'latitude') else None
        from .coordinates import address_for
        self._original_location = address_for(self.instance)
        self._original_admin_id = getattr(self.instance,'admin_area_id',None)
        if self._pin and self._pin['precision'] == 'farm':
            self.initial.update(pin_latitude=self._pin['lat'], pin_longitude=self._pin['lon'])
        self._structured = False

    @property
    def legacy_location(self):
        retired = getattr(self.instance, 'admin_area_id', None) and not self.instance.admin_area.active
        return not self.instance._state.adding and bool(retired or not self._pin or self._pin['precision'] != 'farm')

    @property
    def location_config(self):
        area_id = self.data.get('area_id') if self.is_bound else self.initial.get('area_id')
        node = AdministrativeArea.objects.filter(pk=area_id).first() if area_id else None
        pin = self._pin
        if self.is_bound:
            try:
                from .services import valid_coordinates
                lat, lon = float(self.data.get('pin_latitude')), float(self.data.get('pin_longitude'))
                pin = {'lat':lat, 'lon':lon, 'precision':'farm'} if valid_coordinates(lat,lon) else None
            except (TypeError, ValueError):
                pin = None
        center = [pin['lat'], pin['lon']] if pin else [0, 0]
        from .maps import map_options
        from django.conf import settings
        return {**map_options(), 'hierarchies':getattr(settings, 'FARM_ADMIN_HIERARCHIES', {}), 'country': self.data.get('country','') if self.is_bound else self.initial.get('country', getattr(self.instance, 'country', '')),
                'chain': [p.pk for p in node.ancestors() if p.level] if node else [],
                'center':center, 'zoom':13 if pin else 2,
                'pin':[pin['lat'],pin['lon']] if pin and pin['precision']=='farm' else None}

    def clean(self):
        values = super().clean()
        self._structured = values.get('location_schema') == 'structured-v1'
        if not self._structured:
            return values  # Backward-compatible submissions remain unverified legacy text.
        if values.get('growing_location_mode') == 'farm':
            if not values.get('farm'):
                self.add_error('farm', _('Select one of your registered farms.'))
            return values
        country, area = values.get('country'), values.get('area_id')
        if not country:
            self.add_error('country', _('Select country'))
        elif not AdministrativeArea.objects.filter(level=0, country_code=country, active=True).exists():
            self.add_error('country', _('Country data is unavailable. Please ask the administrator to import the geography dataset.'))
        if area and area.country_code != country:
            self.add_error('area_id', _('The administrative area does not belong to the selected country.'))
        if area and any(node.country_code != country for node in area.ancestors()):
            self.add_error('area_id', _('The administrative area does not belong to the selected country.'))
        lat, lon = values.get('pin_latitude'), values.get('pin_longitude')
        if lat is None or lon is None or not values.get('pin_confirmed'):
            self.add_error(None, _('Confirm the actual farm pin before saving. Missing detailed areas may be skipped.'))
        else:
            from .services import valid_coordinates
            if not valid_coordinates(lat, lon):
                self.add_error(None, _('The supplied coordinates are invalid.'))
            check_area = area or AdministrativeArea.objects.filter(country_code=country, level=0).first()
            if check_area and check_area.geometry and not contains(check_area.geometry, lat, lon):
                self.add_error(None, _('The pin is outside the selected administrative area. Correct the selection or select a less detailed area.'))
        trusted = structured_values(area, country or '')
        values.update({key:value for key,value in trusted.items() if key in self.fields})
        return values

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self._structured and self.cleaned_data.get('growing_location_mode') != 'farm':
            if self._original_location and not self._original_admin_id and not instance.legacy_location_text:
                instance.legacy_location_text = self._original_location
            values = structured_values(self.cleaned_data.get('area_id'), self.cleaned_data.get('country') or '')
            for field, value in values.items():
                if hasattr(instance, field):
                    setattr(instance, field, value)
            instance.admin_area = self.cleaned_data.get('area_id')
            if hasattr(instance, 'location'):
                instance.location = formatted_address(values)
            # Stage coordinates before the first save; provenance must match the new address.
            from .coordinates import address_for
            from django.utils import timezone
            instance.latitude, instance.longitude = self.cleaned_data['pin_latitude'], self.cleaned_data['pin_longitude']
            instance.coordinate_source, instance.coordinate_precision = 'map_confirmed', 'farm'
            instance.coordinate_address = address_for(instance)
            instance.coordinates_verified_at = timezone.now()
        if commit:
            instance.save()
            if hasattr(self, 'save_m2m'):
                self.save_m2m()
        return instance
