"""Owned text corrections cannot alter inference or unrelated records."""
import copy
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.core.management.base import CommandError
from django.db.models.query import QuerySet
from django.test import SimpleTestCase, TransactionTestCase

from crops.models import Farm
from diagnoses.models import DiagnosisCase
from users.demo import DemoSetup, write_json
from . import test_demo as fixtures


class DemoCorrectionTests(TransactionTestCase):
    setUp = fixtures.DemoSetupTests.setUp
    run_setup = fixtures.DemoSetupTests.run_setup

    def test_renaming_preserves_predictions_relationships_and_original_text(self):
        demo = self.run_setup()
        before = list(DiagnosisCase.objects.order_by('pk').values())
        old_name = demo.lookup('farm-0').name
        config = json.loads(self.config.read_text())
        config['content_updates'] = {'farm-0':{'name':'Amhara Harvest Farm'},
                                     'crop-0':{'name':'Amhara Tomato Plot','notes':''}}
        self.config.write_text(json.dumps(config))
        updated = DemoSetup(self.config)
        updated.apply()
        self.assertEqual(updated.lookup('farm-0').name,'Amhara Harvest Farm')
        self.assertEqual(updated.ledger['content_corrections']['farm-0']['original']['name'],old_name)
        self.assertEqual(list(DiagnosisCase.objects.order_by('pk').values()),before)
        DemoSetup(self.config).apply()
        self.assertEqual(self.prediction.call_count,12)
        # A stopped process between SQL commit and ledger update can recover only
        # this recorded, approved name; arbitrary renames remain protected.
        updated.ledger['records']['farm-0']['signature']['name'] = old_name
        updated.save_ledger()
        self.assertEqual(DemoSetup(self.config).lookup('farm-0').name,'Amhara Harvest Farm')
        recovered = DemoSetup(self.config)
        recovered.apply()
        self.assertEqual(recovered.ledger['records']['farm-0']['signature']['name'],'Amhara Harvest Farm')
        Farm.objects.filter(pk=updated.lookup('farm-0').pk).update(name='Unapproved edit')
        with self.assertRaises(CommandError):DemoSetup(self.config).lookup('farm-0')

    def test_protected_fields_and_unowned_rows_are_refused_before_updates(self):
        demo = self.run_setup()
        name = demo.lookup('farm-0').name
        genuine = Farm.objects.create(farmer=demo.lookup('account-0'),name='Manual farm')
        for invalid in ({'case-tomato-1':{'model_confidence':'0.9'}},
                        {'unowned-farm':{'name':'Replacement'}}):
            demo.config['content_updates'] = {'farm-0':{'name':'Approved name'},**invalid}
            with self.assertRaises(CommandError):demo.reconcile_content()
            self.assertEqual(Farm.objects.get(pk=demo.lookup('farm-0').pk).name,name)
            genuine.refresh_from_db()
            self.assertEqual(genuine.name,'Manual farm')

    def test_text_changes_roll_back_together_on_database_failure(self):
        demo = self.run_setup()
        original = demo.lookup('farm-0').name
        demo.config['content_updates'] = {'farm-0':{'name':'Harvest Farm'},'crop-0':{'name':'Tomato Plot'}}
        update = QuerySet.update
        def fail_crop(query,**fields):
            if query.model._meta.label=='crops.Crop':raise RuntimeError('simulated insert failure')
            return update(query,**fields)
        with patch.object(QuerySet,'update',fail_crop),self.assertRaises(RuntimeError):
            demo.reconcile_content()
        self.assertEqual(demo.lookup('farm-0').name,original)

    def test_six_more_samples_use_pipeline_and_keep_every_output(self):
        demo = self.run_setup()
        before = copy.deepcopy(list(DiagnosisCase.objects.order_by('pk').values()))
        manifest = self.root/'images.json'
        rows = json.loads(manifest.read_text())
        for crop in ('tomato','potato','maize'):
            template = next(row for row in rows if row['crop']==crop)
            for index in (5,6):rows.append({**template,'key':f'{crop}-{index}'})
        manifest.write_text(json.dumps(rows))
        result = DemoSetup(self.config).apply()
        self.assertEqual(len(result['predictions']),18)
        self.assertEqual(self.prediction.call_count,18)
        self.assertEqual(list(DiagnosisCase.objects.filter(pk__in=[row['id'] for row in before]).order_by('pk').values()),before)
        for farmer in range(3):
            self.assertEqual(DiagnosisCase.objects.filter(farmer=demo.lookup('account-'+str(farmer))).count(),6)
        DemoSetup(self.config).apply()
        self.assertEqual(self.prediction.call_count,18)
        current = DemoSetup(self.config)
        current.cleanup(current.ledger['owner'])
        self.assertEqual(DiagnosisCase.objects.count(),0)
        self.assertTrue((self.root/'fixture.png').exists())

    def test_chat_uses_current_name_only_for_the_same_recorded_farm(self):
        from advisory.chat_context import build_chat_context
        demo = self.run_setup()
        case = demo.lookup('case-tomato-1')
        snapshot = copy.deepcopy(case.growing_location_snapshot)
        demo.config['content_updates'] = {'farm-0':{'name':'Amhara Harvest Farm'}}
        demo.reconcile_content()
        case.refresh_from_db()
        for language in ('en','sw','am'):
            context = build_chat_context(case.farmer,case,language)
            self.assertEqual(context['registered_crop']['farm']['name'],'Amhara Harvest Farm')
            self.assertEqual(context['case_location'],snapshot['name'])
            self.assertEqual(context['predicted_class'],case.predicted_class)
        self.assertEqual(case.growing_location_snapshot,snapshot)
        case.growing_location_snapshot = {**snapshot,'farm':{**snapshot['farm'],'id':'different-farm'}}
        context = build_chat_context(case.farmer,case,'en')
        self.assertEqual(context['registered_crop']['farm']['name'],snapshot['farm']['name'])


class DemoLedgerWriteTests(SimpleTestCase):
    def test_transient_file_lock_is_retried_and_permanent_failure_preserves_old_file(self):
        import os
        replace = os.replace
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/'ownership.json'
            write_json(target,{'old':True})
            def transient(source,destination):
                if transient.first:
                    transient.first = False
                    raise PermissionError('simulated Windows lock')
                return replace(source,destination)
            transient.first = True
            with patch('users.demo.os.replace',side_effect=transient) as operation,patch('users.demo.time.sleep'):
                write_json(target,{'new':True})
                self.assertEqual(operation.call_count,2)
            self.assertEqual(json.loads(target.read_text()),{'new':True})
            with patch('users.demo.os.replace',side_effect=PermissionError) as operation,patch('users.demo.time.sleep'),self.assertRaises(PermissionError):
                write_json(target,{'not_saved':True})
            self.assertEqual(operation.call_count,6)
            self.assertEqual(json.loads(target.read_text()),{'new':True})
