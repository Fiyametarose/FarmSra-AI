import io
import json
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.core.management import call_command, CommandError
from django.test import TestCase
from weather.models import AdministrativeArea
from weather.tests.test_farm_registration import rectangle


class OchaImportTests(TestCase):
    def setUp(self):
        self.root=AdministrativeArea.objects.create(pk='iso3166:ET',level=0,country_code='ET',name='Ethiopia')

    def files(self,directory,license_id='cc-by-igo',wrong_parent=False):
        data={'result':{'license_id':license_id,'license_title':'CC BY-IGO'}}
        Path(directory,'hdx-eth.json').write_text(json.dumps(data),encoding='utf-8')
        with zipfile.ZipFile(Path(directory,'ocha-eth.zip'),'w') as archive:
            for level,name,code,parent in [(0,'Ethiopia','ET',None),(1,'Region','ET01','ET'),(2,'Zone','ET0101','ET99' if wrong_parent else 'ET01'),(3,'Woreda','ET010101','ET0101')]:
                props={f'adm{level}_name':name,f'adm{level}_pcode':code,'adm0_pcode':'ET','valid_on':'2025-01-01','version':'v04'}
                if level:props[f'adm{level-1}_pcode']=parent
                archive.writestr(f'eth_admin{level}.geojson',json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':props,'geometry':rectangle(36,10,40,13)}]}))

    def test_source_parent_codes_stable_ids_and_retired_references(self):
        old=AdministrativeArea.objects.create(pk='old:region',country_code='ET',level=1,name='Old',parent=self.root)
        with TemporaryDirectory() as directory:
            self.files(directory)
            for _ in range(2):call_command('import_ocha_geography',countries=['ET'],local_dir=directory,stdout=io.StringIO())
        woreda=AdministrativeArea.objects.get(pk='hdx:ET:ET010101')
        self.assertEqual(woreda.parent_id,'hdx:ET:ET0101')
        self.assertEqual(woreda.source_year,'2025')
        self.assertEqual(woreda.license,'CC BY-IGO')
        self.assertFalse(AdministrativeArea.objects.filter(pk=old.pk).get().active)
        self.assertEqual(AdministrativeArea.objects.filter(country_code='ET',level=3).count(),1)
        self.assertFalse(AdministrativeArea.objects.filter(level=4).exists())
        call_command('validate_geography',countries=['ET'],stdout=io.StringIO())
        woreda.refresh_from_db();self.assertTrue(woreda.active)

    def test_unreviewed_license_rejected_without_writes(self):
        with TemporaryDirectory() as directory:
            self.files(directory,license_id='unknown')
            with self.assertRaises(CommandError):call_command('import_ocha_geography',countries=['ET'],local_dir=directory,stdout=io.StringIO())
        self.assertEqual(AdministrativeArea.objects.count(),1)

    def test_missing_pcode_parent_rolls_back_country_transaction(self):
        with TemporaryDirectory() as directory:
            self.files(directory,wrong_parent=True)
            with self.assertRaises(AdministrativeArea.DoesNotExist):call_command('import_ocha_geography',countries=['ET'],local_dir=directory,stdout=io.StringIO())
        self.assertEqual(AdministrativeArea.objects.count(),1)
