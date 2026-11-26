"""Integrate reviewed published rows without deleting or blanket-retiring existing areas."""
import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from weather.nationwide import integrate
from weather.models import AdministrativeArea


class Command(BaseCommand):
    help = 'Add verified nationwide geographic records from a provenance manifest; dry-run by default.'

    def add_arguments(self, parser):
        parser.add_argument('--manifest',type=Path,required=True)
        parser.add_argument('--apply',action='store_true')

    def handle(self,*args,**options):
        payload=json.loads(options['manifest'].read_text(encoding='utf-8'))
        records=payload['records']
        ids=[row['id'] for row in records]
        if len(ids)!=len(set(ids)):
            raise CommandError('Duplicate source IDs in manifest.')
        if payload.get('nationwide'):
            wards=[row for row in records if row['country']=='KE' and row['division']=='Ward']
            counties={row['metadata']['county_code'] for row in wards}
            constituencies={row['parent'] for row in wards}
            if len(wards)!=1450 or len(counties)!=47 or len(constituencies)!=290:
                raise CommandError('Nationwide electoral manifest must contain 1450 wards, 290 constituencies and 47 counties.')
        with transaction.atomic():
            result=integrate(records)
            if payload.get('nationwide'):
                # Preserve legacy IDs/geometry/registrations but do not advertise
                # unmatched source spellings or reserve polygons as official wards.
                uncertain=AdministrativeArea.objects.filter(country_code='KE',pk__startswith='gb:KE:',division_name='Ward',active=True).exclude(source_metadata__has_key='verified_source')
                result['unmatched_legacy_wards_retained']=uncertain.count()
                for area in uncertain.defer('geometry'):
                    area.selectable=False
                    area.source_metadata={**area.source_metadata,'catalogue_review':'No unambiguous official IEBC code match; preserved for correction.'}
                    area.save(update_fields=['selectable','source_metadata'])
            if not options['apply']:
                transaction.set_rollback(True)
        self.stdout.write(json.dumps({'applied':options['apply'],'records':len(records),**result},sort_keys=True))
