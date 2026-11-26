"""Dropdown-only farm registration; coordinates are optional independent provenance."""
from django import forms
from django.conf import settings
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from .models import AdministrativeArea
from .geography import country_choices, structured_values, formatted_address


class AdministrativeLocationMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._old_location=self.instance.location
        self._old_area=self.instance.admin_area_id
        self._old_country=self.instance.country
        self.fields['country']=forms.ChoiceField(choices=[('',_('Select country'))]+country_choices(),label=_('Country'),error_messages={'required':_('Select country')})
        choices=AdministrativeArea.objects.filter(active=True,level__gt=0).filter(Q(selectable=True)|Q(pk=self.instance.admin_area_id))
        self.fields['area_id']=forms.ModelChoiceField(queryset=choices,required=False,widget=forms.HiddenInput(),label=_('Location'))
        if self.instance.admin_area_id:
            self.initial['area_id']=self.instance.admin_area_id

    @property
    def location_config(self):
        area_id=self.data.get('area_id') if self.is_bound else self.initial.get('area_id')
        node=AdministrativeArea.objects.filter(pk=area_id).first() if area_id else None
        return {'country':self['country'].value(), 'chain':[p.pk for p in node.ancestors() if p.level] if node else [],
                'hierarchies':getattr(settings,'FARM_ADMIN_HIERARCHIES',{})}

    def clean(self):
        values=super().clean()
        country,area=values.get('country'),values.get('area_id')
        root=AdministrativeArea.objects.filter(country_code=country,level=0,active=True).first() if country else None
        if country and not root:
            self.add_error('country',_('Country data is unavailable. Please ask the administrator to import the geography dataset.'))
        if area and (area.country_code!=country or any(p.country_code!=country or not p.active for p in area.ancestors())):
            self.add_error('area_id',_('The administrative area does not belong to the selected country.'))
        elif root and not area and root.children.filter(active=True).exists() and 'area_id' not in self.errors:
            self.add_error('area_id',_('Select a region or county. More detailed levels are optional.'))
        return values

    def save(self,commit=True):
        instance=super().save(commit=False)
        area=self.cleaned_data.get('area_id')
        values=structured_values(area,self.cleaned_data['country'])
        for key,value in values.items():
            setattr(instance,key,value)
        instance.admin_area=area
        instance.location=formatted_address(values)
        changed=self._old_area!=instance.admin_area_id or self._old_country!=instance.country
        if self._old_location and self._old_location!=instance.location and not instance.legacy_location_text:
            instance.legacy_location_text=self._old_location
        if changed and instance.coordinate_address:
            # Keep historical coordinates/provenance but invalidate their address signature.
            instance.coordinate_address='retired:'+instance.coordinate_address
        elif self._old_area and instance.coordinate_address==self._old_location:
            instance.coordinate_address=instance.location
        if commit:
            instance.save()
        return instance
