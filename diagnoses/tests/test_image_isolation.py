import hashlib
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import numpy as np
from PIL import Image
from django.test import SimpleTestCase, TestCase, override_settings
from diagnoses.inference import predict, artifact_paths, load_artifacts


class ImageIsolationTests(SimpleTestCase):
    @patch('diagnoses.inference.load_artifacts')
    def test_actual_image_bytes_are_independently_run_and_fingerprinted(self, load):
        with tempfile.TemporaryDirectory() as directory:
            red, blue=Path(directory)/'red.png',Path(directory)/'blue.png'
            Image.new('RGB',(8,8),'red').save(red); Image.new('RGB',(8,8),'blue').save(blue)
            model=Mock(return_value=np.array([[.8,.2]],dtype=np.float32))
            load.return_value=model,['same-class','other-class'],'model.keras'
            first,second=predict('tomato',red),predict('tomato',blue)
            self.assertEqual(model.call_count,2)
            self.assertFalse(np.array_equal(model.call_args_list[0].args[0],model.call_args_list[1].args[0]))
            self.assertEqual(first.class_name,second.class_name)  # Equal predictions are valid.
            self.assertNotEqual(first.image_sha256,second.image_sha256)
            self.assertEqual(first.image_sha256,hashlib.sha256(red.read_bytes()).hexdigest())

    def test_same_final_export_in_models_subdirectory_is_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            final=Path(directory)/'potato/models/potato_mobilenetv2_final.keras'
            final.parent.mkdir(parents=True); final.write_bytes(b'path-test-only')
            with override_settings(MODEL_ARTIFACTS_DIR=Path(directory)):
                self.assertEqual(artifact_paths('potato')[0],final)

    def test_nested_final_export_uses_the_root_metadata_and_labels(self):
        import json
        import sys
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)/'potato'; (folder/'models').mkdir(parents=True)
            (folder/'models/potato_mobilenetv2_final.keras').write_bytes(b'path-test-only')
            labels=['A','B','C']
            (folder/'potato_classes.json').write_text(json.dumps(labels))
            (folder/'potato_model_metadata.json').write_text(json.dumps({'crop':'potato','image_size':[224,224],
                                'number_of_classes':3,'class_names':labels}))
            model=Mock(); model.input_shape=(None,224,224,3); model.output_shape=(None,3)
            keras=Mock(); keras.models.load_model.return_value=model
            load_artifacts.cache_clear()
            try:
                with override_settings(MODEL_ARTIFACTS_DIR=Path(directory)), patch.dict(sys.modules,{'keras':keras}):
                    self.assertEqual(load_artifacts('potato')[1],labels)
            finally:
                load_artifacts.cache_clear()


class ImageCaseAssociationTests(TestCase):
    @patch('advisory.workflow.enqueue_for_case', return_value=None)
    @patch('weather.services.capture_automatic_case_weather')
    @patch('diagnoses.inference.load_artifacts')
    def test_two_uploads_with_same_filename_keep_their_own_inference_hashes(self, load, capture, enqueue):
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.urls import reverse
        from users.models import User
        from diagnoses.models import DiagnosisCase
        farmer=User.objects.create_user(email='actual-case-images@test.com',password='test')
        self.client.force_login(farmer)
        model=Mock(return_value=np.array([[.9,.1]],dtype=np.float32))
        load.return_value=model,['Tomato_Early_blight','Tomato_healthy'],'test-model.keras'
        with tempfile.TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            cases=[]
            for color in ('red','blue'):
                buffer=BytesIO(); Image.new('RGB',(12,12),color).save(buffer,'PNG')
                content=buffer.getvalue()
                case=DiagnosisCase.objects.create(farmer=farmer,crop='tomato',image=SimpleUploadedFile('leaf.png',content,content_type='image/png'))
                response=self.client.post(reverse('case-process',args=[case.pk]))
                self.assertEqual(response.status_code,302)
                case.refresh_from_db()
                self.assertEqual(case.status,'completed')
                self.assertEqual(case.inference_image_sha256,hashlib.sha256(content).hexdigest())
                cases.append(case)
            self.assertNotEqual(cases[0].image.name,cases[1].image.name)
            self.assertNotEqual(cases[0].inference_image_sha256,cases[1].inference_image_sha256)
            self.assertEqual(model.call_count,2)
            self.client.post(reverse('case-process',args=[cases[1].pk]))
            self.assertEqual(model.call_count,2)  # Completed-case idempotency remains intact.
