"""Offline demo translations preserve canonical messages and fail closed."""
import copy
import json

from django.core.management.base import CommandError
from django.test import TransactionTestCase, override_settings
from django.template import Template, Context

from expert_reviews.content import message_display,record_display
from expert_reviews.models import ExpertMessage
from users.demo import DemoSetup
from . import test_demo as fixtures


class DemoMessageTranslationTests(TransactionTestCase):
    setUp = fixtures.DemoSetupTests.setUp
    run_setup = fixtures.DemoSetupTests.run_setup

    def prepare(self):
        demo = self.run_setup()
        config = json.loads(self.config.read_text())
        config['message_translations'] = {
            key:{'en':demo.lookup(key).body,'sw':'Maelezo ya dalili yaliyohifadhiwa.','am':'የተመዘገቡ የምልክት ዝርዝሮች።'}
            for key,e in demo.ledger['records'].items() if e['model']=='expert_reviews.ExpertMessage'}
        self.config.write_text(json.dumps(config))
        self.enterContext(override_settings(DEBUG=True,LOCAL_DEMO_PRESENTATION=True,
            LOCAL_DEMO_TRANSLATIONS_FILE=str(self.root/'message-translations.json'),
            ALLOWED_HOSTS=['127.0.0.1'],APP_BASE_URL='http://127.0.0.1:9000'))
        return DemoSetup(self.config)

    def test_export_and_display_preserve_every_canonical_field_and_rerun(self):
        demo = self.prepare()
        before = copy.deepcopy(list(ExpertMessage.objects.order_by('pk').values()))
        demo.apply()
        path = self.root/'message-translations.json'
        content = path.read_bytes()
        for message in ExpertMessage.objects.all():
            self.assertEqual(message_display(message,'en')['text'],message.body)
            self.assertEqual(message_display(message,'sw')['text'],'Maelezo ya dalili yaliyohifadhiwa.')
            self.assertEqual(message_display(message,'am')['text'],'የተመዘገቡ የምልክት ዝርዝሮች።')
            self.assertTrue(message_display(message,'am')['translated'])
        DemoSetup(self.config).apply()
        self.assertEqual(path.read_bytes(),content)
        self.assertEqual(list(ExpertMessage.objects.order_by('pk').values()),before)
        demo.cleanup(demo.ledger['owner'])
        self.assertEqual(json.loads(path.read_text())['messages'],{})

    def test_modified_genuine_or_public_messages_fall_back_to_original(self):
        demo = self.prepare();demo.apply()
        message = ExpertMessage.objects.first()
        body = message.body
        message.body='A new genuine message, not translated automatically.'
        self.assertEqual(message_display(message,'am')['text'],message.body)
        message.body=body
        message.sender_id+=1000
        self.assertEqual(message_display(message,'am')['text'],body)
        message.refresh_from_db()
        for values in ({'DEBUG':False},{'LOCAL_DEMO_PRESENTATION':False},
                       {'ALLOWED_HOSTS':['public.example']},{'APP_BASE_URL':'https://public.example'},
                       {'LOCAL_DEMO_TRANSLATIONS_FILE':str(self.root/'missing.json')}):
            with override_settings(**values):self.assertEqual(message_display(message,'am')['text'],body)

    def test_incomplete_unowned_or_stale_translation_exports_are_rejected(self):
        demo = self.prepare()
        rows=copy.deepcopy(demo.config['message_translations'])
        key=next(iter(rows))
        for invalid in ({key:{**rows[key],'en':'not canonical'}},
                        {'unowned-key':rows[key]}, {key:rows[key]}):
            demo.config['message_translations']=invalid
            with self.assertRaises(CommandError):demo.write_message_translations()
        self.assertFalse((self.root/'message-translations.json').exists())

    def test_display_template_escapes_content_and_marks_translation(self):
        demo=self.prepare();demo.apply()
        message=ExpertMessage.objects.first()
        message.body='<script>untrusted()</script>'
        template=Template('{% load consultation_content %}{% consultation_message item as displayed %}{{ displayed.text|linebreaksbr }}')
        output=template.render(Context({'item':message}))
        self.assertNotIn('<script>',output)
        self.assertIn('&lt;script&gt;',output)

    def test_cleanup_preserves_unowned_chat_questions(self):
        from advisory.models import AIChatSession,AIChatMessage
        demo=self.prepare();demo.apply()
        case=demo.lookup('case-tomato-1')
        session=AIChatSession.objects.create(farmer=case.farmer,case=case)
        message=AIChatMessage.objects.create(session=session,role='farmer',kind='question',content='A genuine question',language='en')
        with self.assertRaises(CommandError):demo.cleanup(demo.ledger['owner'])
        self.assertTrue(AIChatMessage.objects.filter(pk=message.pk).exists())

    def test_owned_narratives_translate_without_altering_canonical_fields(self):
        demo=self.prepare()
        case=demo.lookup('case-tomato-1')
        original=case.symptoms
        demo.config['record_translations']={'case-tomato-1':{'symptoms':{
            'en':original,'sw':'Picha ya jani imewasilishwa.','am':'የቅጠል ፎቶ ቀርቧል።'}}}
        demo.write_message_translations()
        self.assertEqual(record_display(case,'symptoms','sw')['text'],'Picha ya jani imewasilishwa.')
        self.assertTrue(record_display(case,'symptoms','am')['translated'])
        case.refresh_from_db();self.assertEqual(case.symptoms,original)
        case.symptoms='A genuine new observation'
        self.assertEqual(record_display(case,'symptoms','am')['text'],case.symptoms)
        self.assertEqual(record_display(case,'predicted_class','am')['text'],case.predicted_class)

    def test_narrative_export_rejects_prediction_and_unowned_changes(self):
        demo=self.prepare();case=demo.lookup('case-tomato-1')
        for key,field in [('case-tomato-1','predicted_class'),('unowned-record','symptoms')]:
            demo.config['record_translations']={key:{field:{'en':'x','sw':'x','am':'x'}}}
            with self.assertRaises(CommandError):demo.write_message_translations()
