import json
from datetime import timedelta
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.core.cache import cache
from users.models import User
from crops.models import Farm, Crop
from crops.forms import FarmForm, CropForm
from users.forms import FarmerRegistrationForm
from weather.models import AdministrativeArea, WeatherContext
from weather.coordinates import save_coordinates
from weather.services import registered_weather_location, weather_cache_keys, get_weather_by_coords, capture_automatic_case_weather
from diagnoses.models import DiagnosisCase
from advisory.context import build_case_context
from weather.tests.test_dashboard import observation


def rectangle(west, south, east, north):
    return {'type':'Polygon', 'coordinates':[[[west,south],[east,south],[east,north],[west,north],[west,south]]]}


class FarmRegistrationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email='farm-reg@test.com', password='test')
        self.other = User.objects.create_user(email='other-farm-reg@test.com', password='test')
        self.client.force_login(self.user)
        self.et = AdministrativeArea.objects.create(pk='iso3166:ET',name='Ethiopia',country_code='ET',level=0,source='https://example.org/test',geometry=rectangle(32,3,48,15))
        self.ke = AdministrativeArea.objects.create(pk='iso3166:KE',name='Kenya',country_code='KE',level=0,source='https://example.org/test',geometry=rectangle(33,-5,42,5))
        self.amhara = AdministrativeArea.objects.create(pk='test:amhara',name='Amhara',country_code='ET',level=1,parent=self.et,source='https://example.org/test',source_year='2020',geometry=rectangle(36,10,40,13))
        self.nairobi = AdministrativeArea.objects.create(pk='test:nairobi',name='Nairobi',country_code='KE',level=1,parent=self.ke,source='https://example.org/test',geometry=rectangle(36.5,-1.5,37.2,-1))

    def pin_data(self, **overrides):
        data = {'name':'Actual farm', 'country':'ET','area_id':self.amhara.pk,'location_schema':'structured-v1',
                'pin_latitude':'11.59','pin_longitude':'37.39','pin_confirmed':'on'}
        data.update(overrides)
        return data

    def farm(self, owner=None, name='Farm A', lat=11.59, lon=37.39):
        farm = Farm.objects.create(farmer=owner or self.user, name=name, location=name+' registered address')
        save_coordinates(farm,lat,lon,'map_confirmed','farm')
        return farm

    def test_farm_form_stores_sourced_ids_without_fabricating_coordinates(self):
        form = FarmForm(self.pin_data(), instance=Farm(farmer=self.user))
        self.assertTrue(form.is_valid(), form.errors)
        farm = form.save()
        self.assertEqual(farm.admin_area_id,self.amhara.pk)
        self.assertEqual((farm.country, farm.country_name, farm.region),('ET','Ethiopia','Amhara'))
        self.assertEqual((farm.latitude,farm.longitude),(None,None))
        self.assertEqual(farm.coordinate_source,'')
        self.assertEqual(farm.coordinate_address,'')
        self.assertEqual(farm.ward,'')

    def test_wrong_country_and_retired_area_are_rejected(self):
        form=FarmForm(self.pin_data(country='KE'),instance=Farm(farmer=self.user))
        self.assertFalse(form.is_valid())
        self.amhara.active=False;self.amhara.save(update_fields=['active'])
        form=FarmForm(self.pin_data(),instance=Farm(farmer=self.user))
        self.assertFalse(form.is_valid())

    def test_deepest_available_level_can_save_without_coordinates(self):
        data={'name':'Region farm','country':'ET','area_id':self.amhara.pk}
        form=FarmForm(data,instance=Farm(farmer=self.user))
        self.assertTrue(form.is_valid(),form.errors)
        farm=form.save()
        self.assertEqual(farm.admin_area_id,self.amhara.pk)
        self.assertIsNone(farm.latitude)
        self.assertEqual(farm.ward,'')

    def test_available_kebele_uses_all_published_parent_ids(self):
        parent=self.amhara
        for level,name in [(2,'Fixture zone'),(3,'Fixture woreda'),(4,'Fixture kebele')]:
            parent=AdministrativeArea.objects.create(pk=f'fixture:level{level}',name=name,country_code='ET',level=level,parent=parent,source='https://example.org/explicit-test-fixture',geometry=rectangle(36,10,40,13))
        form=FarmForm(self.pin_data(area_id=parent.pk),instance=Farm(farmer=self.user))
        self.assertTrue(form.is_valid(),form.errors)
        farm=form.save()
        self.assertEqual((farm.subcounty,farm.ward,farm.locality),('Fixture zone','Fixture woreda','Fixture kebele'))
        self.assertEqual(farm.admin_area_id,parent.pk)

    def test_public_registration_collects_account_then_redirects_to_farm_creation(self):
        self.client.logout()
        data = dict(full_name='New Farmer',email='new-pin@test.com',preferred_language='am',
                    password1='a-safe-password-948237',password2='a-safe-password-948237',terms_accepted='on')
        response = self.client.post(reverse('register'),data)
        self.assertRedirects(response,reverse('farm-add'))
        user = User.objects.get(email='new-pin@test.com')
        self.assertFalse(user.farms.exists())
        self.assertIsNone(user.latitude)
        self.assertEqual(user.preferred_language,'am')

    def test_guided_correction_preserves_the_original_manual_address(self):
        self.user.country='ET'; self.user.region='Tigray'; self.user.town='Mekelle'; self.user.locality='Hidase'; self.user.save()
        original=self.user.farm_location
        response=self.client.post(reverse('settings-location'),self.pin_data(farm_name='Corrected farm'))
        self.assertRedirects(response,reverse('farm-list'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.legacy_location_text,original)
        self.assertEqual(self.user.admin_area_id,self.amhara.pk)
        self.assertEqual(self.user.farms.get(is_profile=True).legacy_location_text,original)

    def test_crop_can_inherit_only_an_owned_confirmed_farm(self):
        farm = self.farm()
        form = CropForm({'name':'Tomatoes','species':'tomato','status':'active','farm':str(farm.pk),
                         'growing_location_mode':'farm','location_schema':'structured-v1'},farmer=self.user)
        self.assertTrue(form.is_valid(),form.errors)
        crop = form.save(commit=False)
        crop.farmer = self.user; crop.save()
        point,source,error = registered_weather_location(self.user,crop)
        self.assertEqual((point['lat'],point['lon']),(farm.latitude,farm.longitude))
        self.assertEqual(source,'registered_farm')
        alien = self.farm(owner=self.other)
        invalid = CropForm({'name':'Other','species':'tomato','status':'active','farm':str(alien.pk),
                            'growing_location_mode':'farm'},farmer=self.user)
        self.assertFalse(invalid.is_valid())

    def test_crop_editor_ignores_posted_own_location_and_uses_selected_farm(self):
        farm = self.farm()
        form = CropForm(self.pin_data(name='Maize',species='maize',farm=str(farm.pk),
                        growing_location_mode='explicit',country='KE',area_id=self.nairobi.pk,
                        pin_latitude='-1.219',pin_longitude='36.889'),farmer=self.user)
        self.assertTrue(form.is_valid(),form.errors)
        crop=form.save(commit=False);crop.farmer=self.user;crop.save()
        point,_,_=registered_weather_location(self.user,crop)
        self.assertEqual((point['lat'],point['lon']),(farm.latitude,farm.longitude))

    @patch('weather.views.get_weather_by_coords')
    def test_switching_farms_and_refresh_keep_the_correct_coordinates(self, weather):
        a = self.farm()
        b = self.farm(name='Farm B',lat=-1.219,lon=36.889)
        weather.return_value=observation(timezone.now())
        for farm in (a,b,a):
            response=self.client.get(reverse('weather:widget'),{'selection':'farm:'+str(farm.pk)})
            self.assertEqual(weather.call_args.args[:2],(farm.latitude,farm.longitude))
            self.assertContains(response,farm.name)
        self.client.get(reverse('weather:widget'),{'refresh':'1'})
        self.assertEqual(weather.call_args.args[:2],(a.latitude,a.longitude))

    @patch('weather.views.get_weather_by_coords')
    def test_another_farmers_selection_is_never_used(self, weather):
        own=self.farm(); alien=self.farm(owner=self.other,lat=-1.219,lon=36.889)
        response=self.client.get(reverse('weather:widget'),{'selection':'farm:'+str(alien.pk)})
        self.assertEqual(response.status_code,400); weather.assert_not_called()
        session=self.client.session; session['weather_selection']='farm:'+str(alien.pk); session.save()
        weather.return_value=observation(timezone.now())
        self.client.get(reverse('weather:widget'))
        self.assertEqual(weather.call_args.args[:2],(own.latitude,own.longitude))

    @patch('weather.services.get_weather_by_coords')
    def test_diagnosis_and_advisory_ignore_last_dashboard_farm(self, weather):
        a=self.farm(); b=self.farm(name='B',lat=-1.219,lon=36.889)
        crop=Crop.objects.create(farmer=self.user,name='Tomato A',species='tomato',farm=a,growing_location_mode='farm')
        session=self.client.session; session['weather_selection']='farm:'+str(b.pk); session.save()
        case=DiagnosisCase.objects.create(farmer=self.user,registered_crop=crop,crop='tomato',image='cases/test.jpg')
        weather.return_value=observation(timezone.now())
        capture_automatic_case_weather(case)
        context=build_case_context(self.user,DiagnosisCase.objects.get(pk=case.pk))
        self.assertEqual((context['weather']['latitude'],context['weather']['longitude']),(a.latitude,a.longitude))
        self.assertEqual(weather.call_args.args[:2],(a.latitude,a.longitude))

    @patch('weather.views.get_weather_by_coords')
    def test_unconfirmed_farm_never_uses_town_or_profile_weather(self, weather):
        farm=Farm.objects.create(farmer=self.user,name='Pending',location='Mekelle, Ethiopia')
        save_coordinates(farm,13.49667,39.47528,'geocoded','town')
        response=self.client.get(reverse('weather:widget'),{'selection':'farm:'+str(farm.pk)})
        self.assertEqual(response.context['location_status'],'geocoding_failed')
        weather.assert_not_called()
        self.assertContains(response,'Mekelle, Ethiopia')

    def test_cascades_are_parent_scoped_and_empty_levels_not_fabricated(self):
        for parent, expected in ((self.et,['Amhara']),(self.ke,['Nairobi']),(self.amhara,[])):
            data=self.client.get(reverse('weather:areas'),{'parent':parent.pk}).json()
            self.assertEqual([row['name'] for row in data['options']],expected)
        self.assertEqual(self.client.get(reverse('weather:areas'),{'parent':'missing'}).status_code,400)
        self.assertEqual(self.client.get(reverse('weather:areas'),{'parent':self.et.pk,'q':'Amh'}).json()['options'][0]['id'],self.amhara.pk)

    @patch('weather.services.get_weather_by_coords')
    def test_corrected_farm_pin_refreshes_advisory_and_retains_old_snapshot(self, weather):
        from weather.services import persist_weather_snapshot
        from advisory.workflow import enqueue_for_case
        from weather.models import WeatherSnapshot
        farm=self.farm()
        crop=Crop.objects.create(farmer=self.user,name='Crop',species='tomato',farm=farm,growing_location_mode='farm')
        case=DiagnosisCase.objects.create(farmer=self.user,registered_crop=crop,crop='tomato',image='cases/test.jpg',status='completed',
              predicted_class='Tomato_Early_blight',model_confidence=.9,completed_at=timezone.now())
        persist_weather_snapshot(case,{'location_name':'Earlier point','location_source':'registered_farm','latitude':13.49,'longitude':39.47,
                'provider':'Open-Meteo','observed_at':timezone.now()-timedelta(hours=2),'temperature':19})
        self.assertTrue(case.weather_location_mismatch)
        weather.return_value=observation(timezone.now(),temperature=27)
        job=enqueue_for_case(case,self.user)
        self.assertEqual(job.advisory_version.context_snapshot['weather']['latitude'],farm.latitude)
        self.assertEqual(job.advisory_version.context_snapshot['weather']['temperature'],27)
        self.assertEqual(WeatherSnapshot.objects.filter(diagnosis=case).count(),2)
        self.assertTrue(WeatherSnapshot.objects.filter(diagnosis=case,temperature=19).exists())

    @patch('weather.services.get_weather_by_coords',return_value=None)
    def test_failed_refresh_never_reuses_weather_from_a_different_point(self, weather):
        from weather.services import persist_weather_snapshot
        from advisory.workflow import enqueue_for_case
        farm=self.farm()
        crop=Crop.objects.create(farmer=self.user,name='Crop',species='tomato',farm=farm,growing_location_mode='farm')
        case=DiagnosisCase.objects.create(farmer=self.user,registered_crop=crop,crop='tomato',image='cases/test.jpg',status='completed',
              predicted_class='Tomato_Early_blight',model_confidence=.9,completed_at=timezone.now())
        persist_weather_snapshot(case,{'location_name':'Earlier point','location_source':'registered_farm','latitude':13.49,'longitude':39.47,
                'provider':'Open-Meteo','observed_at':timezone.now()-timedelta(hours=2),'temperature':19})
        job=enqueue_for_case(case,self.user)
        self.assertIsNone(job.advisory_version.context_snapshot['weather'])
        self.assertTrue(job.advisory_version.context_snapshot['weather_location_mismatch'])
        self.assertEqual(WeatherContext.objects.get(diagnosis=case).temperature,19)

    def test_geography_ui_and_forms_render_in_three_languages(self):
        for language in ('en','sw','am'):
            for route in ('farm-add',):
                response=self.client.get(reverse(route),HTTP_ACCEPT_LANGUAGE=language)
                self.assertEqual(response.status_code,200)
                html=response.content.decode('utf-8')
                self.assertIn('location-selector',html)
                self.assertIn('id_country',html)
                self.assertNotRegex(html,r'\?{2,}|\ufffd')


class GeographicWeatherCacheTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_cache_key_includes_coordinates_parameters_and_window(self):
        now=timezone.now().replace(minute=0,second=0,microsecond=0)
        a=weather_cache_keys(13.48,39.45,now)[0]
        self.assertEqual(a,weather_cache_keys(13.480,39.450,now)[0])
        self.assertNotEqual(a,weather_cache_keys(-1.219,36.889,now)[0])
        self.assertNotEqual(a,weather_cache_keys(13.48,39.45,now+timedelta(minutes=31))[0])
        with patch('weather.services.weather_request_parameters',return_value={'latitude':13.48,'longitude':39.45,'forecast_days':7}):
            self.assertNotEqual(a,weather_cache_keys(13.48,39.45,now)[0])

    @patch('weather.services.urllib.request.urlopen')
    def test_identical_real_values_at_different_points_are_not_artificially_changed(self, opened):
        now=timezone.now()
        response=MagicMock(); response.__enter__.return_value.read.return_value=json.dumps({
            'current':{'time':now.isoformat(),'temperature_2m':22,'relative_humidity_2m':70,'precipitation':0,'weather_code':0}}).encode()
        opened.return_value=response
        a=get_weather_by_coords(11.59,37.39,'A')
        b=get_weather_by_coords(-1.219,36.889,'B')
        self.assertEqual(a['temperature'],b['temperature'])
        self.assertEqual(opened.call_count,2)
        self.assertNotEqual(opened.call_args_list[0].args[0].full_url,opened.call_args_list[1].args[0].full_url)
        cached=get_weather_by_coords(11.59,37.39,'Another farmer same coordinate')
        self.assertEqual(opened.call_count,2)
        self.assertEqual(cached['town'],'Another farmer same coordinate')
        self.assertNotIn('town',cache.get(weather_cache_keys(11.59,37.39)[0]))


class PlaceProviderFallbackTests(TestCase):
    def setUp(self):
        cache.clear()
        self.country=AdministrativeArea.objects.create(pk='iso3166:KE',name='Kenya',country_code='KE',level=0,source='https://example.org/test')
        self.area=AdministrativeArea.objects.create(pk='fixture:nairobi',name='Nairobi',country_code='KE',level=1,parent=self.country,
            source='https://example.org/test',geometry=rectangle(36.5,-1.5,37.2,-1))

    @patch('weather.geography_views.urllib.request.urlopen',side_effect=TimeoutError())
    @patch('weather.geography_views.town_options')
    def test_second_provider_resolves_only_supplied_locality_within_boundary(self, towns, photon):
        towns.side_effect=lambda name,*args: [{'id':8693323,'name':'Kasarani','lat':-1.21743,'lon':36.89759,'feature_code':'PPLX'}] if name=='Kasarani' else []
        response=self.client.get(reverse('weather:suggestions'),{'country':'KE','area':self.area.pk,'q':'TRM Drive, Kasarani'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['options'][0]['name'],'Kasarani')
        self.assertEqual(response.json()['options'][0]['precision'],'search_candidate')
        self.assertEqual([call.args[0] for call in towns.call_args_list],['TRM Drive','Kasarani'])

    @patch('weather.geography_views.urllib.request.urlopen')
    @patch('weather.geography_views.town_options',return_value=[])
    def test_unrelated_city_is_rejected_instead_of_substituting_nairobi(self, towns, photon):
        response=MagicMock(); response.__enter__.return_value.read.return_value=json.dumps({'features':[
            {'properties':{'countrycode':'ET','name':'Other country'},'geometry':{'coordinates':[39.47,13.49]}},
            {'properties':{'countrycode':'KE','name':'Wrong region'},'geometry':{'coordinates':[35,1]}}]}).encode()
        photon.return_value=response
        result=self.client.get(reverse('weather:suggestions'),{'country':'KE','area':self.area.pk,'q':'TRM Drive'}).json()
        self.assertEqual(result['options'],[])
        self.assertEqual(towns.call_args.args[0],'TRM Drive')

    @patch('weather.geography_views.urllib.request.urlopen',side_effect=TimeoutError())
    @patch('weather.geography_views.town_options')
    def test_total_provider_outage_has_explicit_unavailable_status(self, towns, photon):
        from weather.geocoding import GeocodeResults
        towns.return_value=GeocodeResults(unavailable=True)
        response=self.client.get(reverse('weather:suggestions'),{'country':'KE','area':self.area.pk,'q':'TRM Drive'})
        self.assertEqual(response.status_code,503)
        self.assertIn('temporarily unavailable',response.json()['message'])
