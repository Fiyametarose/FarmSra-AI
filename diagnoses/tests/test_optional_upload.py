import uuid
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation

from advisory.context import build_case_context
from advisory.models import AdvisoryVersion, AdvisoryGenerationJob
from crops.models import Crop, Farm
from diagnoses.forms import DiagnosisUploadForm
from diagnoses.inference import Prediction
from diagnoses.models import CaseFollowUp, DiagnosisCase
from diagnoses.tests.fixtures import image_upload
from expert_reviews.models import ExpertProfile, ExpertReferral
from users.models import User
from weather.coordinates import save_coordinates
from weather.models import AdministrativeArea, WeatherContext, WeatherSnapshot
from weather.services import capture_automatic_case_weather, current_case_coordinates, persist_weather_snapshot
from weather.tests.test_dashboard import observation


class OptionalUploadTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('quick-upload@example.test', 'password', town='Unrelated profile town', country='KE')
        save_coordinates(self.user, -1.2, 36.8, 'map_confirmed', 'farm')
        self.other = User.objects.create_user('other-upload@example.test', 'password')
        self.a = Farm.objects.create(farmer=self.user, name='Farm A', location='Mekelle, Ethiopia')
        self.b = Farm.objects.create(farmer=self.user, name='Farm B', location='Amhara, Ethiopia')
        save_coordinates(self.a, 13.49, 39.47, 'map_confirmed', 'farm')
        save_coordinates(self.b, 11.6, 37.4, 'map_confirmed', 'farm')
        self.crop = Crop.objects.create(farmer=self.user, farm=self.a, name='Tomato A', species='tomato', growing_location_mode='farm')
        self.crop_b = Crop.objects.create(farmer=self.user, farm=self.b, name='Tomato B', species='tomato', growing_location_mode='farm')
        self.maize = Crop.objects.create(farmer=self.user, farm=self.a, name='Maize', species='maize', growing_location_mode='farm')
        self.alien = Crop.objects.create(farmer=self.other, name='Private crop', species='tomato')
        self.root = AdministrativeArea.objects.create(pk='iso3166:ET', name='Ethiopia', level=0, country_code='ET', source='https://example.test')
        self.region = AdministrativeArea.objects.create(pk='test:tigray', name='Tigray', level=1, parent=self.root, country_code='ET',
            source='https://example.test', geometry={'type':'Polygon','coordinates':[[[39,13],[40,13],[40,14],[39,14],[39,13]]]})
        self.client.force_login(self.user)
        self.url = reverse('case-upload', args=['tomato'])

    def post(self, **data):
        return self.client.post(self.url, {'image':image_upload(), 'symptoms':'Observed spots', **data})

    def latest(self):
        return DiagnosisCase.objects.order_by('-created_at').first()

    def test_main_menu_defaults_to_optional_quick_diagnosis_with_multiple_farms(self):
        response = self.client.get(self.url)
        field = response.context['form']['registered_crop']
        self.assertFalse(field.field.required)
        self.assertFalse(field.value())
        self.assertNotIn('required', field.field.widget.attrs)
        self.assertNotIn('required', str(field))
        self.assertContains(response, 'No registered crop')
        self.assertContains(response, 'Tomato A')
        self.assertContains(response, 'Tomato B')
        self.assertNotContains(response, 'Private crop')
        self.assertNotContains(response, 'name="location"')
        self.assertNotContains(response, 'use-device-location')
        self.assertEqual(self.post().status_code, 302)

    def test_crop_origin_preselects_only_eligible_requested_crop(self):
        response = self.client.get(self.url, {'registered_crop':str(self.crop_b.pk)})
        self.assertEqual(str(response.context['form']['registered_crop'].value()), str(self.crop_b.pk))
        self.assertEqual(response.context['form'].selected_location_summary, self.b.location)
        for crop in (self.alien, self.maize):
            self.assertEqual(self.client.get(self.url, {'registered_crop':str(crop.pk)}).status_code, 404)

    def test_archived_crop_and_archived_or_foreign_farm_are_excluded(self):
        self.crop_b.archived_at = timezone.now();self.crop_b.save(update_fields=['archived_at'])
        archived_farm = Farm.objects.create(farmer=self.user, name='Archived', archived_at=timezone.now())
        archived_crop = Crop.objects.create(farmer=self.user, farm=archived_farm, name='Hidden', species='tomato')
        foreign_farm = Farm.objects.create(farmer=self.other, name='Foreign')
        inconsistent = Crop.objects.create(farmer=self.user, farm=foreign_farm, name='Inconsistent', species='tomato')
        for crop in (self.crop_b, archived_crop, inconsistent, self.alien, self.maize):
            self.assertEqual(self.post(registered_crop=str(crop.pk)).status_code, 200)
            self.assertFalse(DiagnosisCase.objects.exists())

    def test_missing_image_is_rejected_and_selected_crop_symptoms_are_retained(self):
        response = self.client.post(self.url, {'registered_crop':str(self.crop_b.pk), 'symptoms':'Keep this description'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('image', response.context['form'].errors)
        self.assertEqual(str(response.context['form']['registered_crop'].value()), str(self.crop_b.pk))
        self.assertContains(response, 'Keep this description')
        self.assertContains(response, self.b.location)
        self.assertFalse(DiagnosisCase.objects.exists())

    def test_registered_crop_uses_its_farm_even_for_legacy_mode_and_ignores_tampered_location(self):
        self.crop.growing_location_mode = 'explicit';self.crop.location = 'Old crop text'
        self.crop.save(update_fields=['growing_location_mode', 'location'])
        self.assertEqual(self.post(registered_crop=str(self.crop.pk), location='Nairobi', location_source='browser_geolocation', crop='potato').status_code, 302)
        case = self.latest()
        self.assertEqual((case.crop, case.location, case.location_source), ('tomato', self.a.location, ''))
        self.assertEqual(case.growing_location_snapshot['farm']['id'], str(self.a.pk))
        self.assertEqual(current_case_coordinates(case)['lat'], self.a.latitude)
        context = build_case_context(self.user, case)
        self.assertEqual(context['farm_location'], self.a.location)
        self.assertEqual(context['registered_crop']['farm']['latitude'], self.a.latitude)

    @patch('weather.services.get_weather_by_coords')
    def test_quick_without_location_never_inherits_profile_farm_session_or_posted_gps(self, weather):
        session=self.client.session;session['weather_selection']='farm:'+str(self.b.pk);session.save()
        counts = (Farm.objects.count(), Crop.objects.count())
        self.post(location='-1.2, 36.8', location_source='browser_geolocation')
        case = self.latest()
        self.assertIsNone(case.registered_crop)
        self.assertEqual(case.location, '')
        self.assertIsNone(current_case_coordinates(case))
        capture_automatic_case_weather(case)
        weather.assert_not_called()
        self.assertFalse(WeatherContext.objects.exists())
        self.assertEqual((Farm.objects.count(), Crop.objects.count()), counts)
        context = build_case_context(self.user, case)
        self.assertIsNone(context['weather']);self.assertIsNone(context['farm_location'])

    @patch('weather.services.get_weather_by_coords')
    @patch('diagnoses.views.predict', return_value=Prediction('Tomato_Early_blight',0,.91,'existing-model'))
    def test_quick_inference_history_followups_and_referrals_work_without_location(self, predict, weather):
        self.post()
        case = self.latest()
        self.client.post(reverse('case-process', args=[case.pk]))
        case.refresh_from_db();self.assertEqual(case.status, 'completed')
        self.assertEqual(case.predicted_class, 'Tomato_Early_blight')
        predict.assert_called_once();weather.assert_not_called()
        self.assertIsNone(case.advisory_jobs.get().advisory_version.context_snapshot['weather'])
        self.assertContains(self.client.get(reverse('history')), case.reference)
        response = self.client.post(reverse('case-follow-up', args=[case.pk]), {'condition':'improving', 'observed_at':timezone.localtime().strftime('%Y-%m-%dT%H:%M'), 'request_token':str(uuid.uuid4())})
        self.assertEqual(response.status_code,302);self.assertEqual(case.follow_ups.count(),1)
        expert=User.objects.create_user('quick-expert@example.test','password',role='expert')
        ExpertProfile.objects.create(user=expert,availability='available')
        self.assertEqual(self.client.post(reverse('request-review',args=[case.pk]),{'recipient':str(expert.pk),'consent':'on'}).status_code,302)
        self.assertEqual(case.expert_referrals.get().assigned_expert_id,expert.pk)

    @patch('weather.services.get_weather_by_coords')
    def test_optional_administrative_location_is_saved_and_weather_marked_approximate(self, weather):
        counts=(Farm.objects.count(),Crop.objects.count())
        self.assertEqual(self.post(country='ET',area_id=self.region.pk).status_code,302)
        case=self.latest();weather.return_value=observation(timezone.now())
        capture_automatic_case_weather(case)
        self.assertEqual(case.location,'Tigray, Ethiopia')
        self.assertEqual(case.growing_location_snapshot['admin_area_id'],self.region.pk)
        self.assertEqual(case.weather_context.location_precision,'administrative')
        self.assertIsNone(case.registered_crop)
        self.assertEqual((Farm.objects.count(),Crop.objects.count()),counts)
        context=build_case_context(self.user,case)
        self.assertIn('not an exact farm',context['weather']['accuracy_note'])

    @patch('weather.services.get_weather_by_coords')
    def test_missing_geometry_country_only_and_provider_failure_do_not_fabricate_weather(self, weather):
        self.region.geometry=None;self.region.save(update_fields=['geometry'])
        for data in ({'country':'ET'},{'country':'ET','area_id':self.region.pk}):
            self.post(**data);case=self.latest();capture_automatic_case_weather(case)
            self.assertIsNone(current_case_coordinates(case));self.assertFalse(case.weather_snapshots.exists())
        weather.assert_not_called()
        self.post(registered_crop=str(self.crop.pk));case=self.latest()
        weather.return_value=None;capture_automatic_case_weather(case)
        self.assertFalse(case.weather_snapshots.exists())

    def test_foreign_country_and_inactive_area_validation_preserves_fields(self):
        for data in ({'country':'KE','area_id':self.region.pk},{'country':'ET','area_id':'missing'}):
            response=self.post(**data)
            self.assertEqual(response.status_code,200)
            self.assertTrue(response.context['form'].errors)
            self.assertContains(response,'Observed spots')
        self.assertFalse(DiagnosisCase.objects.exists())

    def test_new_case_location_is_immutable_when_farm_or_dataset_changes(self):
        self.post(registered_crop=str(self.crop.pk));case=self.latest()
        self.a.location='Changed farm';self.a.save(update_fields=['location'])
        save_coordinates(self.a,0.5,35.2,'map_confirmed','farm')
        case=DiagnosisCase.objects.get(pk=case.pk)
        self.assertEqual(current_case_coordinates(case)['lat'],13.49)
        self.assertEqual(build_case_context(self.user,case)['farm_location'],'Mekelle, Ethiopia')

    def test_old_case_weather_and_advisory_evidence_are_not_rewritten_by_new_upload(self):
        old=DiagnosisCase.objects.create(farmer=self.user,crop='tomato',image='old.png',location='Original recorded location',status='completed',predicted_class='Tomato_Early_blight',model_confidence=.9)
        persist_weather_snapshot(old,dict(location_name='Original weather point',location_source='explicit',latitude=0.5,longitude=35.2,provider='Open-Meteo',observed_at=timezone.now(),temperature=19))
        version=AdvisoryVersion.objects.create(diagnosis=old,version=1,language='en',status='succeeded',content='Original advisory',context_snapshot={'original':'evidence'})
        self.post(country='ET',area_id=self.region.pk)
        old.refresh_from_db();version.refresh_from_db()
        self.assertEqual(old.location,'Original recorded location');self.assertEqual(old.growing_location_snapshot,{})
        self.assertEqual(old.weather_context.temperature,19);self.assertEqual(old.weather_snapshots.count(),1)
        self.assertEqual(version.context_snapshot,{'original':'evidence'})

    def test_languages_keep_optional_labels_and_fields_consistent(self):
        for language in ('en','sw','am'):
            self.client.cookies['django_language']=language
            response=self.client.get(self.url)
            self.assertEqual(response.status_code,200)
            self.assertFalse(response.context['form'].fields['registered_crop'].required)
            self.assertContains(response,'lang="'+language+'"')
            self.assertNotContains(response,'name="location"')
            self.assertNotContains(response,'use-device-location')

    def test_farmer_without_any_farms_can_use_a_standalone_structured_location(self):
        self.client.force_login(self.other)
        counts=(Farm.objects.count(),Crop.objects.count())
        self.assertEqual(self.post(country='ET',area_id=self.region.pk).status_code,302)
        case=self.latest()
        self.assertEqual(case.farmer_id,self.other.pk)
        self.assertIsNone(case.registered_crop_id)
        self.assertEqual(case.location,'Tigray, Ethiopia')
        self.assertEqual((Farm.objects.count(),Crop.objects.count()),counts)

    def test_explicit_photo_reassessment_copies_original_case_location_evidence(self):
        self.post(registered_crop=str(self.crop.pk));case=self.latest()
        case.status='completed';case.predicted_class='Tomato_Early_blight';case.model_confidence=.9
        case.save(update_fields=['status','predicted_class','model_confidence'])
        follow_up=CaseFollowUp.objects.create(diagnosis=case,condition='worsening',observed_at=timezone.now(),
            request_token=uuid.uuid4(),image=image_upload())
        self.a.location='Changed later';self.a.save(update_fields=['location'])
        save_coordinates(self.a,0.5,35.2,'map_confirmed','farm')
        self.assertEqual(self.client.post(reverse('case-reassess',args=[case.pk,follow_up.pk])).status_code,302)
        child=case.reassessments.get()
        self.assertEqual(child.growing_location_snapshot,case.growing_location_snapshot)
        self.assertEqual(current_case_coordinates(child)['lat'],13.49)
        case.refresh_from_db();self.assertEqual(case.predicted_class,'Tomato_Early_blight')
