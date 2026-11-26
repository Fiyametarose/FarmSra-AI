import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from users.demo import DemoSetup, write_json


class Command(BaseCommand):
    help = 'Preview or explicitly apply tracked, local-only demonstration records.'

    def add_arguments(self, parser):
        parser.add_argument('--config', default='.artifacts/demo/config.json')
        modes = parser.add_mutually_exclusive_group()
        modes.add_argument('--apply', action='store_true')
        modes.add_argument('--dry-run', action='store_true')
        parser.add_argument('--cleanup', action='store_true')
        parser.add_argument('--confirm')
        parser.add_argument('--profiles-only', action='store_true', help='Update existing owned profiles and simulated verification only.')
        parser.add_argument('--advisories', action='store_true', help='Enqueue up to three representative jobs once; no automatic retry.')

    def handle(self, *args, **options):
        config = Path(options['config'])
        if not config.is_file():
            raise CommandError('Supply the ignored local demo config; no credentials are embedded in this command.')
        demo = DemoSetup(config)
        if options['cleanup']:
            demo.guard()
            if options['apply']:
                demo.cleanup(options['confirm'])
                result = {'cleanup':'completed', 'owner':demo.ledger['owner']}
            else:
                result = {'cleanup':'preview only', 'tracked_records':len(demo.ledger['records']), 'owner':demo.ledger['owner']}
        elif options['profiles_only']:
            if options['advisories']:
                raise CommandError('Profiles-only updates cannot enqueue advisories.')
            demo.guard()
            demo.validate_profiles()
            result = demo.apply_profiles() if options['apply'] else {'mode':'profile preview only; no writes','accounts':6}
            if options['apply']:
                write_json(config.parent/'profile-results.json',result)
        elif options['apply']:
            result = demo.apply()
            if options['advisories']:
                result = demo.enqueue_advisories()
            write_json(config.parent/'results.json', result)
        else:
            assets = demo.preflight()
            result = {'mode':'dry-run; no writes', 'database':demo.config['database'],
                      'farmers':3,'experts':3,'farms':4,'crops':8,'photographs':len(assets),
                      'optional_administrator':bool(demo.config.get('administrator'))}
        self.stdout.write(json.dumps(result, indent=2))
