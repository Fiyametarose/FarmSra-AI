import uuid
from unittest.mock import patch
from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation
from advisory.models import AdvisoryVersion, AdvisoryGenerationJob, RecommendationAction
from diagnoses.forms import CaseFollowUpForm
from diagnoses.models import CaseFollowUp, DiagnosisCase
from diagnoses.tests.fixtures import image_upload
from expert_reviews.models import ExpertReferral
from users.models import User


class CompactFollowUpTests(TestCase):
    def setUp(self):
        self.farmer=User.objects.create_user(email='followup-ui@example.invalid',password=None)
        self.other=User.objects.create_user(email='other-followup-ui@example.invalid',password=None)
        self.expert=User.objects.create_user(email='expert-followup-ui@example.invalid',password=None,role='expert')
        self.unassigned=User.objects.create_user(email='unassigned-followup@example.invalid',password=None,role='expert')
        self.case=DiagnosisCase.objects.create(farmer=self.farmer,crop='tomato',image='original.jpg',
            symptoms='Original symptoms',status='completed',predicted_class='Tomato_Early_blight',
            model_confidence=.91,completed_at=timezone.now()-timezone.timedelta(days=2))
        self.second=DiagnosisCase.objects.create(farmer=self.farmer,crop='maize',image='second.jpg',status='completed',predicted_class='Corn_(maize)___Common_rust_')
        for version,language in enumerate(('en','sw','am'),1):
            AdvisoryVersion.objects.create(diagnosis=self.case,version=version,language=language,status='succeeded',
                sections={'immediate_actions':'Preserved practical guidance.'},content='Preserved practical guidance.',is_generated=True)
        self.client.force_login(self.farmer)

    def data(self,**extra):
        return {'condition':'improving','symptoms':'New leaves look better','actions_taken':'Removed affected leaves',
            'observed_at':timezone.localtime().strftime('%Y-%m-%dT%H:%M'),'request_token':str(uuid.uuid4()),**extra}

    def submit(self,**extra):
        return self.client.post(reverse('case-follow-up',args=[self.case.pk]),self.data(**extra))

    @patch('diagnoses.views.request_reassessment')
    @patch('diagnoses.views.predict')
    def test_save_photo_and_text_does_not_reclassify_or_replace_original(self,predict,reassess):
        response=self.submit(image=image_upload(name='observation.png'),notes='Legacy extra note',diagnosis=str(self.second.pk))
        self.assertEqual(response.status_code,302)
        observation=self.case.follow_ups.get()
        self.assertEqual(observation.condition,'improving');self.assertEqual(observation.notes,'Legacy extra note')
        self.assertTrue(observation.image.storage.exists(observation.image.name))
        self.assertEqual(observation.diagnosis_id,self.case.pk);self.assertFalse(self.second.follow_ups.exists())
        self.assertIsNone(observation.reassessment_requested_at)
        self.case.refresh_from_db()
        self.assertEqual((self.case.image.name,self.case.symptoms,self.case.predicted_class,self.case.model_confidence),
            ('original.jpg','Original symptoms','Tomato_Early_blight',.91))
        predict.assert_not_called();reassess.assert_not_called();self.assertFalse(AdvisoryGenerationJob.objects.exists())
        from advisory.context import build_case_context
        context=build_case_context(self.farmer,self.case)
        self.assertEqual(context['follow_ups'][0]['crop_condition'],'improving')

    def test_condition_only_is_a_valid_observation_and_optional_fields_stay_optional(self):
        self.assertEqual(self.submit(condition='unchanged',symptoms='',actions_taken='').status_code,302)
        item=self.case.follow_ups.get();self.assertFalse(item.image);self.assertEqual(item.condition,'unchanged')

    def test_missing_invalid_condition_and_date_preserve_entered_text(self):
        for extra in ({'condition':''},{'condition':'invented'},{'observed_at':'not-a-date'},{'observed_at':''}):
            response=self.submit(**extra)
            self.assertEqual(response.status_code,400)
            self.assertContains(response,'New leaves look better',status_code=400)
            self.assertContains(response,'Removed affected leaves',status_code=400)
            self.assertTrue(response.context['follow_up_form'].errors)
        self.assertFalse(self.case.follow_ups.exists())

    def test_default_observation_date_is_populated_and_can_be_backdated(self):
        form=CaseFollowUpForm()
        self.assertTrue(form['observed_at'].value())
        date=(timezone.localtime()-timezone.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        self.assertEqual(self.submit(observed_at=date).status_code,302)
        self.assertEqual(timezone.localtime(self.case.follow_ups.get().observed_at).strftime('%Y-%m-%dT%H:%M'),date)

    def test_observations_are_oldest_first_and_legacy_notes_remain_readable(self):
        earlier=CaseFollowUp.objects.create(diagnosis=self.case,symptoms='Earlier observation',notes='Historical note',
            observed_at=timezone.now()-timezone.timedelta(days=1),request_token=uuid.uuid4())
        self.submit(condition='worsening')
        response=self.client.get(reverse('case-detail',args=[self.case.pk]))
        self.assertEqual(response.context['follow_ups'][0].pk,earlier.pk)
        self.assertContains(response,'Historical note')
        self.assertLess(response.content.index(b'class="follow-up-form"'),response.content.index(b'Earlier observation'))
        self.assertLess(response.content.index(b'Earlier observation'),response.content.index(b'New leaves look better'))
        earlier.refresh_from_db();self.assertEqual(earlier.condition,'')

    def test_farmer_pages_hide_tracking_but_preserve_guidance_history_and_update_route(self):
        self.client.get(reverse('case-detail',args=[self.case.pk]))
        action=RecommendationAction.objects.filter(advisory_version__diagnosis=self.case).first()
        action.status='completed';action.farmer_notes='Existing action history';action.save()
        for name in ('case-detail','case-guidance'):
            response=self.client.get(reverse(name,args=[self.case.pk]))
            self.assertNotContains(response,'id="action-tracking"')
            self.assertNotContains(response,reverse('update-action',args=[action.pk]))
            self.assertNotContains(response,'Action history from other advisory versions')
        self.assertContains(self.client.get(reverse('case-detail',args=[self.case.pk])),'Preserved practical guidance.')
        action.refresh_from_db();self.assertEqual((action.status,action.farmer_notes),('completed','Existing action history'))
        response=self.client.post(reverse('update-action',args=[action.pk]),{'status':'in_progress','farmer_notes':'Legacy route works'})
        self.assertEqual(response.status_code,302);self.assertTrue(response.url.endswith('#follow-ups'))
        action.refresh_from_db();self.assertEqual(action.farmer_notes,'Legacy route works')

    def test_form_labels_choices_errors_and_success_in_all_three_languages(self):
        for language in ('en','sw','am'):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME]=language
            self.client.defaults['HTTP_ACCEPT_LANGUAGE']=language
            with translation.override(language):
                page=self.client.get(reverse('case-detail',args=[self.case.pk]))
                self.assertEqual(page.wsgi_request.LANGUAGE_CODE,language)
                for label in ('Crop condition','Improving','No change','Getting worse','Changes in symptoms','Observation date and time','Save Follow-up'):
                    self.assertContains(page,translation.gettext(label))
                self.assertContains(page,'name="condition"');self.assertNotContains(page,'name="notes"')
                invalid=self.submit(condition='')
                self.assertContains(invalid,translation.gettext('Select the crop condition'),status_code=400)
                good=self.submit(condition='unchanged',actions_taken='',symptoms='')
                final=self.client.get(good.url)
                self.assertContains(final,translation.gettext('Follow-up observation saved.'))
        self.assertEqual(self.case.follow_ups.count(),3)

    def test_expert_sees_condition_notes_photo_and_access_is_revoked_with_consent(self):
        self.submit(image=image_upload(),notes='Authorized historical note')
        observation=self.case.follow_ups.get()
        referral=ExpertReferral.objects.create(diagnosis=self.case,assigned_expert=self.expert,state='assigned')
        page=reverse('expert-case-detail',args=[referral.pk]);photo=reverse('expert-follow-up-image',args=[referral.pk,observation.pk])
        self.client.force_login(self.expert)
        response=self.client.get(page)
        self.assertContains(response,'Authorized historical note');self.assertContains(response,'Improving');self.assertContains(response,photo)
        image=self.client.get(photo);self.assertEqual(image['Content-Type'],'image/png')
        self.assertEqual(image['Cache-Control'],'private, no-store')
        self.assertTrue(b''.join(image.streaming_content))
        self.client.force_login(self.unassigned)
        self.assertEqual(self.client.get(page).status_code,404);self.assertEqual(self.client.get(photo).status_code,404)
        self.client.force_login(self.expert)
        referral.state='revoked';referral.save(update_fields=['state'])
        self.assertEqual(self.client.get(page).status_code,403);self.assertEqual(self.client.get(photo).status_code,403)

    def test_expert_image_cannot_access_a_different_case_or_follow_up_without_photo(self):
        self.submit()
        item=self.case.follow_ups.get()
        referral=ExpertReferral.objects.create(diagnosis=self.second,assigned_expert=self.expert,state='assigned')
        self.client.force_login(self.expert)
        self.assertEqual(self.client.get(reverse('expert-follow-up-image',args=[referral.pk,item.pk])).status_code,404)
        referral.diagnosis=self.case;referral.save(update_fields=['diagnosis'])
        self.assertEqual(self.client.get(reverse('expert-follow-up-image',args=[referral.pk,item.pk])).status_code,404)
