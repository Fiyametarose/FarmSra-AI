from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from users.models import User
from expert_reviews.models import ExpertProfile
from notifications.models import Notification


class SharedSettingsTests(TestCase):
    def setUp(self):
        self.farmer=User.objects.create_user(email='farmer-ui@example.invalid',password='test',first_name='Existing',last_name='Farmer')
        self.expert=User.objects.create_user(email='expert-ui@example.invalid',password='test',first_name='Existing',last_name='Expert',role='expert')
        self.profile=ExpertProfile.objects.create(user=self.expert,specialization='Plant pathology',professional_description='Existing description',service_areas='Existing area',speaks_english=True,speaks_amharic=True,availability='available',verification_status='verified')

    def test_both_roles_populate_account_and_role_specific_navigation(self):
        for user,route in [(self.farmer,'settings-account'),(self.expert,'expert-settings')]:
            self.client.force_login(user)
            response=self.client.get(reverse(route))
            self.assertContains(response,user.get_full_name())
            self.assertContains(response,'settings-shell')
            self.assertContains(response,'for="id_full_name"')
            self.assertContains(response,'sidebar-logout-btn')
            self.assertNotContains(response,reverse('settings-location'))
            if user.role=='expert':
                self.assertNotContains(response,reverse('farm-list'))
                self.assertNotContains(response,reverse('crop-add'))
                self.assertContains(response,'Plant pathology')
                self.assertContains(response,'Existing description')

    def test_farmer_saves_only_account_fields(self):
        self.client.force_login(self.farmer)
        response=self.client.post(reverse('settings-account'),{'full_name':'New Farmer','email':'NEW@example.invalid','role':'expert','is_staff':'on','country':'KE'},follow=True)
        self.assertContains(response,'Account changes saved.')
        self.farmer.refresh_from_db()
        self.assertEqual((self.farmer.first_name,self.farmer.last_name,self.farmer.email),('New','Farmer','new@example.invalid'))
        self.assertEqual(self.farmer.role,'farmer');self.assertFalse(self.farmer.is_staff);self.assertEqual(self.farmer.country,'')

    def test_duplicate_email_and_long_name_preserve_inputs_and_database(self):
        self.client.force_login(self.farmer)
        response=self.client.post(reverse('settings-account'),{'full_name':'Kept Name','email':self.expert.email})
        self.assertEqual(response.status_code,200)
        self.assertIn('email',response.context['form'].errors)
        self.assertEqual(response.context['form']['full_name'].value(),'Kept Name')
        response=self.client.post(reverse('settings-account'),{'full_name':'x'*151,'email':self.farmer.email})
        self.assertIn('full_name',response.context['form'].errors)
        self.farmer.refresh_from_db();self.assertEqual(self.farmer.first_name,'Existing')

    def test_expert_account_only_legacy_post_preserves_profile(self):
        self.client.force_login(self.expert)
        response=self.client.post(reverse('expert-settings'),{'full_name':'Changed Expert','email':self.expert.email,'verification_status':'unverified','is_staff':'on'},follow=True)
        self.assertContains(response,'Account and professional profile saved.')
        self.profile.refresh_from_db();self.expert.refresh_from_db()
        self.assertEqual(self.profile.professional_description,'Existing description')
        self.assertTrue(self.profile.speaks_amharic);self.assertEqual(self.profile.verification_status,'verified');self.assertFalse(self.expert.is_staff)

    def test_expert_full_profile_supports_intentional_unchecked_languages(self):
        self.client.force_login(self.expert)
        data={'full_name':self.expert.get_full_name(),'email':self.expert.email,'profile_fields_present':'1','specialization':'Updated specialization','professional_description':'Updated description','service_areas':'Updated area','speaks_swahili':'on','availability':'unavailable'}
        self.assertRedirects(self.client.post(reverse('expert-settings'),data),reverse('expert-settings'))
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.speaks_english);self.assertFalse(self.profile.speaks_amharic);self.assertTrue(self.profile.speaks_swahili)
        self.assertEqual(self.profile.specialization,'Updated specialization');self.assertEqual(self.profile.availability,'unavailable')

    def test_invalid_expert_profile_saves_neither_account_nor_profile(self):
        self.client.force_login(self.expert)
        response=self.client.post(reverse('expert-settings'),{'full_name':'Unsaved Name','email':self.expert.email,'professional_description':'x'*1001})
        self.assertEqual(response.status_code,200)
        self.assertIn('professional_description',response.context['profile_form'].errors)
        self.expert.refresh_from_db();self.assertEqual(self.expert.first_name,'Existing')

    def test_preferences_persist_for_both_roles_and_invalid_choices_have_errors(self):
        for user,route in [(self.farmer,'settings-preferences'),(self.expert,'expert-settings-preferences')]:
            self.client.force_login(user)
            response=self.client.post(reverse(route),{'language':'am'},follow=True)
            self.assertEqual(response.status_code,200);user.refresh_from_db();self.assertEqual(user.preferred_language,'am')
            self.assertContains(response,'ምርጫዎች ተቀምጠዋል።')
            response=self.client.post(reverse(route),{'language':'invalid'})
            self.assertIn('language',response.context['form'].errors)
            user.refresh_from_db();self.assertEqual(user.preferred_language,'am')

    def test_permissions_and_post_only_logout_unchanged(self):
        for user,denied in [(self.farmer,['expert-settings','expert-settings-preferences','expert-settings-notifications']),
                            (self.expert,['settings-account','settings-preferences','settings-notifications','settings-location'])]:
            self.client.force_login(user)
            for route in denied:
                self.assertEqual(self.client.get(reverse(route)).status_code,403)
                self.assertEqual(self.client.post(reverse(route),{}).status_code,403)
            self.assertEqual(self.client.get(reverse('logout')).status_code,405)
            self.assertEqual(self.client.post(reverse('logout')).status_code,302)
            self.assertEqual(self.client.get(reverse('settings-account')).status_code,302)

    def test_multilingual_sections_and_real_inbox_controls(self):
        for user,routes in [(self.farmer,['settings-account','settings-preferences','settings-notifications']),
                            (self.expert,['expert-settings','expert-settings-preferences','expert-settings-notifications'])]:
            self.client.force_login(user)
            for language in ('en','sw','am'):
                self.client.cookies['django_language']=language
                for route in routes:
                    response=self.client.get(reverse(route))
                    self.assertEqual(response.status_code,200)
                    self.assertNotContains(response,'????')
                    self.assertNotContains(response,'expert_phone')
                    self.assertContains(response,'settings-nav')
                    if route=='expert-settings' and language in ('sw','am'):
                        self.assertContains(response,{'sw':'Imethibitishwa','am':'ተረጋግጧል'}[language])
                        self.assertNotContains(response,'>Verified<')
            notice=Notification.objects.create(recipient=user,event_type='new_message',event_key='settings-test')
            other_notice=Notification.objects.create(recipient=self.expert if user==self.farmer else self.farmer,event_type='new_message',event_key='other-settings-test'+str(user.pk))
            self.assertEqual(self.client.post(reverse('notifications:mark-all-read')).status_code,302)
            notice.refresh_from_db();other_notice.refresh_from_db();self.assertIsNotNone(notice.read_at);self.assertIsNone(other_notice.read_at)
