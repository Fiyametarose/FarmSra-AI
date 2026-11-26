from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from diagnoses.models import DiagnosisCase
from expert_reviews.models import ExpertProfile, ExpertReferral
from users.models import User


class ConsultationPresentationTests(TestCase):
    def setUp(self):
        self.farmer=User.objects.create_user(email='directory-owner@example.invalid',password=None)
        self.other=User.objects.create_user(email='directory-other@example.invalid',password=None)
        self.expert=User.objects.create_user(email='private-expert-email@example.invalid',password=None,role='expert',first_name='Amina',last_name='Field')
        self.profile=ExpertProfile.objects.create(user=self.expert,specialization='Crop nutrition',speaks_english=True,speaks_swahili=True,
            professional_description='Existing professional description',service_areas='Existing farm service areas',availability='available',verification_status='unverified')
        self.incomplete=User.objects.create_user(email='missing-profile@example.invalid',password=None,role='expert',first_name='Incomplete')
        self.inactive=User.objects.create_user(email='inactive@example.invalid',password=None,role='expert',is_active=False,first_name='Inactive expert')
        self.case=DiagnosisCase.objects.create(farmer=self.farmer,crop='tomato',image='original.png',status='completed',predicted_class='Tomato_Early_blight')
        self.other_case=DiagnosisCase.objects.create(farmer=self.other,crop='potato',image='private.png',status='completed')
        self.client.force_login(self.farmer)

    def test_stored_profile_facts_and_actual_verification_without_exposing_email(self):
        response=self.client.get(reverse('agricultural-experts'))
        for value in ['Amina Field','Crop nutrition','Existing farm service areas','Existing professional description','Unverified','Unknown availability']:
            self.assertContains(response,value)
        self.assertNotContains(response,self.expert.email)
        self.assertNotContains(response,'Inactive expert')
        self.assertNotContains(response,'Clinical')
        self.assertContains(response,'id="expert-directory"');self.assertContains(response,'id="case-referrals"')
        self.profile.verification_status='verified';self.profile.save(update_fields=['verification_status'])
        self.assertContains(self.client.get(reverse('agricultural-experts')),'Verified')

    def test_referrals_remain_owner_scoped_and_real_case_links_are_rendered(self):
        referral=ExpertReferral.objects.create(diagnosis=self.case,state='assigned',assigned_expert=self.expert)
        other=ExpertReferral.objects.create(diagnosis=self.other_case,state='requested')
        response=self.client.get(reverse('agricultural-experts'))
        self.assertEqual(list(response.context['active_referrals']),[referral])
        self.assertContains(response,reverse('case-detail',args=[self.case.pk]))
        self.assertNotContains(response,self.other_case.reference)
        referral.state='revoked';referral.save(update_fields=['state'])
        self.assertNotContains(self.client.get(reverse('agricultural-experts')),self.case.reference)

    def test_consultation_copy_and_empty_states_in_all_three_locales(self):
        for language in ('en','sw','am'):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME]=language
            with translation.override(language):
                response=self.client.get(reverse('agricultural-experts'))
                self.assertEqual(response.wsgi_request.LANGUAGE_CODE,language)
                for text in ['Crop advice and consultation','How crop consultation works','Choose a diagnosis for review','No consultations yet']:
                    self.assertContains(response,translation.gettext(text))
        User.objects.filter(role='expert').update(is_active=False)
        self.assertContains(self.client.get(reverse('agricultural-experts')),translation.gettext('No expert profiles are currently listed.'))

    def test_no_consent_no_referral_and_availability_rule_is_unchanged(self):
        url=reverse('request-review',args=[self.case.pk])
        self.assertEqual(self.client.post(url,{'recipient':self.expert.pk}).status_code,400)
        self.assertFalse(self.case.expert_referrals.exists())
        self.profile.availability='unavailable';self.profile.save(update_fields=['availability'])
        self.assertEqual(self.client.post(url,{'recipient':self.expert.pk,'consent':'on'}).status_code,400)
        self.profile.availability='available';self.profile.save(update_fields=['availability'])
        # Existing recipient rules allow available experts; the UI must not invent
        # an additional verification gate or silently label this profile verified.
        self.assertEqual(self.client.post(url,{'recipient':self.expert.pk,'consent':'on'}).status_code,302)
        self.assertEqual(self.case.expert_referrals.get().assigned_expert_id,self.expert.pk)

    def test_directory_is_farmer_only(self):
        self.client.force_login(self.expert)
        self.assertEqual(self.client.get(reverse('agricultural-experts')).status_code,403)
