from django.core.management.base import BaseCommand
from weather.models import AdministrativeArea
from weather.geography import consistent_parent


class Command(BaseCommand):
    help='Retire uncertain administrative branches from selectors without deleting any IDs or registrations.'
    def add_arguments(self, parser):
        parser.add_argument('--countries',nargs='+',default=['ET','KE','UG'])
    def handle(self,*args,**options):
        retired=0
        for country in options['countries']:
            parents=list(AdministrativeArea.objects.filter(country_code=country,level=0,active=True))
            for level in range(1,7):
                valid=[]
                for area in AdministrativeArea.objects.filter(country_code=country,level=level,active=True).iterator():
                    if area.source_metadata.get('verified_parent') and area.parent_id and AdministrativeArea.objects.filter(pk=area.parent_id,active=True,country_code=country).exists():
                        valid.append(area)
                        continue  # Published codes may have no polygon; never infer electoral ancestry spatially.
                    if area.source.startswith('https://data.humdata.org/') and area.parent_id in {p.pk for p in parents}:
                        valid.append(area)
                        continue  # Source-published P-code ancestry supersedes cross-vintage polygon inference.
                    parent=consistent_parent(area.geometry,parents,level)
                    if parent is not None and parent.pk == area.parent_id:
                        valid.append(area)
                    else:
                        AdministrativeArea.objects.filter(pk=area.pk).update(active=False)
                        retired+=1
                parents=valid
        self.stdout.write(f'Retired {retired} uncertain choices; existing IDs, geometry, and registrations preserved.')
