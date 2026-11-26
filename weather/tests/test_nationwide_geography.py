import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils.translation import override
from users.models import User
from crops.models import Farm
from crops.forms import FarmForm
from weather.models import AdministrativeArea as Area
from weather.nationwide import integrate


class NationwideGeographyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root=Area.objects.create(pk='iso3166:KE',country_code='KE',level=0,name='Kenya')
        cls.county=Area.objects.create(pk='hdx:KE:KE001',country_code='KE',level=1,name='Mombasa',parent=cls.root)
        cls.constituency=Area.objects.create(pk='hdx:KE:KE001001',country_code='KE',level=2,name='Changamwe',parent=cls.county)

    def record(self,**values):
        return {'id':'iebc:KE:ward:0001','parent':self.constituency.pk,'country':'KE','level':3,
            'name':'PORT REITZ','division':'Ward','kind':'electoral','source':'https://www.iebc.or.ke/docs/rov_per_caw.pdf',
            'year':'2022','metadata':{'county_code':'001'},**values}

    def test_existing_ward_reused_and_source_parent_and_name_preserved(self):
        original=Area.objects.create(pk='gb:KE:original',name='Port Reitz',country_code='KE',level=3,
            division_name='Ward',parent=self.constituency,source='https://www.geoboundaries.org/')
        integrate([self.record()]);integrate([self.record()])
        original.refresh_from_db()
        self.assertEqual(original.parent_id,self.constituency.pk)
        self.assertEqual(original.name,'Port Reitz')
        self.assertEqual(original.source,'https://www.geoboundaries.org/')
        self.assertEqual(original.source_metadata['official_id'],'iebc:KE:ward:0001')
        self.assertIn('PORT REITZ',original.aliases)
        self.assertEqual(Area.objects.filter(level=3).count(),1)

    def test_verified_electoral_parent_corrected_without_rewriting_source_parent(self):
        wrong=Area.objects.create(pk='old-parent',name='Wrong published branch',country_code='KE',level=2,parent=self.county)
        ward=Area.objects.create(pk='old-ward',name='Port Reitz',country_code='KE',level=3,division_name='Ward',parent=wrong)
        integrate([self.record()]);ward.refresh_from_db()
        self.assertEqual(ward.parent_id,wrong.pk)
        self.assertEqual(ward.selection_parent_id,self.constituency.pk)
        self.assertEqual(ward.ancestors()[-2].pk,self.constituency.pk)
        self.assertEqual(ward.ancestors(selection=False)[-2].pk,wrong.pk)
        correct=self.client.get(reverse('weather:areas'),{'parent':self.constituency.pk,'centers':'0'}).json()
        old=self.client.get(reverse('weather:areas'),{'parent':wrong.pk,'centers':'0'}).json()
        self.assertEqual([a['id'] for a in correct['options']],[ward.pk]);self.assertEqual(old['options'],[])

    def test_all_pages_include_every_child_without_skips_and_alias_search(self):
        Area.objects.bulk_create([Area(id=f'child:{i:03}',name=f'Child {i:03}',country_code='KE',level=3,
            parent=self.constituency,aliases=['Alternate spelling'] if i==220 else []) for i in range(251)])
        ids=[]
        for page in (1,2,3):
            payload=self.client.get(reverse('weather:areas'),{'parent':self.constituency.pk,'page':page,'centers':'0'}).json()
            self.assertEqual(payload['total'],251);ids.extend(a['id'] for a in payload['options'])
            self.assertEqual(payload['has_more'],page<3)
        self.assertEqual(len(ids),251);self.assertEqual(len(set(ids)),251)
        payload=self.client.get(reverse('weather:areas'),{'parent':self.constituency.pk,'q':'alternate','centers':'0'}).json()
        self.assertEqual([a['id'] for a in payload['options']],['child:220'])

    def test_saved_value_outside_first_page_is_retained_without_losing_page_boundary(self):
        Area.objects.bulk_create([Area(id=f'p:{i}',name=f'Place {i:03}',country_code='KE',level=3,parent=self.constituency) for i in range(210)])
        first=self.client.get(reverse('weather:areas'),{'parent':self.constituency.pk,'selected':'p:209','centers':'0'}).json()
        self.assertIn('p:209',[a['id'] for a in first['options']])
        self.assertIn('p:99',[a['id'] for a in first['options']])

    def test_administrative_and_electoral_branches_are_distinct(self):
        integrate([self.record(),self.record(id='knbs:KE:subcounty:101',parent=self.county.pk,level=2,
            name='CHANGAMWE',division='Subcounty',kind='administrative_census',
            source='https://repository.knbs.or.ke/handle/knbs-ke-repo/442')])
        children=Area.objects.filter(parent=self.county)
        self.assertEqual(children.count(),2)
        self.assertEqual(children.get(pk='knbs:KE:subcounty:101').hierarchy_kind,'administrative_census')

    def test_cross_country_parent_rolls_back_entire_import(self):
        with self.assertRaises(ValidationError):integrate([self.record(),self.record(id='bad',country='ET')])
        self.assertFalse(Area.objects.filter(level=3).exists())

    def test_foreign_source_rejected(self):
        with self.assertRaises(ValidationError):integrate([self.record(source='https://example.invalid/unverified')])

    def test_dry_run_does_not_persist_and_nationwide_count_guard(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/'source.json'
            path.write_text(json.dumps({'records':[self.record()]}))
            call_command('import_nationwide_geography',manifest=path,stdout=io.StringIO())
        self.assertFalse(Area.objects.filter(level=3).exists())

    def test_farm_saves_at_each_available_level_without_coordinates_in_three_languages(self):
        owner=User.objects.create_user(email='coverage-test@example.invalid',password=None)
        integrate([self.record()]);ward=Area.objects.get(level=3)
        for language in ('en','sw','am'):
            with override(language):
                for area in (self.county,self.constituency,ward):
                    form=FarmForm({'name':'Coverage farm','country':'KE','area_id':area.pk},instance=Farm(farmer=owner))
                    self.assertTrue(form.is_valid(),form.errors)
                    farm=form.save();farm.refresh_from_db()
                    self.assertEqual(farm.admin_area_id,area.pk)
                    self.assertIn(area.name,farm.location)
                    self.assertIsNone(farm.latitude)
                self.client.force_login(owner)
                response=self.client.get(reverse('farm-list'))
                self.assertContains(response,'Coverage farm')

    def test_deeper_administrative_names_survive_farm_display(self):
        parent=self.constituency
        for level,name in [(3,'Division fixture'),(4,'Location fixture'),(5,'Sublocation fixture')]:
            parent=Area.objects.create(pk='deep:'+str(level),country_code='KE',parent=parent,level=level,name=name)
        owner=User.objects.create_user(email='deep@example.invalid',password=None)
        form=FarmForm({'name':'Deep farm','country':'KE','area_id':parent.pk},instance=Farm(farmer=owner))
        self.assertTrue(form.is_valid(),form.errors)
        farm=form.save()
        for name in ('Division fixture','Location fixture','Sublocation fixture'):self.assertIn(name,farm.location)

    def test_addis_selection_skips_source_grouping_and_uses_subcity(self):
        et=Area.objects.create(pk='iso3166:ET',country_code='ET',level=0,name='Ethiopia')
        city=Area.objects.create(pk='addis',country_code='ET',level=1,name='Addis Ababa',parent=et)
        grouping=Area.objects.create(pk='group',country_code='ET',level=2,name='Region 14',parent=city,selectable=False)
        subcity=Area.objects.create(pk='yeka',country_code='ET',level=3,name='Yeka',parent=grouping,selection_parent=city,division_name='Subcity')
        result=self.client.get(reverse('weather:areas'),{'parent':city.pk,'centers':'0'}).json()
        self.assertEqual([r['id'] for r in result['options']],[subcity.pk])
        self.assertEqual([a.pk for a in subcity.ancestors()],[et.pk,city.pk,subcity.pk])

    def test_repeated_ward_names_use_exact_official_constituency(self):
        second=Area.objects.create(pk='second-constituency',name='Second constituency',country_code='KE',level=2,parent=self.county)
        one=Area.objects.create(pk='first-ward',name='Port Reitz',country_code='KE',level=3,division_name='Ward',parent=self.constituency)
        two=Area.objects.create(pk='second-ward',name='Port-Reitz',country_code='KE',level=3,division_name='Ward',parent=second)
        integrate([self.record()]);one.refresh_from_db();two.refresh_from_db()
        self.assertEqual(one.source_metadata['official_id'],'iebc:KE:ward:0001')
        self.assertNotIn('official_id',two.source_metadata)

    def test_cross_county_town_uses_common_ancestor_without_inventing_one_county(self):
        town=Area.objects.create(pk='cross-county-town',name='Cross-county fixture town',country_code='KE',level=2,
            parent=self.root,division_name='Locality',hierarchy_kind='settlement_census',
            source_metadata={'cross_county':True,'county_label':'County A/County B'})
        payload=self.client.get(reverse('weather:areas'),{'parent':self.root.pk,'centers':'0'}).json()
        result=next(a for a in payload['options'] if a['id']==town.pk)
        self.assertIn('County A/County B',result['display_name'])
        self.assertEqual([a.pk for a in town.ancestors()],[self.root.pk,town.pk])

    def test_gazette_parser_accepts_shifted_woreda_number_column(self):
        from scripts.maintenance.prepare_nationwide_geography import parse_addis
        class Page:
            def extract_text(self,visitor_text):
                for x,y,text in [(326,580,'Arada'),(363,580,'1'),(326,550,'Arada'),(369,550,'2'),(437,580,'99')]:
                    visitor_text(text,None,[0,0,0,0,x,y],None,10)
        class Empty:
            def extract_text(self,visitor_text):return ''
        reader=type('Reader',(),{'pages':[Empty() for _ in range(16)]})()
        reader.pages[10]=Page()
        self.assertEqual([r['number'] for r in parse_addis(reader)],[1,2])

    def test_quarantined_ids_are_not_new_choices_but_existing_farms_remain_editable(self):
        area=Area.objects.create(pk='ambiguous',name='Uncertain fixture',country_code='KE',level=3,parent=self.constituency,selectable=False)
        owner=User.objects.create_user(email='retained-fixture@example.invalid',password=None)
        data={'name':'Retained farm','country':'KE','area_id':area.pk}
        new=FarmForm(data,instance=Farm(farmer=owner))
        self.assertFalse(new.is_valid());self.assertIn('area_id',new.errors)
        existing=Farm.objects.create(farmer=owner,name='Existing',country='KE',admin_area=area,location='Original recorded location')
        edit=FarmForm(data,instance=existing)
        self.assertTrue(edit.is_valid(),edit.errors)

    def test_spacing_variations_search_only_the_selected_parent(self):
        target=Area.objects.create(pk='spacing',country_code='KE',level=2,name='South West fixture',parent=self.county)
        Area.objects.create(pk='other-spacing',country_code='KE',level=2,name='Southwest fixture',parent=self.constituency)
        response=self.client.get(reverse('weather:areas'),{'parent':self.county.pk,'q':'Southwest','centers':'0'}).json()
        self.assertEqual([row['id'] for row in response['options']],[target.pk])

    def test_retired_sidama_capital_codes_use_only_a_published_verified_ancestor(self):
        from scripts.maintenance.prepare_nationwide_geography import verified_source_parent
        published={'adm3_pcode':'ET160031','adm2_pcode':'ET1600','adm1_pcode':'ET16'}
        self.assertEqual(verified_source_parent(published,{'hdx:ET:ET16'}),1)
        self.assertEqual(published['adm3_pcode'],'ET160031')
        self.assertIsNone(verified_source_parent(published,{'hdx:ET:ET03'}))
