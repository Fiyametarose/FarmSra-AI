"""Profile-only changes must not move farms or rewrite case evidence."""
import copy
import json

from django.contrib.admin.models import LogEntry, CHANGE
from django.contrib.auth import authenticate
from django.contrib.auth.models import Group
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import translation

from . import test_demo as fixtures
from users.demo import DemoSetup
from users.models import User
from expert_reviews.models import ExpertProfile, ExpertReferral, ExpertMessage, ExpertReview
from crops.models import Farm, Crop
from diagnoses.models import DiagnosisCase, CaseFollowUp
from weather.models import AdministrativeArea, WeatherContext, WeatherSnapshot
from advisory.models import AdvisoryVersion, AdvisoryGenerationJob
from django.core.management.base import CommandError


class DemoProfileTests(TransactionTestCase):
    setUp = fixtures.DemoSetupTests.setUp
    run_setup = fixtures.DemoSetupTests.run_setup

    def configure(self):
        self.enterContext(override_settings(LOCAL_DEMO_PRESENTATION=False))
        self.enterContext(translation.override('en'))
        config = json.loads(self.config.read_text())
        config['administrator'] = {'email':'admin@demo.test','password':'Long-Fixture-Admin-Password!9','name':'Fixture Administrator'}
        self.config.write_text(json.dumps(config))
        demo = self.run_setup()
        et0 = AdministrativeArea.objects.get(pk='demo-test:ET:0')
        et1 = AdministrativeArea.objects.get(pk='demo-test:ET:1')
        subcity = AdministrativeArea.objects.create(pk='fixture:subcity',name='Supported Subcity',country_code='ET',level=3,parent=et0,division_name='Subcity')
        first = AdministrativeArea.objects.create(pk='fixture:woreda-1',name='Woreda 1',country_code='ET',level=4,parent=subcity,division_name='Woreda')
        zone = AdministrativeArea.objects.create(pk='fixture:zone',name='City Administration',country_code='ET',level=2,parent=et1,division_name='Zone')
        second = AdministrativeArea.objects.create(pk='fixture:woreda-2',name='Town Woreda',country_code='ET',level=3,parent=zone,division_name='Woreda')
        wards = []
        subcounties = []
        for index in range(2):
            county = AdministrativeArea.objects.get(pk=f'demo-test:KE:{index}')
            constituency = AdministrativeArea.objects.create(pk=f'fixture:constituency:{index}',name=f'Electoral Area {index}',country_code='KE',level=2,parent=county,division_name='Constituency')
            subcounties.append(AdministrativeArea.objects.create(pk=f'fixture:subcounty:{index}',name=f'Administrative Area {index}',country_code='KE',level=2,parent=county,division_name='Subcounty'))
            wards.append(AdministrativeArea.objects.create(pk=f'fixture:ward:{index}',name=f'Ward {index}',country_code='KE',level=3,parent=constituency,division_name='Ward',source_metadata={'constituency':constituency.name}))
        config['profile_updates'] = True
        locations = [first,second,wards[0],first,second,wards[1]]
        for index,row in enumerate(config['accounts']):
            row.update(display_name=f'Person {index}',city=f'City {index}',profile_area_id=locations[index].pk,
                       professional_description='Crop-health consultations based on the assigned specialization.',service_areas='Supported city')
            if index in (2,5):
                row['administrative_subcounty_id'] = subcounties[0 if index==2 else 1].pk
        self.config.write_text(json.dumps(config))
        return demo

    def history(self):
        models = (Farm,Crop,DiagnosisCase,CaseFollowUp,ExpertReferral,ExpertMessage,ExpertReview,WeatherContext,
                  WeatherSnapshot,AdvisoryVersion,AdvisoryGenerationJob)
        return {model._meta.label:copy.deepcopy(list(model.objects.order_by('pk').values())) for model in models}

    def test_authorized_admin_update_preserves_growing_sites_and_history_and_reruns(self):
        self.configure()
        before = self.history()
        demo = DemoSetup(self.config)
        demo.apply_profiles()
        self.assertEqual(self.history(),before)
        self.assertEqual(self.prediction.call_count,12)
        for index in range(6):
            user = demo.lookup('account-'+str(index))
            self.assertEqual(user.get_full_name(),f'Person {index}')
            self.assertTrue(user.is_local_demo)
            self.assertTrue(user.check_password('local-fixture-pass'))
            self.assertTrue(user.admin_area_id)
            if index >= 3:
                profile = user.expert_profile
                self.assertEqual(profile.verification_status,'verified')
                self.assertIn('simulated',str(profile.get_verification_status_display()))
                self.assertEqual(profile.availability,'available')
        user = demo.lookup('account-0')
        self.assertEqual(user.subcounty,'Supported Subcity')
        self.assertEqual(user.ward,'Woreda 1')
        self.assertIn('Woreda 1',user.profile_location)
        kenyan = demo.lookup('account-2')
        self.assertEqual(kenyan.subcounty,'Administrative Area 0')
        self.assertEqual(kenyan.admin_area.parent.division_name,'Constituency')
        self.assertIn('Constituency: Electoral Area 0',kenyan.profile_location)
        changes = LogEntry.objects.filter(user=demo.lookup('account-6'),action_flag=CHANGE).count()
        self.assertEqual(changes,3)
        DemoSetup(self.config).apply()
        self.assertEqual(self.history(),before)
        self.assertEqual(LogEntry.objects.filter(action_flag=CHANGE).count(),changes)
        self.assertEqual((Farm.objects.count(),Crop.objects.count(),DiagnosisCase.objects.count()),(4,8,12))

    def test_genuine_users_and_verified_labels_are_unchanged(self):
        self.configure()
        real = User.objects.create_user('genuine-profile@example.test','fixture-password',first_name='Original',role='expert')
        profile = ExpertProfile.objects.create(user=real,verification_status='verified')
        original = real.password
        DemoSetup(self.config).apply_profiles()
        real.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual((real.first_name,real.password,real.admin_area_id),('Original',original,None))
        self.assertEqual(str(profile.get_verification_status_display()),'Verified')
        self.assertFalse(real.is_local_demo)

    def test_demo_authentication_and_existing_sessions_are_disabled_without_debug(self):
        self.configure()
        demo = DemoSetup(self.config)
        demo.apply_profiles()
        user = demo.lookup('account-3')
        self.assertIsNotNone(authenticate(email=user.email,password='local-fixture-pass'))
        from users.backends import EmailBackend
        with override_settings(DEBUG=False):
            self.assertIsNone(authenticate(email=user.email,password='local-fixture-pass'))
            self.assertIsNone(EmailBackend().get_user(user.pk))

    def test_expert_cannot_self_verify_or_assign_demo_marker(self):
        self.configure()
        demo = DemoSetup(self.config)
        expert = demo.lookup('account-3')
        response = demo.client(expert).post(reverse('expert-settings'),{
            'full_name':expert.get_full_name(),'email':expert.email,'profile_fields_present':'1',
            'specialization':'Crop health','professional_description':'Existing profile',
            'service_areas':'Supported city','speaks_english':'on','availability':'available',
            'verification_status':'verified','groups':User.LOCAL_DEMO_GROUP})
        self.assertEqual(response.status_code,302)
        expert.expert_profile.refresh_from_db()
        self.assertEqual(expert.expert_profile.verification_status,'unverified')
        self.assertFalse(expert.is_local_demo)
        demo.client(expert).logout()

    def test_invalid_subcounty_or_missing_administrator_refuses_without_partial_updates(self):
        self.configure()
        config = json.loads(self.config.read_text())
        config['accounts'][2]['administrative_subcounty_id']='fixture:subcounty:1'
        self.config.write_text(json.dumps(config))
        with self.assertRaises(CommandError):DemoSetup(self.config).apply_profiles()
        self.assertFalse(ExpertProfile.objects.filter(verification_status='verified').exists())
        self.assertFalse(Group.objects.filter(name=User.LOCAL_DEMO_GROUP).exists())
        config['accounts'][2]['administrative_subcounty_id']='fixture:subcounty:0'
        self.config.write_text(json.dumps(config))
        demo = DemoSetup(self.config)
        admin = demo.lookup('account-6')
        admin.is_staff = False
        admin.save(update_fields=['is_staff'])
        with self.assertRaises(CommandError):DemoSetup(self.config).apply_profiles()

    def test_simulated_badge_is_qualified_in_all_three_languages(self):
        self.configure()
        demo = DemoSetup(self.config)
        demo.apply_profiles()
        user = demo.lookup('account-3')
        for language in ('en','sw','am'):
            with translation.override(language):
                label = str(user.expert_profile.get_verification_status_display())
                self.assertNotEqual(label,str(user.expert_profile.Verification.VERIFIED.label))
                self.assertNotIn('????',label)
                self.assertNotIn('\ufffd',label)
