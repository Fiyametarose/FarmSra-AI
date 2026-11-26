from io import StringIO
from tempfile import TemporaryDirectory
from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from users.models import User
from crops.models import Farm,Crop
from diagnoses.models import DiagnosisCase
from diagnoses.tests.fixtures import image_upload


class CropRegistrationFlowTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(email='flow-owner@example.invalid',password=None)
        self.other=User.objects.create_user(email='flow-other@example.invalid',password=None)
        self.client.force_login(self.user)
        self.a=Farm.objects.create(farmer=self.user,name='Mekelle farm',location='Mekelle, Ethiopia')
        self.b=Farm.objects.create(farmer=self.user,name='Nairobi farm',location='Nairobi, Kenya')
        self.foreign=Farm.objects.create(farmer=self.other,name='Private foreign farm',location='Private foreign location')

    def register(self,species='tomato',farm=None,name=None):
        response=self.client.post(reverse('crop-add'),{'name':name or 'Plot '+species,'species':species,'planting_date':'2026-01-01','farm':(farm or self.a).pk},follow=True)
        self.assertRedirects(response,reverse('crop-list'))
        self.assertContains(response,name or 'Plot '+species)
        self.assertContains(response,'Crop registered successfully.')
        return self.user.registered_crops.get(name=name or 'Plot '+species)

    def test_one_farm_three_independent_crops(self):
        for species in ('tomato','maize','potato'):self.register(species)
        self.assertEqual(self.a.crops.count(),3)
        self.assertEqual(self.user.farms.count(),2)
        self.assertEqual(set(self.a.crops.values_list('species',flat=True)),{'tomato','maize','potato'})
        for crop in self.a.crops.all():
            self.assertEqual(crop.farmer,self.user)
            self.assertEqual(crop.planting_date.isoformat(),'2026-01-01')
            self.assertEqual(crop.location,'')
        page=self.client.get(reverse('farm-list'))
        self.assertEqual(next(f.crop_count for f in page.context['farms'] if f.pk==self.a.pk),3)

    def test_two_farms_species_filters_and_owned_counts(self):
        tomato=self.register();maize=self.register('maize');potato=self.register('potato',self.b)
        url=reverse('crop-list')
        page=self.client.get(url,{'farm':self.a.pk});self.assertContains(page,tomato.name);self.assertContains(page,maize.name);self.assertNotContains(page,potato.name)
        page=self.client.get(url,{'species':'potato'});self.assertContains(page,potato.name);self.assertNotContains(page,tomato.name)
        page=self.client.get(url,{'farm':self.b.pk,'species':'tomato'})
        self.assertContains(page,'No crops match these filters.')
        self.assertNotContains(self.client.get(reverse('farm-list')),self.foreign.name)

    def test_farm_links_prefill_the_correct_owned_farm(self):
        page=self.client.get(reverse('farm-list'))
        self.assertContains(page,reverse('crop-add')+'?farm='+str(self.a.pk))
        self.assertContains(page,reverse('crop-list')+'?farm='+str(self.a.pk))
        page=self.client.get(reverse('crop-add'),{'farm':self.b.pk})
        self.assertEqual(str(page.context['form']['farm'].value()),str(self.b.pk))
        self.assertContains(page,self.b.name+' — '+self.b.location)

    def test_registration_validation_preserves_every_field_without_partial_save(self):
        data={'name':'Invalid future plot','species':'maize','farm':str(self.b.pk),'planting_date':'2099-01-01'}
        page=self.client.post(reverse('crop-add'),data)
        self.assertEqual(page.status_code,200);self.assertIn('planting_date',page.context['form'].errors)
        for field,value in data.items():self.assertEqual(str(page.context['form'][field].value()),value)
        self.assertEqual(self.user.registered_crops.count(),0)

    def test_foreign_and_malformed_filters_and_farm_posts_rejected(self):
        for value in (str(self.foreign.pk),'not-a-uuid'):
            for route in ('crop-list','crop-add'):
                self.assertEqual(self.client.get(reverse(route),{'farm':value}).status_code,404)
        response=self.client.post(reverse('crop-add'),{'name':'Bad','species':'maize','farm':self.foreign.pk,'farmer':self.other.pk})
        self.assertEqual(response.status_code,200);self.assertEqual(Crop.objects.count(),0)

    def test_edit_reassign_then_safe_delete_and_restore_preserves_diagnosis(self):
        crop=self.register()
        case=DiagnosisCase.objects.create(farmer=self.user,registered_crop=crop,crop='tomato',image='preserved.jpg')
        response=self.client.post(reverse('crop-edit',args=[crop.pk]),{'name':'Changed plot','species':'tomato','farm':self.b.pk,'planting_date':'2025-03-01'})
        self.assertRedirects(response,reverse('crop-list'));crop.refresh_from_db()
        self.assertEqual(crop.farm,self.b)
        url=reverse('crop-delete',args=[crop.pk])
        self.client.get(url);crop.refresh_from_db();self.assertIsNone(crop.archived_at)
        self.client.post(url);crop.refresh_from_db();self.assertIsNotNone(crop.archived_at)
        self.assertTrue(DiagnosisCase.objects.filter(pk=case.pk,registered_crop=crop).exists())
        page=self.client.get(reverse('crop-list'));self.assertNotContains(page,'data-crop-id="'+str(crop.pk)+'"');self.assertContains(page,'View archived crops')
        page=self.client.get(reverse('crop-list'),{'state':'archived'});self.assertContains(page,crop.name)
        self.client.get(reverse('crop-restore',args=[crop.pk]));crop.refresh_from_db();self.assertIsNotNone(crop.archived_at)
        self.client.post(reverse('crop-restore',args=[crop.pk]));crop.refresh_from_db();self.assertIsNone(crop.archived_at)

    def test_diagnose_link_prefills_actual_crop_and_persists_case_relationship(self):
        crop=self.register('potato',self.b)
        url=reverse('case-upload',args=['potato'])
        page=self.client.get(reverse('crop-list'))
        self.assertContains(page,url+'?registered_crop='+str(crop.pk))
        page=self.client.get(url,{'registered_crop':crop.pk})
        self.assertEqual(str(page.context['form']['registered_crop'].value()),str(crop.pk))
        with TemporaryDirectory(dir=settings.BASE_DIR) as media,self.settings(MEDIA_ROOT=media):
            response=self.client.post(url+'?registered_crop='+str(crop.pk),{'registered_crop':crop.pk,'image':image_upload()})
            self.assertEqual(response.status_code,302)
            case=DiagnosisCase.objects.get()
            self.assertEqual(case.registered_crop.farm,self.b);self.assertEqual(case.location,self.b.location)

    def test_foreign_crop_actions_and_diagnose_queries_rejected(self):
        crop=Crop.objects.create(farmer=self.other,farm=self.foreign,growing_location_mode='farm',name='Secret crop',species='tomato')
        self.assertNotContains(self.client.get(reverse('crop-list')),crop.name)
        for route in ('crop-detail','crop-edit','crop-delete','crop-restore'):
            self.assertEqual(self.client.get(reverse(route,args=[crop.pk])).status_code,404)
            self.assertEqual(self.client.post(reverse(route,args=[crop.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('case-upload',args=['tomato']),{'registered_crop':crop.pk}).status_code,404)

    def test_inconsistent_farm_link_is_visible_for_correction_without_foreign_data(self):
        crop=Crop.objects.create(farmer=self.user,farm=self.foreign,growing_location_mode='farm',name='Owned broken link',species='tomato')
        page=self.client.get(reverse('crop-list'))
        self.assertContains(page,crop.name);self.assertContains(page,'Farm assignment needs correction.')
        self.assertNotContains(page,self.foreign.name);self.assertNotContains(page,self.foreign.location)
        self.assertNotContains(self.client.get(reverse('crop-detail',args=[crop.pk])),self.foreign.location)
        self.assertEqual(self.client.get(reverse('case-upload',args=['tomato']),{'registered_crop':crop.pk}).status_code,404)

    def test_archived_farms_remain_visible_and_restore_requires_active_assignment(self):
        crop=self.register();self.a.archived_at=timezone.now();self.a.save()
        crop.archived_at=timezone.now();crop.save()
        self.assertContains(self.client.get(reverse('farm-list')),self.a.name)
        self.client.post(reverse('crop-restore',args=[crop.pk]));crop.refresh_from_db();self.assertIsNotNone(crop.archived_at)

    def test_multilingual_pages_and_success(self):
        for language,notice in [('en','Crop registered successfully.'),('sw','Zao limesajiliwa.'),('am','ሰብሉ በተሳካ ሁኔታ ተመዝግቧል።')]:
            self.client.cookies['django_language']=language
            page=self.client.post(reverse('crop-add'),{'name':'Plot '+language,'species':'tomato','farm':self.a.pk},follow=True)
            self.assertContains(page,notice)
            self.assertNotContains(page,'????')
            self.assertEqual(self.client.get(reverse('farm-list')).status_code,200)

    def test_audit_is_read_only_and_reports_unregistered_farms(self):
        before=(Farm.objects.count(),Crop.objects.count(),DiagnosisCase.objects.count())
        output=StringIO();call_command('audit_crop_registrations',farmer_id=self.user.pk,stdout=output)
        self.assertIn(str(self.a.pk),output.getvalue())
        self.assertEqual(before,(Farm.objects.count(),Crop.objects.count(),DiagnosisCase.objects.count()))
