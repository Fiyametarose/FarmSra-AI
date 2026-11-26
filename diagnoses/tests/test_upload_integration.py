import tempfile

from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from diagnoses.models import DiagnosisCase
from crops.models import Crop
from users.models import User

from diagnoses.tests.fixtures import image_upload

class DiagnosisUploadIntegrationTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory(dir=settings.BASE_DIR)
        self.addCleanup(self.media_directory.cleanup)
        media_override = self.settings(MEDIA_ROOT=self.media_directory.name)
        media_override.enable()
        self.addCleanup(media_override.disable)
        self.farmer1 = User.objects.create_user(
            "f1@test.com", "pwd", role=User.Role.FARMER, town="Profile Town", country="KE"
        )
        self.farmer2 = User.objects.create_user("f2@test.com", "pwd", role=User.Role.FARMER)

        self.tomato1 = Crop.objects.create(
            farmer=self.farmer1, name="T1", species="tomato", location="Crop Plot"
        )
        self.maize1 = Crop.objects.create(farmer=self.farmer1, name="M1", species="maize")
        self.tomato2 = Crop.objects.create(farmer=self.farmer2, name="T2", species="tomato")
        self.client.login(email="f1@test.com", password="pwd")
        self.url = reverse("case-upload", kwargs={"crop": "tomato"})

    def test_upload_with_own_matching_crop(self):
        response = self.client.post(self.url, {
            "image": image_upload(),
            "location": "Farm",
            "registered_crop": self.tomato1.id
        })
        self.assertEqual(response.status_code, 302)
        case = DiagnosisCase.objects.get()
        self.assertEqual(case.registered_crop, self.tomato1)

    def test_upload_with_other_farmer_crop_rejected(self):
        response = self.client.post(self.url, {
            "image": image_upload(),
            "location": "Farm",
            "registered_crop": self.tomato2.id
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select a valid choice. That choice is not one of the available choices.")
        self.assertEqual(DiagnosisCase.objects.count(), 0)

    def test_upload_with_different_species_rejected(self):
        response = self.client.post(self.url, {
            "image": image_upload(),
            "location": "Farm",
            "registered_crop": self.maize1.id
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select a valid choice. That choice is not one of the available choices.")
        self.assertEqual(DiagnosisCase.objects.count(), 0)

    def test_upload_without_registered_crop_supported(self):
        response = self.client.post(self.url, {
            "image": image_upload(),
            "location": "Farm",
            "registered_crop": ""
        })
        self.assertEqual(response.status_code, 302)
        case = DiagnosisCase.objects.get()
        self.assertIsNone(case.registered_crop)

    def test_posted_location_cannot_override_the_selected_crop_location(self):
        self.client.post(self.url, {
            "image": image_upload(),
            "location": "Field Override",
            "registered_crop": self.tomato1.id,
        })
        self.assertEqual(DiagnosisCase.objects.get().location, "Crop Plot")

    def test_crop_location_precedes_profile_fallback(self):
        self.client.post(self.url, {
            "image": image_upload(),
            "location": "",
            "registered_crop": self.tomato1.id,
        })
        self.assertEqual(DiagnosisCase.objects.get().location, "Crop Plot")

    def test_quick_diagnosis_does_not_inherit_profile_location(self):
        self.client.post(self.url, {
            "image": image_upload(),
            "location": "",
            "registered_crop": "",
        })
        self.assertEqual(DiagnosisCase.objects.get().location, "")

    def test_device_location_and_free_text_location_are_not_offered(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, 'id="use-device-location"')
        self.assertNotContains(response, 'name="location"')
        self.assertNotContains(response, "getCurrentPosition(")

    def test_posted_device_location_is_ignored_for_new_quick_diagnoses(self):
        self.client.post(self.url, {
            "image": image_upload(),
            "location": "0.5, 35.2",
            "location_source": "browser_geolocation",
            "registered_crop": "",
        })
        case = DiagnosisCase.objects.get()
        self.assertEqual(
            case.location_source,
            "",
        )
        self.assertEqual(case.location, "")
