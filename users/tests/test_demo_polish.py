"""Local demo polish uses normal consent, assignment and messaging workflows."""
import json

from django.test import TransactionTestCase, override_settings
from expert_reviews.models import ExpertMessage, ExpertReferral, ExpertReview
from users.demo import DemoSetup
from . import test_demo_profiles as fixtures


class DemoPolishTests(TransactionTestCase):
    setUp = fixtures.DemoProfileTests.setUp
    run_setup = fixtures.DemoProfileTests.run_setup
    configure = fixtures.DemoProfileTests.configure

    def test_consultations_preserve_history_and_are_idempotent(self):
        self.configure()
        config = json.loads(self.config.read_text())
        config['consultation_examples'] = [
            {'case':key,'expert':expert,'farmer':'What observations should I record?',
             'expert_reply':'Record symptom distribution and obtain a field assessment before treatment.',
             'evidence':[{'source':'synthetic isolated test evidence'}],
             'complete':key in ('tomato-3','maize-3'),
             'findings':'The photograph alone is inconclusive.',
             'next_steps':'Inspect the crop in the field.'}
            for key,expert in [('tomato-2',3),('tomato-3',3),('potato-3',4),
                               ('potato-4',4),('maize-2',5),('maize-3',5)]]
        self.config.write_text(json.dumps(config))
        old = dict(ExpertMessage.objects.values_list('pk','body'))
        demo = DemoSetup(self.config)
        demo.apply()
        self.assertEqual(ExpertReferral.objects.count(),6)
        self.assertEqual(ExpertReview.objects.count(),3)
        self.assertEqual(ExpertMessage.objects.count(),16)
        self.assertEqual(dict(ExpertMessage.objects.filter(pk__in=old).values_list('pk','body')),old)
        pending = demo.lookup('referral-maize-2')
        self.assertEqual(pending.assigned_expert_id,demo.lookup('account-5').pk)
        self.assertIsNotNone(pending.assigned_at)
        for index in (3,4,5):
            refs = ExpertReferral.objects.filter(assigned_expert=demo.lookup('account-'+str(index)))
            self.assertEqual(sorted(refs.values_list('state',flat=True)),['assigned','reviewed'])
            self.assertTrue(all(ref.consent_granted_at for ref in refs))
        DemoSetup(self.config).apply()
        self.assertEqual(ExpertMessage.objects.count(),16)
        self.assertEqual(self.prediction.call_count,12)

    def test_clean_badge_requires_explicit_loopback_configuration(self):
        self.configure()
        demo = DemoSetup(self.config)
        demo.apply_profiles()
        profile = demo.lookup('profile-3')
        with override_settings(DEBUG=True,LOCAL_DEMO_PRESENTATION=True,
                               ALLOWED_HOSTS=['127.0.0.1'],APP_BASE_URL='http://127.0.0.1:9000'):
            self.assertEqual(str(profile.get_verification_status_display()),'Verified')
            self.assertIn('not independent',str(profile.verification_scope))
            for overrides in ({'DEBUG':False},{'LOCAL_DEMO_PRESENTATION':False},
                              {'ALLOWED_HOSTS':['example.org']},{'APP_BASE_URL':'https://example.org'}):
                with override_settings(**overrides):
                    self.assertIn('simulated',str(profile.get_verification_status_display()))
