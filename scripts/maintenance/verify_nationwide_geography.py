"""Audit the installed nationwide catalogue; optionally test saved farms in a separate test DB."""
import argparse
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')


def audit(manifest):
    from django.test import RequestFactory
    from weather.geography_views import areas
    from weather.models import AdministrativeArea
    from django.db import transaction
    from django.db import connection
    with transaction.atomic():
        with connection.cursor() as cursor:cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        rows=list(AdministrativeArea.objects.filter(country_code__in=['ET','KE']).values(
            'id','parent_id','selection_parent_id','country_code','level','name','division_name','hierarchy_kind','active','selectable','source_metadata'))
        by_id={row['id']:row for row in rows}
        official={row['source_metadata'].get('official_id'):row for row in rows}
        missing=[r['id'] for r in manifest['records'] if r['id'] not in official]
        expected=defaultdict(set);parent_errors=[]
        for row in rows:
            parent_id=row['selection_parent_id'] or row['parent_id']
            if row['active'] and row['selectable'] and parent_id:
                expected[parent_id].add(row['id'])
            if parent_id and (parent_id not in by_id or by_id[parent_id]['country_code']!=row['country_code']):
                parent_errors.append(row['id'])
        factory=RequestFactory();api_errors=[];pages=0
        for index,(parent,ids) in enumerate(sorted(expected.items()),1):
            if not by_id[parent]['active']:continue
            seen=[];page=1
            while page:
                response=areas(factory.get('/weather/areas/',{'parent':parent,'page':page,'centers':'0'}))
                if response.status_code!=200:
                    api_errors.append({'parent':parent,'status':response.status_code});break
                payload=json.loads(response.content);seen.extend(a['id'] for a in payload['options']);pages+=1
                page=payload['next_page']
            if set(seen)!=ids or len(seen)!=len(set(seen)):
                api_errors.append({'parent':parent,'expected':len(ids),'returned':len(seen)})
            if index%1000==0:print('Verified child lists:',index,flush=True)
        top=[]
        for node in sorted((r for r in rows if r['active'] and r['level']==1),key=lambda row:(row['country_code'],row['name'])):
            subtree=[];queue=[node['id']];visited=set()
            while queue:
                current=queue.pop()
                if current in visited:raise ValueError('Cyclic selection ancestry.')
                visited.add(current)
                for child in expected.get(current,[]):subtree.append(by_id[child]);queue.append(child)
            top.append({'id':node['id'],'name':node['name'],'country':node['country_code'],'division':node['division_name'],
                'children':len(expected.get(node['id'],[])),'descendants':dict(sorted(Counter(r['division_name'] for r in subtree).items()))})
        levels=Counter((r['country_code'],r['level'],r['division_name']) for r in rows if r['active'] and r['selectable'])
        return {'missing_source_ids':missing,'parent_errors':parent_errors,'api_errors':api_errors,
            'parent_lists_checked':len(expected),'api_pages_checked':pages,'top_level_areas':top,
            'selectable_counts':{' | '.join(map(str,key)):value for key,value in sorted(levels.items())},
            'manifest_coverage':manifest['coverage']}


