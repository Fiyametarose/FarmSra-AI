from django.test import TestCase
from django.utils import translation
from crops.forms import FarmForm
from crops.models import Farm
from users.models import User
from weather.coordinates import save_coordinates
from weather.models import AdministrativeArea
from weather.tests.test_farm_registration import rectangle


class LocationFormStateTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(email='form-state@example.invalid',password=None)
        parent=AdministrativeArea.objects.create(pk='iso3166:ET',name='Ethiopia',level=0,country_code='ET')
        self.chain=[]
        for level,name in enumerate(('Fixture region','Fixture zone','Fixture woreda','Fixture kebele'),1):
            parent=AdministrativeArea.objects.create(pk=f'state:{level}',name=name,level=level,country_code='ET',parent=parent,geometry=rectangle(36,10,40,13))
            self.chain.append(parent.pk)
        self.farm=Farm.objects.create(farmer=self.user,name='Farm',country='ET',admin_area=parent,location='Recorded place')
        save_coordinates(self.farm,11.5,37.5,'map_confirmed','farm')

    def test_saved_edit_preserves_country_and_full_selected_chain(self):
        for language in ('en','sw','am'):
            with translation.override(language):
                form=FarmForm(instance=self.farm)
                self.assertEqual(form['country'].value(),'ET')
                self.assertEqual(form['area_id'].value(),self.chain[-1])
                self.assertEqual(form.location_config['chain'],self.chain)

    def test_validation_failure_uses_posted_selection_not_saved_selection(self):
        other=AdministrativeArea.objects.create(pk='state:other',name='Other fixture zone',country_code='ET',level=2,parent_id=self.chain[0],geometry=rectangle(36,10,40,13))
        for language in ('en','sw','am'):
            with translation.override(language):
                form=FarmForm({'name':'','country':'ET','area_id':other.pk,'location_schema':'structured-v1','pin_latitude':11.6,'pin_longitude':37.6,'pin_confirmed':'on'},instance=self.farm)
                self.assertFalse(form.is_valid())
                self.assertEqual(form['area_id'].value(),other.pk)
                self.assertEqual(form.location_config['chain'],[self.chain[0],other.pk])
                self.assertNotIn('pin',form.location_config)  # Farm registration is dropdown-only.
        self.farm.refresh_from_db()
        self.assertEqual(self.farm.admin_area_id,self.chain[-1])

    def test_country_only_validation_failure_does_not_restore_previous_area(self):
        form=FarmForm({'name':'','country':'ET','area_id':'','location_schema':'structured-v1'},instance=self.farm)
        self.assertFalse(form.is_valid())
        self.assertEqual(form['area_id'].value(),'')
        self.assertEqual(form.location_config['chain'],[])
