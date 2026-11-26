import urllib.request
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from weather.geography import fetch_json, consistent_parent
from weather.models import AdministrativeArea


class Command(BaseCommand):
    help = 'Import GeoNames ISO countries and sourced geoBoundaries administrative divisions; never delete existing IDs.'

    def add_arguments(self, parser):
        parser.add_argument('--countries', nargs='+', default=['ET', 'KE'])
        parser.add_argument('--max-level', type=int, default=4)

    def handle(self, *args, **options):
        request = urllib.request.Request('https://download.geonames.org/export/dump/countryInfo.txt', headers={'User-Agent':'FarmSraAI/1.0 geography-import'})
        with urllib.request.urlopen(request, timeout=30) as response:
            text = response.read().decode('utf-8')
        for line in text.splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            AdministrativeArea.objects.update_or_create(pk='iso3166:'+fields[0], defaults={
                'country_code':fields[0], 'iso3':fields[1], 'name':fields[4], 'level':0,
                'source':'https://www.geonames.org/countries/', 'license':'GeoNames CC BY 4.0', 'active':True})
        self.stdout.write(f'Imported {AdministrativeArea.objects.filter(level=0).count()} countries.')
        for country in options['countries']:
            if AdministrativeArea.objects.filter(country_code=country.upper(), active=True, source__startswith='https://data.humdata.org/').exists():
                self.stdout.write(f'{country}: keeping reviewed OCHA P-code hierarchy; use import_ocha_geography to update it.')
                continue
            root = AdministrativeArea.objects.get(pk='iso3166:'+country.upper())
            parents = [root]
            collection = 'gbHumanitarian' if country.upper() == 'ET' else 'gbOpen'
            for level in range(0, min(options['max_level'], 4)+1):
                url = f'https://www.geoboundaries.org/api/current/{collection}/{root.iso3}/ADM{level}/'
                try:
                    metadata = fetch_json(url)
                    features = fetch_json(metadata['gjDownloadURL'])['features']
                except Exception as exc:
                    self.stdout.write(f'{country} ADM{level} unavailable ({type(exc).__name__}); no options fabricated.')
                    if level:
                        break
                    continue
                if level == 0:
                    root.geometry = features[0]['geometry']
                    root.save(update_fields=['geometry'])
                    continue
                imported, skipped = [], 0
                with transaction.atomic():
                    for feature in features:
                        geometry, props = feature['geometry'], feature['properties']
                        parent = consistent_parent(geometry, parents, level)
                        if parent is None:
                            skipped += 1
                            continue
                        area, _ = AdministrativeArea.objects.update_or_create(pk=f'gb:{country}:{props["shapeID"]}', defaults={
                            'parent':parent, 'country_code':country, 'level':level, 'name':props['shapeName'],
                            'division_name':metadata.get('boundaryCanonical',''), 'geometry':geometry,
                            'source':url, 'source_version':metadata['boundaryID'], 'source_year':metadata.get('boundaryYearRepresented',''),
                            'license':metadata.get('boundaryLicense',''), 'active':True})
                        imported.append(area)
                    # Retain old IDs for existing registrations, but do not offer
                    # retired/uncertain branches as current selector choices.
                    AdministrativeArea.objects.filter(country_code=country,level=level,pk__startswith='gb:'+country+':').exclude(pk__in=[area.pk for area in imported]).update(active=False)
                self.stdout.write(f'{country} ADM{level}: {len(imported)} imported, {skipped} ambiguous/inconsistent parents omitted; vintage {metadata.get("boundaryYearRepresented")}.')
                parents = imported
                if not parents:
                    break