def run_round_trips(manifest_path):
    """All 12 states, both city administrations, reference area and 47 counties.

    Use the actual integrated catalogue as a data fixture in an isolated database;
    no synthetic replacement of national records and no production farm writes.
    """
    from django.conf import settings
    from django.test import TestCase
    from django.test.utils import get_runner
    from django.urls import reverse
    from django.utils.translation import override
    from weather.models import AdministrativeArea as Area
    from weather.nationwide import integrate
    from crops.models import Farm
    from crops.forms import FarmForm
    from users.models import User
    payload=json.loads(manifest_path.read_text(encoding='utf-8'))
    class NationalFarmRoundTrips(TestCase):
        @classmethod
        def setUpTestData(cls):
            for code,name in [('ET','Ethiopia'),('KE','Kenya')]:
                Area.objects.create(pk='iso3166:'+code,country_code=code,level=0,name=name)
            integrate(payload['records'])
            cls.owner=User.objects.create_user(email='nationwide-roundtrip@example.invalid',password=None)
            cls.tops=list(Area.objects.filter(level=1,active=True).order_by('country_code','id'))

        def test_all_states_cities_and_counties_save_and_remain_in_my_farms(self):
            self.assertEqual(len([a for a in self.tops if a.country_code=='ET' and a.division_name=='Region']),12)
            self.assertEqual(len([a for a in self.tops if a.country_code=='ET' and a.division_name=='City administration']),2)
            self.assertEqual(len([a for a in self.tops if a.country_code=='KE']),47)
            self.client.force_login(self.owner)
            for language in ('en','sw','am'):
                self.client.cookies[settings.LANGUAGE_COOKIE_NAME]=language
                self.client.defaults['HTTP_ACCEPT_LANGUAGE']=language
                with override(language):
                    for area in self.tops:
                        with self.subTest(language=language,area=area.pk):
                            name='National '+area.pk+' '+language
                            response=self.client.post(reverse('farm-add'),{'name':name,'country':area.country_code,'area_id':area.pk})
                            self.assertEqual(response.status_code,302)
                            farm=Farm.objects.get(farmer=self.owner,name=name)
                            self.assertEqual(farm.admin_area_id,area.pk);self.assertIsNone(farm.latitude)
                            self.assertIn(area.name,farm.location)
                    listing=self.client.get(reverse('farm-list'))
                    self.assertEqual(listing.status_code,200)
                    self.assertEqual(listing.wsgi_request.LANGUAGE_CODE,language)
                    # My Farms is not paginated; every saved top-level location remains visible.
                    for area in self.tops:self.assertContains(listing,'National '+area.pk+' '+language)

        def test_all_eleven_subcities_and_every_published_woreda_save(self):
            subcities=list(Area.objects.filter(country_code='ET',division_name='Subcity'))
            self.assertEqual(len(subcities),11)
            count=0
            for subcity in subcities:
                for area in Area.objects.filter(parent=subcity,division_name='Woreda'):
                    form=FarmForm({'name':'Woreda farm '+area.pk,'country':'ET','area_id':area.pk},instance=Farm(farmer=self.owner))
                    self.assertTrue(form.is_valid(),form.errors)
                    farm=form.save();farm.refresh_from_db()
                    self.assertEqual(farm.admin_area_id,area.pk);self.assertIn(subcity.name,farm.location)
                    self.assertNotIn('Region 14',farm.location);count+=1
            self.assertEqual(count,120)

        def test_every_official_electoral_ward_saves_its_constituency_and_county(self):
            wards=Area.objects.filter(country_code='KE',division_name='Ward')
            self.assertEqual(wards.count(),1450)
            for ward in wards.iterator():
                form=FarmForm({'name':'Ward farm '+ward.pk,'country':'KE','area_id':ward.pk},instance=Farm(farmer=self.owner))
                self.assertTrue(form.is_valid(),form.errors)
                farm=form.save();farm.refresh_from_db()
                self.assertEqual(farm.admin_area_id,ward.pk)
                ancestry=ward.ancestors()
                self.assertEqual(ancestry[-2].division_name,'Constituency')
                self.assertIn(ancestry[1].name,farm.location)

        def test_every_published_town_saves_without_arbitrary_cross_county_assignment(self):
            towns=Area.objects.filter(country_code='KE',hierarchy_kind='settlement_census')
            self.assertEqual(towns.count(),307)
            for town in towns:
                form=FarmForm({'name':'Town farm '+town.pk,'country':'KE','area_id':town.pk},instance=Farm(farmer=self.owner))
                self.assertTrue(form.is_valid(),form.errors)
                farm=form.save();farm.refresh_from_db();self.assertIn(town.name,farm.location)
                if town.source_metadata.get('cross_county'):
                    self.assertEqual(farm.region,'')
                    self.assertEqual(town.parent_id,'iso3166:KE')

        def test_every_administrative_subcounty_and_deep_location_path_save(self):
            units=Area.objects.filter(country_code='KE',division_name='Subcounty')
            self.assertEqual(units.count(),334)
            for area in units:
                form=FarmForm({'name':'Subcounty farm '+area.pk,'country':'KE','area_id':area.pk},instance=Farm(farmer=self.owner))
                self.assertTrue(form.is_valid(),form.errors)
                farm=form.save();farm.refresh_from_db();self.assertEqual(farm.admin_area_id,area.pk)
            for county in Area.objects.filter(country_code='KE',division_name='County'):
                leaf=Area.objects.filter(country_code='KE',level=5,selectable=True,source_metadata__county_code=county.pk[-3:]).first()
                self.assertIsNotNone(leaf)
                form=FarmForm({'name':'Deep path '+county.pk,'country':'KE','area_id':leaf.pk},instance=Farm(farmer=self.owner))
                self.assertTrue(form.is_valid(),form.errors)
                farm=form.save()
                for node in leaf.ancestors()[1:]:self.assertIn(node.name,farm.location)

    settings.DATABASES['default']['TEST']['NAME']='test_farmsra_nationwide_roundtrips'
    settings.PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
    with tempfile.TemporaryDirectory(prefix='farmsra-national-media-') as directory:
        settings.MEDIA_ROOT=Path(directory)
        runner=get_runner(settings)(verbosity=1,interactive=False)
        # Use Django's normal DB setup/teardown with the runtime test class.
        import unittest
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(NationalFarmRoundTrips)
        runner.setup_test_environment()
        old=runner.setup_databases(aliases={'default'})
        try:result=runner.run_suite(suite)
        finally:
            runner.teardown_databases(old)
            runner.teardown_test_environment()
        return {'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--round-trips',action='store_true')
    args=parser.parse_args()
    import django
    django.setup()
    result=audit(json.loads(args.manifest.read_text(encoding='utf-8')))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({key:value for key,value in result.items() if key not in ('top_level_areas','selectable_counts','manifest_coverage')}))
    if result['missing_source_ids'] or result['parent_errors'] or result['api_errors']:return 1
    if args.round_trips:
        result['round_trips']=run_round_trips(args.manifest)
        args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'round_trips':result['round_trips']}))
        return bool(result['round_trips']['failures'] or result['round_trips']['errors'])
    return 0


if __name__=='__main__':raise SystemExit(main())
