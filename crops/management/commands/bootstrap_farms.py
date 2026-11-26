from django.core.management.base import BaseCommand
from users.models import User
from crops.farms import sync_profile_farm


class Command(BaseCommand):
    help = 'Preserve legacy profiles as separate farms; never infer which farm owns a crop.'

    def handle(self, *args, **options):
        created = 0
        for farmer in User.objects.filter(role='farmer'):
            if farmer.farms.filter(is_profile=True).exists():
                continue
            if farmer.farm_location or farmer.latitude is not None:
                sync_profile_farm(farmer)
                created += 1
        self.stdout.write(f'Preserved {created} legacy profiles as farms; existing crops/addresses/diagnoses unchanged. Review locations through Manage farms.')
