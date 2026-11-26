from django.db import migrations


def preserve_sites(apps, schema_editor):
    Crop = apps.get_model('crops', 'Crop')
    Farm = apps.get_model('crops', 'Farm')
    alias = schema_editor.connection.alias
    fields = ('country','country_name','region','subcounty','ward','locality','admin_area_id',
              'location','latitude','longitude','coordinate_source','coordinate_precision',
              'coordinate_address','coordinates_verified_at','legacy_location_text')
    for crop in Crop.objects.using(alias).filter(growing_location_mode='explicit').iterator():
        # Copy recorded data exactly. No geocoding, no city defaults, no spatial merging.
        farm = Farm.objects.using(alias).create(farmer_id=crop.farmer_id,name=crop.name,
                    **{field:getattr(crop,field) for field in fields})
        Crop.objects.using(alias).filter(pk=crop.pk).update(farm_id=farm.pk,growing_location_mode='farm')


class Migration(migrations.Migration):
    dependencies = [('crops','0005_crop_archived_at_farm_archived_at')]
    operations = [migrations.RunPython(preserve_sites, migrations.RunPython.noop)]
