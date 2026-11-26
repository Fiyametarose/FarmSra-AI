"""Demo command safety checks: disposable PostgreSQL/media, mocked ML/backup."""
from io import StringIO
import hashlib
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TransactionTestCase, override_settings
from django.urls import reverse

from crops.models import Farm, Crop
from diagnoses.inference import Prediction
from diagnoses.models import DiagnosisCase, CaseFollowUp
from diagnoses.tests.fixtures import image_upload
from expert_reviews.models import ExpertProfile, ExpertReferral, ExpertReview
from users.demo import DemoSetup
from users.models import User
from weather.models import AdministrativeArea


class DemoSetupTests(TransactionTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='farmsra-demo-test-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.enterContext(override_settings(MEDIA_ROOT=self.root/'media', DEBUG=True))
        self.enterContext(patch.object(DemoSetup, 'require_backup'))
        def predict(crop, path):
            labels = {'tomato':'Tomato_Early_blight','potato':'Potato___Early_blight','maize':'Corn_(maize)___Common_rust_'}
            return Prediction(labels[crop],0,.82,'isolated-test-model',hashlib.sha256(Path(path).read_bytes()).hexdigest())
        self.prediction = self.enterContext(patch('diagnoses.inference.predict',side_effect=predict))
        for country in ('ET','KE'):
            root = AdministrativeArea.objects.create(pk='demo-test:'+country,name=country,country_code=country,level=0)
            for index in range(2):
                AdministrativeArea.objects.create(pk=f'demo-test:{country}:{index}',name=f'Region {index}',country_code=country,level=1,parent=root)
        assets = []
        raw = image_upload().read()
        image = self.root/'fixture.png'
        image.write_bytes(raw)
        for crop in ('tomato','potato','maize'):
            for index in range(1,5):
                assets.append({'key':f'{crop}-{index}','crop':crop,'path':str(image),'sha256':hashlib.sha256(raw).hexdigest(),
                               'license':'Synthetic unit fixture','license_evidence':'https://example.test/fixture','source_url':'https://example.test/fixture.png'})
        (self.root/'images.json').write_text(json.dumps(assets))
        accounts = [{'email':f'{role}{index}@demo.test','password':'local-fixture-pass','role':role,'name':f'Fictional {index}',
                     'specialization':'Demonstration crop health'} for role in ('farmer','expert') for index in range(1,4)]
        config = {'database':settings.DATABASES['default']['NAME'],'port':settings.DATABASES['default']['PORT'],
                  'checkout':str(settings.BASE_DIR.resolve()),'local_demo_approved':True,'accounts':accounts,
                  'image_manifest':str(self.root/'images.json'),
                  'areas':['demo-test:ET:0','demo-test:ET:1','demo-test:KE:0','demo-test:KE:1']}
        self.config = self.root/'config.json'
        self.config.write_text(json.dumps(config))

    def run_setup(self):
        demo = DemoSetup(self.config)
        result = demo.apply()
        self.assertEqual(len(result['predictions']),12)
        return demo

    def test_default_dry_run_writes_no_records_or_ledger(self):
        call_command('seed_demo', config=str(self.config), stdout=StringIO())
        self.assertFalse(User.objects.exists())
        self.assertFalse((self.root/'ownership.json').exists())
        self.prediction.assert_not_called()

    def test_apply_uses_workflows_and_rerun_does_not_repeat_inference(self):
        demo = self.run_setup()
        self.assertEqual((User.objects.filter(role='farmer').count(),User.objects.filter(role='expert').count()),(3,3))
        self.assertEqual((Farm.objects.count(),Crop.objects.count(),DiagnosisCase.objects.count()),(4,8,12))
        self.assertEqual(User.objects.filter(role='farmer',admin_area__isnull=False).count(),3)
        self.assertEqual((CaseFollowUp.objects.count(),ExpertReferral.objects.count(),ExpertReview.objects.count()),(3,3,1))
        self.assertEqual(set(ExpertReferral.objects.values_list('state',flat=True)),{'requested','assigned','reviewed'})
        self.assertFalse(ExpertProfile.objects.exclude(verification_status='unverified').exists())
        self.assertEqual(DiagnosisCase.objects.filter(registered_crop=None).count(),6)
        self.assertTrue(all(case.inference_image_sha256 for case in DiagnosisCase.objects.all()))
        before = list(DiagnosisCase.objects.values_list('id','model_confidence','image'))
        DemoSetup(self.config).apply()
        self.assertEqual(before,list(DiagnosisCase.objects.values_list('id','model_confidence','image')))
        self.assertEqual(self.prediction.call_count,12)
        case = demo.lookup('case-tomato-2')
        other = demo.lookup('account-1')
        client = demo.client(other)
        self.assertEqual(client.get(reverse('case-detail',args=[case.pk])).status_code,404)
        client.logout()

    def test_unowned_matching_email_is_never_modified(self):
        original = User.objects.create_user('farmer1@demo.test','genuine-original-password',first_name='Genuine')
        password = original.password
        with self.assertRaises(CommandError):
            DemoSetup(self.config).apply()
        original.refresh_from_db()
        self.assertEqual((original.first_name,original.password),('Genuine',password))
        self.assertEqual(User.objects.count(),1)

    def test_local_guard_refuses_nonlocal_or_unapproved_database(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            DemoSetup(self.config).apply()
        config = json.loads(self.config.read_text())
        config['database'] = 'different_database'
        self.config.write_text(json.dumps(config))
        with self.assertRaises(CommandError):
            DemoSetup(self.config).apply()
        self.assertFalse(User.objects.exists())

    def test_changed_photo_fails_before_creating_accounts(self):
        (self.root/'fixture.png').write_bytes(b'not an image')
        with self.assertRaises(CommandError):
            DemoSetup(self.config).apply()
        self.assertFalse(User.objects.exists())

    def test_cleanup_requires_confirmation_and_preserves_unrelated_user(self):
        genuine = User.objects.create_user('genuine@example.test','genuine-password')
        demo = self.run_setup()
        with self.assertRaises(CommandError):
            demo.cleanup('wrong-owner')
        self.assertEqual(DiagnosisCase.objects.count(),12)
        demo.cleanup(demo.ledger['owner'])
        self.assertEqual(list(User.objects.values_list('pk',flat=True)),[genuine.pk])
        self.assertFalse(DiagnosisCase.objects.exists())
        self.assertFalse(any(p.is_file() for p in (self.root/'media').rglob('*')))
        self.assertTrue((self.root/'fixture.png').exists())

    def test_cleanup_refuses_untracked_records_on_demo_account(self):
        demo = self.run_setup()
        Farm.objects.create(farmer=demo.lookup('account-0'),name='Additional manual record')
        with self.assertRaises(CommandError):
            demo.cleanup(demo.ledger['owner'])
        self.assertEqual(User.objects.count(),6)
        self.assertEqual(DiagnosisCase.objects.count(),12)

    def test_password_reconciliation_is_limited_to_owned_accounts(self):
        demo = self.run_setup()
        user = demo.lookup('account-0')
        user.set_password('old-fixture-password')
        user.save(update_fields=['password'])
        DemoSetup(self.config).apply()
        user.refresh_from_db()
        self.assertTrue(user.check_password('local-fixture-pass'))
        self.assertEqual(User.objects.count(),6)
