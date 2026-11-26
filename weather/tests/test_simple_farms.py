from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from users.models import User
from crops.models import Farm,Crop
from crops.forms import CropForm,FarmForm
from diagnoses.models import DiagnosisCase
from advisory.context import build_case_context
from weather.models import AdministrativeArea
from weather.tests.test_farm_registration import rectangle
from weather.tests.test_dashboard import observation
from weather.coordinates import saved_coordinates,save_coordinates
from weather.services import administrative_farm_point,fetch_case_weather,persist_weather_snapshot


class DropdownOnlyFarmTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(email='simple-farm@test.invalid',password=None)
        self.other=User.objects.create_user(email='other-simple@test.invalid',password=None)
        self.client.force_login(self.user)
        self.root=AdministrativeArea.objects.create(pk='iso3166:ET',name='Ethiopia',country_code='ET',level=0)
        self.region=AdministrativeArea.objects.create(pk='simple:region',name='Fixture region',country_code='ET',level=1,parent=self.root,geometry=rectangle(36,10,38,12),source_year='2025')
        self.zone=AdministrativeArea.objects.create(pk='simple:zone',name='Fixture zone',country_code='ET',level=2,parent=self.region,geometry=rectangle(36,10,37,11))
        self.data={'name':'Dropdown farm','country':'ET','area_id':self.zone.pk}

    def create_farm(self):
        response=self.client.post(reverse('farm-add'),self.data)
        self.assertRedirects(response,reverse('farm-list'))
        return self.user.farms.get()

    def test_create_without_coordinates_then_select_for_crop(self):
        farm=self.create_farm()
        self.assertEqual(farm.admin_area_id,self.zone.pk)
        self.assertIsNone(farm.latitude);self.assertIsNone(farm.longitude)
        self.assertEqual(farm.coordinate_source,'')
        form=CropForm({'name':'Tomatoes','species':'tomato','farm':farm.pk},farmer=self.user)
        self.assertTrue(form.is_valid(),form.errors)
        self.assertContains(self.client.get(reverse('farm-list')),farm.name)

    def test_region_only_is_enough_even_if_deeper_options_exist(self):
        form=FarmForm({**self.data,'area_id':self.region.pk},instance=Farm(farmer=self.user))
        self.assertTrue(form.is_valid(),form.errors)
        farm=form.save();self.assertEqual(farm.region,self.region.name);self.assertEqual(farm.subcounty,'')

    def test_country_only_allowed_when_no_details_available(self):
        AdministrativeArea.objects.create(pk='iso3166:UG',country_code='UG',level=0,name='Uganda')
        form=FarmForm({'name':'Country only','country':'UG'},instance=Farm(farmer=self.user))
        self.assertTrue(form.is_valid(),form.errors)
        self.assertIsNone(administrative_farm_point(form.save()))

    def test_name_country_and_region_errors_preserve_selected_values(self):
        response=self.client.post(reverse('farm-add'),{**self.data,'name':''})
        self.assertEqual(response.status_code,200)
        self.assertIn('name',response.context['form'].errors)
        self.assertEqual(response.context['form'].location_config['chain'],[self.region.pk,self.zone.pk])
        for changes,field in [({'country':''},'country'),({'area_id':''},'area_id'),({'area_id':'wrong'},'area_id')]:
            form=FarmForm({**self.data,**changes},instance=Farm(farmer=self.user))
            self.assertFalse(form.is_valid());self.assertIn(field,form.errors)
        self.assertFalse(self.user.farms.exists())

    def test_edit_and_success_messages(self):
        farm=self.create_farm()
        response=self.client.post(reverse('farm-edit',args=[farm.pk]),{**self.data,'name':'Changed'},follow=True)
        self.assertContains(response,'Farm changes saved.')
        farm.refresh_from_db();self.assertEqual(farm.name,'Changed')

    def test_return_to_crop_registration(self):
        response=self.client.post(reverse('farm-add')+'?return_to=crop',self.data)
        farm=self.user.farms.get()
        self.assertRedirects(response,reverse('crop-add')+'?farm='+str(farm.pk))

    def test_existing_exact_coordinate_preserved_on_name_change(self):
        farm=self.create_farm();save_coordinates(farm,10.4,36.4,'map_confirmed','farm')
        self.client.post(reverse('farm-edit',args=[farm.pk]),{**self.data,'name':'New name'})
        farm.refresh_from_db()
        self.assertEqual(saved_coordinates(farm)['lat'],10.4)

    def test_changing_administrative_selection_invalidates_old_exact_point(self):
        farm=self.create_farm();save_coordinates(farm,10.4,36.4,'map_confirmed','farm')
        self.client.post(reverse('farm-edit',args=[farm.pk]),{**self.data,'area_id':self.region.pk})
        farm.refresh_from_db();self.assertIsNone(saved_coordinates(farm))
        self.assertEqual(farm.latitude,10.4)
        self.assertEqual(administrative_farm_point(farm)['coordinate_source'],'administrative_area')

    def test_extra_pin_fields_cannot_fabricate_exact_coordinates(self):
        form=FarmForm({**self.data,'pin_latitude':11,'pin_longitude':37,'pin_confirmed':'on'},instance=Farm(farmer=self.user))
        self.assertTrue(form.is_valid(),form.errors);self.assertIsNone(form.save().latitude)

    def test_eligible_delete_requires_confirmation_and_owner(self):
        farm=self.create_farm();url=reverse('farm-delete',args=[farm.pk])
        self.assertContains(self.client.get(url),'Confirm deletion')
        self.assertTrue(Farm.objects.filter(pk=farm.pk).exists())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code,404);self.assertEqual(self.client.post(url).status_code,404)
        self.client.force_login(self.user);self.assertRedirects(self.client.post(url),reverse('farm-list'))
        self.assertFalse(Farm.objects.filter(pk=farm.pk).exists())

    def test_deletion_archives_farm_with_crop_and_diagnosis_history(self):
        farm=self.create_farm()
        crop=Crop.objects.create(farmer=self.user,farm=farm,growing_location_mode='farm',name='Tomatoes',species='tomato')
        case=DiagnosisCase.objects.create(farmer=self.user,registered_crop=crop,crop='tomato',image='preserved.jpg')
        self.client.post(reverse('farm-delete',args=[farm.pk]))
        farm.refresh_from_db();crop.refresh_from_db()
        self.assertIsNotNone(farm.archived_at);self.assertIsNotNone(crop.archived_at)
        self.assertTrue(DiagnosisCase.objects.filter(pk=case.pk,registered_crop=crop).exists())

    @patch('weather.views.get_weather_by_coords')
    @patch('weather.services.get_weather_by_coords')
    def test_approximate_dashboard_and_advisory_share_area_coordinates(self,case_weather,dashboard_weather):
        farm=self.create_farm();point=administrative_farm_point(farm)
        data=observation(timezone.now());case_weather.return_value=data;dashboard_weather.return_value=data
        page=self.client.get(reverse('weather:widget'),{'selection':'farm:'+str(farm.pk)})
        self.assertContains(page,'Approximate weather for the selected administrative area')
        self.assertEqual(dashboard_weather.call_args.args[:2],(point['lat'],point['lon']))
        crop=Crop.objects.create(farmer=self.user,farm=farm,growing_location_mode='farm',name='Tomato',species='tomato')
        case=DiagnosisCase.objects.create(farmer=self.user,registered_crop=crop,crop='tomato',image='example.jpg',status='completed',completed_at=timezone.now())
        values=fetch_case_weather(case);self.assertEqual(values['location_precision'],'administrative')
        persist_weather_snapshot(case,values)
        context=build_case_context(self.user,case)
        self.assertEqual(context['weather']['latitude'],point['lat'])
        self.assertIn('Approximate',context['weather']['accuracy_note'])
        farm.refresh_from_db();self.assertIsNone(farm.latitude)

    def test_no_map_fields_scripts_or_main_form_years_in_three_languages(self):
        for language,save in [('en','Save Farm'),('sw','Hifadhi Shamba'),('am','እርሻውን አስቀምጥ')]:
            self.client.cookies['django_language']=language
            page=self.client.get(reverse('farm-add'))
            self.assertContains(page,save)
            for marker in ('leaflet','farm-map','place-search','pin_confirmed','pin_latitude','pin_longitude','farm-location-picker.js'):
                self.assertNotContains(page,marker)
            self.assertEqual(set(page.context['form'].fields),{'name','country','area_id'})
