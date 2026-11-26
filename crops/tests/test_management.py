from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch
from django.apps import apps
from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from django.utils import timezone
from users.models import User
from crops.models import Farm, Crop
from crops.forms import CropForm
from weather.coordinates import save_coordinates
from weather.services import registered_weather_location
from diagnoses.models import DiagnosisCase


class FarmManagementTests(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user(email='owner-management@test.com',password='pwd')
        self.other=User.objects.create_user(email='other-management@test.com',password='pwd')
        self.client.force_login(self.owner)
        self.a=Farm.objects.create(farmer=self.owner,name='Farm A',location='Amhara, Ethiopia')
        self.b=Farm.objects.create(farmer=self.owner,name='Farm B',location='Nairobi, Kenya')
        save_coordinates(self.a,11.59,37.39,'map_confirmed','farm')
        save_coordinates(self.b,-1.21743,36.89759,'map_confirmed','farm')
        self.crop=Crop.objects.create(farmer=self.owner,name='Tomato',species='tomato',farm=self.a,growing_location_mode='farm',notes='preserve',status='harvested')
        self.case=DiagnosisCase.objects.create(farmer=self.owner,registered_crop=self.crop,crop='tomato',image='history.jpg')

    def test_crop_editor_contains_only_four_fields_without_map(self):
        response=self.client.get(reverse('crop-add'))
        self.assertEqual(list(response.context['form'].fields),['name','species','planting_date','farm'])
        for marker in ('farm-map','growing_location_mode','country-search','location-selector'):
            self.assertNotContains(response,marker)
        self.assertContains(response,reverse('farm-add'))

    def test_single_farm_is_preselected(self):
        self.b.archived_at=timezone.now();self.b.save()
        form=CropForm(farmer=self.owner)
        self.assertEqual(form.initial['farm'],self.a.pk)

    def test_reassignment_retains_history_notes_and_status(self):
        response=self.client.post(reverse('crop-edit',args=[self.crop.pk]),{'name':'Renamed','species':'tomato','farm':self.b.pk})
        self.assertEqual(response.status_code,302)
        self.crop.refresh_from_db();self.case.refresh_from_db()
        self.assertEqual(self.crop.farm_id,self.b.pk)
        self.assertEqual((self.crop.notes,self.crop.status),('preserve','harvested'))
        self.assertEqual(self.case.registered_crop_id,self.crop.pk)
        point,_,error=registered_weather_location(self.owner,self.crop)
        self.assertIsNone(error);self.assertEqual((point['lat'],point['lon']),(-1.21743,36.89759))

    def test_farm_archive_requires_post_and_preserves_history(self):
        url=reverse('farm-archive',args=[self.a.pk])
        self.assertEqual(self.client.get(url).status_code,200)
        self.a.refresh_from_db();self.assertIsNone(self.a.archived_at)
        self.assertEqual(self.client.post(url).status_code,302)
        self.a.refresh_from_db();self.crop.refresh_from_db()
        self.assertIsNotNone(self.a.archived_at);self.assertIsNotNone(self.crop.archived_at)
        self.assertTrue(DiagnosisCase.objects.filter(pk=self.case.pk,registered_crop=self.crop).exists())
        self.assertContains(self.client.get(reverse('farm-list')),'Farm A')  # Historical registrations remain discoverable.
        self.assertNotContains(self.client.get(reverse('crop-list')),reverse('crop-detail',args=[self.crop.pk]))

    def test_reassign_before_archive_keeps_crop_active(self):
        self.crop.farm=self.b;self.crop.save()
        self.client.post(reverse('farm-archive',args=[self.a.pk]))
        self.crop.refresh_from_db();self.assertIsNone(self.crop.archived_at)

    def test_crop_archive_retains_case_and_owner_access(self):
        url=reverse('crop-archive',args=[self.crop.pk])
        self.client.get(url);self.crop.refresh_from_db();self.assertIsNone(self.crop.archived_at)
        self.client.post(url)
        self.assertTrue(DiagnosisCase.objects.filter(pk=self.case.pk).exists())
        self.assertEqual(self.client.get(reverse('crop-detail',args=[self.crop.pk])).status_code,200)

    def test_foreign_edit_and_archive_rejected(self):
        self.client.force_login(self.other)
        for route,obj in [('farm-edit',self.a),('farm-archive',self.a),('crop-edit',self.crop),('crop-archive',self.crop)]:
            self.assertEqual(self.client.get(reverse(route,args=[obj.pk])).status_code,404)
            self.assertEqual(self.client.post(reverse(route,args=[obj.pk])).status_code,404)

    def test_farm_selection_rejects_archived_and_foreign_sites(self):
        alien=Farm.objects.create(farmer=self.other,name='Foreign')
        self.client.post(reverse('farm-archive',args=[self.a.pk]))
        for farm in (self.a,alien):
            form=CropForm({'name':'X','species':'maize','farm':farm.pk},farmer=self.owner)
            self.assertFalse(form.is_valid())

    @patch('weather.views.get_weather_by_coords')
    def test_dashboard_maps_crop_selection_to_its_farm(self,weather):
        weather.return_value=None
        response=self.client.get(reverse('weather:widget'),{'selection':'crop:'+str(self.crop.pk)})
        self.assertEqual(response.status_code,200)
        self.assertEqual(weather.call_args.args[:2],(11.59,37.39))
        self.assertContains(response,'value="farm:'+str(self.a.pk)+'" selected')

    @patch('weather.views.get_weather_by_coords')
    def test_archived_farm_weather_selection_rejected(self,weather):
        self.client.post(reverse('farm-archive',args=[self.a.pk]))
        response=self.client.get(reverse('weather:widget'),{'selection':'farm:'+str(self.a.pk)})
        self.assertEqual(response.status_code,400);weather.assert_not_called()

    def test_legacy_migration_copies_exact_data_without_geocoding(self):
        crop=Crop.objects.create(farmer=self.owner,name='Legacy',species='maize',location='Recorded text',latitude=13.4,longitude=39.4,coordinate_source='geocoded',coordinate_precision='town',coordinate_address='Recorded text')
        import_module('crops.migrations.0006_preserve_legacy_growing_sites').preserve_sites(apps,SimpleNamespace(connection=SimpleNamespace(alias='default')))
        crop.refresh_from_db()
        self.assertEqual(crop.location,'Recorded text');self.assertEqual(crop.growing_location_mode,'farm')
        self.assertEqual((crop.farm.latitude,crop.farm.longitude,crop.farm.coordinate_precision),(13.4,39.4,'town'))

    def test_multilingual_management_and_combobox_markup(self):
        for language,heading in [('en','My Farms'),('sw','Mashamba Yangu'),('am','የእኔ እርሻዎች')]:
            self.client.cookies['django_language']=language
            self.assertContains(self.client.get(reverse('farm-list')),heading)
            page=self.client.get(reverse('farm-add'))
            self.assertContains(page,'search-combobox.js')
            self.assertNotContains(page,'id="country-search"')
            self.assertNotContains(page,'????')
            self.assertEqual(page['Referrer-Policy'],'strict-origin-when-cross-origin')

    def test_account_signup_has_no_location_editor(self):
        self.client.logout()
        page=self.client.get(reverse('register'))
        self.assertNotContains(page,'farm-map');self.assertNotContains(page,'id_country')
        self.assertContains(page,'preferred_language')

    def test_profile_imported_farm_picker_edits_canonical_farm_not_person(self):
        self.a.is_profile=True;self.a.save()
        response=self.client.post(reverse('weather:registered-farm-location',args=[self.a.pk]),{'latitude':11.6,'longitude':37.4,'confirm':'on'})
        self.assertEqual(response.status_code,302)
        self.a.refresh_from_db();self.owner.refresh_from_db()
        self.assertEqual((self.a.latitude,self.a.longitude),(11.6,37.4))
        self.assertIsNone(self.owner.latitude)

    @patch('weather.views.get_weather_by_coords')
    def test_corrupt_foreign_farm_relationship_does_not_fall_back(self,weather):
        alien=Farm.objects.create(farmer=self.other,name='Foreign')
        self.crop.farm=alien;self.crop.save()
        response=self.client.get(reverse('weather:widget'),{'selection':'crop:'+str(self.crop.pk)})
        self.assertEqual(response.status_code,400);weather.assert_not_called()

    def test_diagnosis_labels_use_linked_farm_despite_stale_crop_or_device_text(self):
        from diagnoses.forms import DiagnosisUploadForm
        from diagnoses.tests.fixtures import image_upload
        self.crop.location='Old site';self.crop.save()
        form=DiagnosisUploadForm({'registered_crop':self.crop.pk,'location':'50, 50','location_source':'browser_geolocation'},
                                 {'image':image_upload()},farmer=self.owner,crop_species='tomato')
        self.assertTrue(form.is_valid(),form.errors)
        case=form.save(commit=False)
        self.assertEqual(case.location,self.a.location)
        self.assertEqual(case.location_source,'')
        self.assertEqual(case.growing_location_snapshot['name'],self.a.location)
