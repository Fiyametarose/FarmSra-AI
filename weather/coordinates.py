"""Persisted location provenance, shared by registered crops and farm profiles."""
from django.db import models
from django.db.models import Q


class RegisteredCoordinates(models.Model):
    legacy_location_text = models.TextField(blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    coordinate_source = models.CharField(max_length=32, blank=True)
    coordinate_precision = models.CharField(max_length=16, blank=True)
    coordinate_address = models.TextField(blank=True)
    coordinates_verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
        constraints = [models.CheckConstraint(
            condition=(Q(latitude__isnull=True, longitude__isnull=True) |
                       Q(latitude__isnull=False, longitude__isnull=False,
                         latitude__gte=-90, latitude__lte=90, longitude__gte=-180, longitude__lte=180)),
            name='%(app_label)s_%(class)s_coordinate_pair',
        )]


def address_for(instance):
    return instance.location if hasattr(instance, 'location') else instance.farm_location


def saved_coordinates(instance):
    from .services import valid_coordinates
    if (instance.latitude is not None and instance.longitude is not None
            and instance.coordinates_verified_at and instance.coordinate_source
            and instance.coordinate_address == address_for(instance)
            and valid_coordinates(instance.latitude, instance.longitude)):
        return {'name': address_for(instance), 'lat': instance.latitude, 'lon': instance.longitude,
                'precision': instance.coordinate_precision, 'coordinate_source': instance.coordinate_source}
    return None


def save_coordinates(instance, lat, lon, source, precision, expected_address=None):
    """Do not overwrite concurrent address edits or a farmer-confirmed map pin."""
    from django.utils import timezone
    from .services import valid_coordinates
    if not valid_coordinates(lat, lon):
        raise ValueError('Invalid coordinates')
    address = address_for(instance)
    if expected_address is not None and address != expected_address:
        return False
    values = dict(latitude=lat, longitude=lon, coordinate_source=source,
                  coordinate_precision=precision, coordinate_address=address,
                  coordinates_verified_at=timezone.now())
    if instance.pk and not instance._state.adding:
        query = instance._meta.model.objects.filter(pk=instance.pk)
        if hasattr(instance, 'location'):
            query = query.filter(location=address)
        else:
            query = query.filter(**{field: getattr(instance, field) for field in
                                 ('country', 'region', 'subcounty', 'ward', 'town', 'locality')})
        if source != 'map_confirmed':
            query = query.exclude(coordinate_source='map_confirmed', coordinate_address=address)
        if not query.update(**values):
            return False
    for field, value in values.items():
        setattr(instance, field, value)
    return True
