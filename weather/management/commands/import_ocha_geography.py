"""Prefer explicitly published P-code parent links over cross-vintage spatial guesses."""
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from weather.models import AdministrativeArea
from weather.geography import fetch_json, consistent_parent


class Command(BaseCommand):
    help = 'Import licensed OCHA COD-AB GeoJSON hierarchy with stable P-codes; preserve retired reference IDs.'

    def add_arguments(self, parser):
        parser.add_argument('--countries', nargs='+', default=['ET','KE'])
        parser.add_argument('--local-dir', help='Directory containing hdx-eth.json/ocha-eth.zip and/or corresponding ken files.')
        parser.add_argument('--kenya-wards', action='store_true', help='Supplement Kenya with spatially verified geoBoundaries wards.')

    def handle(self, *args, **options):
        for country in options['countries']:
            country = country.upper()
            if country not in ('ET','KE'):
                raise CommandError('This reviewed source supports ET and KE; use import_geography for other countries.')
            iso3 = {'ET':'eth','KE':'ken'}[country]
            source = f'https://data.humdata.org/dataset/cod-ab-{iso3}'
            if options['local_dir']:
                directory = Path(options['local_dir'])
                metadata = json.loads((directory/f'hdx-{iso3}.json').read_text(encoding='utf-8'))['result']
                raw = (directory/f'ocha-{iso3}.zip').read_bytes()
            else:
                metadata = fetch_json(f'https://data.humdata.org/api/3/action/package_show?id=cod-ab-{iso3}')['result']
                resource = next(r for r in metadata['resources'] if r['name'].endswith('.geojson.zip'))
                req = urllib.request.Request(resource['url'], headers={'User-Agent':'FarmSraAI/1.0 OCHA-geography-import'})
                with urllib.request.urlopen(req, timeout=60) as response:
                    raw = response.read()
            if metadata.get('license_id') != 'cc-by-igo':
                raise CommandError('Source license has changed; review before importing.')
            layers = {}
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                for name in archive.namelist():
                    match = re.search(r'_admin([0-4])\.geojson$',name)
                    if match:
                        layers[int(match[1])] = json.loads(archive.read(name))['features']
            if 0 not in layers or 1 not in layers:
                raise CommandError('Incomplete administrative archive.')
            with transaction.atomic():
                root = AdministrativeArea.objects.get(pk='iso3166:'+country)
                root.geometry = layers[0][0]['geometry']; root.save(update_fields=['geometry'])
                imported = []
                for level in sorted(layers):
                    if not level:
                        continue
                    for feature in layers[level]:
                        props=feature['properties']; code=props[f'adm{level}_pcode']
                        if props.get('adm0_pcode') != country or not code:
                            raise CommandError('Missing or inconsistent country/P-code.')
                        parent_id = root.pk if level == 1 else 'hdx:'+country+':'+props[f'adm{level-1}_pcode']
                        parent = AdministrativeArea.objects.get(pk=parent_id, country_code=country)
                        area,_ = AdministrativeArea.objects.update_or_create(pk='hdx:'+country+':'+code, defaults={
                            'parent':parent,'country_code':country,'iso3':iso3.upper(),'level':level,
                            'name':props[f'adm{level}_name'],'geometry':feature['geometry'],
                            'division_name':({'ET':{1:'Region',2:'Zone',3:'Woreda'},'KE':{1:'County',2:'Constituency'}}[country]).get(level,'Locality'),
                            'source':source,'source_version':props.get('version',''),
                            'source_year':props.get('valid_on','')[:4], 'license':metadata['license_title'],'active':True})
                        imported.append(area.pk)
                    self.stdout.write(f'{country} ADM{level}: {len(layers[level])} records using source P-code parents.')
                # Keep old referenced rows intact but exclude superseded branches from new choices.
                AdministrativeArea.objects.filter(country_code=country,level__gt=0).filter(
                    Q(pk__startswith='hdx:'+country+':') | Q(source='')
                ).exclude(source_metadata__has_key='verified_parent').exclude(pk__in=imported).update(active=False)
            if country == 'KE' and options['kenya_wards']:
                if AdministrativeArea.objects.filter(country_code='KE',division_name='Ward',source_metadata__verified_source__startswith='https://www.iebc.or.ke/').exists():
                    self.stdout.write('Verified IEBC ward catalogue already installed; spatial ward supplementation skipped.')
                    continue
                metadata = fetch_json('https://www.geoboundaries.org/api/current/gbOpen/KEN/ADM3/')
                features = fetch_json(metadata['gjDownloadURL'])['features']
                parents = list(AdministrativeArea.objects.filter(country_code='KE',level=2,active=True))
                accepted = 0
                for feature in features:
                    parent = consistent_parent(feature['geometry'],parents,3)
                    if parent is None:
                        continue
                    props=feature['properties']
                    AdministrativeArea.objects.update_or_create(pk='gb:KE:'+props['shapeID'],defaults={
                        'parent':parent,'country_code':'KE','level':3,'name':props['shapeName'],
                        'division_name':'Ward','geometry':feature['geometry'],'source':'https://www.geoboundaries.org/api/current/gbOpen/KEN/ADM3/',
                        'source_version':metadata['boundaryID'],'source_year':metadata.get('boundaryYearRepresented',''),
                        'license':metadata.get('boundaryLicense',''),'active':True})
                    accepted += 1
                self.stdout.write(f'KE wards: {accepted}/{len(features)} geographically consistent; remaining branches use map fallback.')
