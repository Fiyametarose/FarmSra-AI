from .models import Farm


def sync_profile_farm(user):
    """Copy an explicitly saved profile; never infer crop ownership from a town name."""
    values = {field:getattr(user, field) for field in ('country','country_name','region','subcounty','ward','locality','town',
              'admin_area_id','latitude','longitude','coordinate_source','coordinate_precision','coordinate_address','coordinates_verified_at','legacy_location_text')}
    values.update(name=user.farm_name, location=user.farm_location)
    farm, _ = Farm.objects.update_or_create(farmer=user, is_profile=True, defaults=values)
    return farm
