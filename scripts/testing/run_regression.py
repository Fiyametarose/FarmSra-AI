"""Run Django discovery in a separate test DB; keep local evidence out of source folders."""
import argparse
import tempfile
import atexit
import contextlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def test_ids(suite):
    for test in suite:
        if isinstance(test,unittest.TestSuite):yield from test_ids(test)
        else:yield test.id()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels',nargs='*',help='Omit to discover every test_*.py in the repository.')
    parser.add_argument('--output',type=Path,default=ROOT/'.artifacts/tests/regression')
    parser.add_argument('--database',default='test_farmsra_repository_review')
    parser.add_argument('--fast-passwords',action='store_true',help='Use MD5 only inside this isolated test process.')
    args=parser.parse_args()
    os.chdir(ROOT);os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
    import django
    django.setup()
    from django.conf import settings
    from django.test.utils import get_runner
    if not args.database.startswith('test_') or args.database==settings.DATABASES['default']['NAME']:
        parser.error('A separate test_ prefixed database name is required.')
    settings.DATABASES['default']['TEST']['NAME']=args.database
    if args.fast_passwords:settings.PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
    test_media=tempfile.TemporaryDirectory(prefix='farmsra-test-media-')
    atexit.register(test_media.cleanup)
    settings.MEDIA_ROOT=Path(test_media.name)
    runner=get_runner(settings)(verbosity=1,interactive=False)
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/'django.log').open('w',encoding='utf-8') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        # Keep discovery identities separately so file moves can be compared without
        # changing a test body or depending on a previous hand-picked suite.
        discovered=runner.build_suite(args.labels or None)
        identities=list(test_ids(discovered))
        (args.output/'test_ids.json').write_text(json.dumps(identities,indent=2),encoding='utf-8')
        failures=runner.run_tests(args.labels or None)
    summary={'discovered_tests':len(identities),'failures':failures,'labels':args.labels or ['full discovery'],
             'fast_passwords_test_process_only':args.fast_passwords}
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))
    for line in (args.output/'django.log').read_text(encoding='utf-8').splitlines():
        if line.startswith(('Ran ','OK','FAILED','FAIL:','ERROR:')):print(line)
    return bool(failures)


if __name__=='__main__':raise SystemExit(main())
