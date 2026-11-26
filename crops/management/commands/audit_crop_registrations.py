"""Read-only audit: never infer crops/species from a farm name."""
import json
from django.core.management.base import BaseCommand
from django.db.models import F
from crops.models import Farm,Crop
from diagnoses.models import DiagnosisCase


class Command(BaseCommand):
    help='Report farm/crop persistence and hidden/inconsistent relationships without changing data.'

    def add_arguments(self,parser):
        parser.add_argument('--farmer-id',type=int)

    def handle(self,*args,**options):
        farms=Farm.objects.all();crops=Crop.objects.all();cases=DiagnosisCase.objects.all()
        if options.get('farmer_id'):
            farms=farms.filter(farmer_id=options['farmer_id']);crops=crops.filter(farmer_id=options['farmer_id']);cases=cases.filter(farmer_id=options['farmer_id'])
        result={'farms':farms.count(),'crops':crops.count(),'active_crops':crops.filter(archived_at__isnull=True).count(),
            'archived_crops':crops.filter(archived_at__isnull=False).count(),'diagnoses':cases.count(),
            'farms_without_crops':list(farms.filter(crops__isnull=True).values_list('pk',flat=True)),
            'unassigned_crops':list(crops.filter(farm__isnull=True).values_list('pk',flat=True)),
            'foreign_farm_links':list(crops.filter(farm__isnull=False).exclude(farmer_id=F('farm__farmer_id')).values_list('pk',flat=True)),
            'active_crops_on_archived_farms':list(crops.filter(archived_at__isnull=True,farm__archived_at__isnull=False).values_list('pk',flat=True)),
            'foreign_case_crop_links':list(cases.filter(registered_crop__isnull=False).exclude(farmer_id=F('registered_crop__farmer_id')).values_list('pk',flat=True))}
        self.stdout.write(json.dumps(result,default=str,indent=2))
