"""Explicit upload location evidence; never infer a quick case's farm from a profile."""
from django.utils import timezone


def crop_location_name(crop):
    return crop.farm.location if crop.farm_id else crop.location


def upload_location_snapshot(farmer, crop=None, country='', area=None):
    from weather.services import registered_weather_location, administrative_weather_point, weather_point_is_usable
    from weather.geography import structured_values, formatted_address
    snapshot = {'version': 1, 'kind': 'standalone', 'name': '', 'country': country or '',
                'admin_area_id': None, 'point': None, 'captured_at': timezone.now().isoformat()}
    if crop:
        # An associated farm always wins, including legacy crop registrations.
        owner = crop.farm if crop.farm_id else crop
        if crop.farm_id:
            point = registered_weather_location(farmer, farm=crop.farm, resolve_missing=False)[0]
        else:
            # A crop with no own usable location must not inherit the profile.
            from weather.coordinates import saved_coordinates
            point = saved_coordinates(crop)
            if not weather_point_is_usable(point) and crop.admin_area_id:
                point = administrative_weather_point(crop.admin_area, crop.location)
        snapshot.update(kind='registered_crop', name=crop_location_name(crop), country=owner.country,
                        admin_area_id=owner.admin_area_id, crop_id=str(crop.pk),
                        point=point if weather_point_is_usable(point) else None)
        snapshot['farm'] = None if not crop.farm_id else {
            'id': str(crop.farm_id), 'name': crop.farm.name, 'location': crop.farm.location,
            'country': crop.farm.country, 'admin_area_id': crop.farm.admin_area_id,
            'latitude': point['lat'] if point else None, 'longitude': point['lon'] if point else None,
        }
    elif country:
        values = structured_values(area, country)
        name = formatted_address(values)
        point = administrative_weather_point(area, name) if area else None
        snapshot.update(name=name, admin_area_id=area.pk if area else None, point=point)
        if area:
            snapshot.update(source=area.source, source_year=area.source_year, source_version=area.source_version)
    if snapshot['admin_area_id']:
        from weather.models import AdministrativeArea
        selected = AdministrativeArea.objects.filter(pk=snapshot['admin_area_id']).first()
        if selected:
            snapshot['administrative_selection'] = [
                {'id': node.pk, 'name': node.name, 'level': node.level}
                for node in selected.ancestors()
            ]
    return snapshot
