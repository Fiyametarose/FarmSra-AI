"""Headless Chrome QA against a disposable Django live-server test database.

Never creates application users/farms in the primary database. Optional dependency:
websocket-client and local Chrome. Evidence only under .artifacts/browser/.
"""
import base64
from datetime import timedelta
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));os.chdir(ROOT)
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
OUTPUT=ROOT/'.artifacts/browser/experts-followup'


def main():
    import django
    django.setup()
    import websocket
    from PIL import Image
    from django.conf import settings
    from django.contrib.staticfiles.testing import StaticLiveServerTestCase
    from django.core.files.base import ContentFile
    from django.db import connection
    from django.test import Client
    from django.test.utils import get_runner
    from django.urls import reverse
    from django.utils import timezone,translation
    from users.models import User
    from expert_reviews.models import ExpertProfile,ExpertReferral
    from diagnoses.models import DiagnosisCase,CaseFollowUp
    from advisory.models import AdvisoryVersion,AdvisoryGenerationJob
    OUTPUT.mkdir(parents=True,exist_ok=True)
    primary_name=settings.DATABASES['default']['NAME']
    database='test_farmsra_ui_'+uuid.uuid4().hex[:10]
    settings.DATABASES['default']['TEST']['NAME']=database
    settings.EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
    settings.PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
    results=[]

    class BrowserChecks(StaticLiveServerTestCase):
        host='localhost'

        def test_actual_pages_and_followup_upload(self):
            self.assertEqual(connection.settings_dict['NAME'],database)
            self.assertNotEqual(connection.settings_dict['NAME'],primary_name)
            farmer=User.objects.create_user(email='qa-farmer@example.invalid',password=None,first_name='QA',last_name='Farmer')
            other=User.objects.create_user(email='qa-other@example.invalid',password=None)
            experts=[]
            for index in range(4):
                expert=User.objects.create_user(email=f'qa-expert-{index}@example.invalid',password=None,role='expert',first_name='QA',last_name=f'Crop Specialist {index+1}')
                if index!=3:
                    ExpertProfile.objects.create(user=expert,specialization='Crop health and field management',speaks_english=True,speaks_swahili=True,speaks_amharic=index==0,
                        service_areas='Registered agricultural service area',professional_description='QA existing professional description.',
                        verification_status='verified' if index==0 else 'unverified',availability='unavailable' if index==2 else 'available')
                experts.append(expert)
            data=io.BytesIO();Image.new('RGB',(360,240),(45,135,70)).save(data,format='PNG');raw=data.getvalue()
            upload=OUTPUT/'qa-crop-photo.png';upload.write_bytes(raw)
            cases=[]
            for index in range(3):
                case=DiagnosisCase(farmer=farmer,crop='tomato',symptoms='QA original symptoms',status='completed',predicted_class='Tomato_Early_blight',model_confidence=.91,completed_at=timezone.now()-timedelta(days=2))
                case.image.save('original.png',ContentFile(raw));cases.append(case)
                for version,language in enumerate(('en','sw','am'),1):
                    AdvisoryVersion.objects.create(diagnosis=case,version=version,language=language,status='succeeded',is_generated=True,
                        content='QA preserved agricultural guidance.',sections={'immediate_actions':'QA preserved agricultural guidance.'})
                ExpertReferral.objects.create(diagnosis=case,state=['requested','assigned','reviewed'][index],assigned_expert=experts[0] if index else None)
            case=cases[0]
            private_case=DiagnosisCase.objects.create(farmer=other,crop='maize',image='private.png',status='completed')
            ExpertReferral.objects.create(diagnosis=private_case,state='requested')
            for days,condition in [(2,'worsening'),(1,'improving')]:
                CaseFollowUp.objects.create(diagnosis=case,condition=condition,symptoms=f'QA previous observation {days}',
                    observed_at=timezone.now()-timedelta(days=days),actions_taken='QA reported action',request_token=uuid.uuid4())
            client=Client();client.force_login(farmer);session=client.session
            chrome=None;ws=None
            # A separate profile prevents touching the farmer's normal browser state.
            with tempfile.TemporaryDirectory(prefix='farmsra-chrome-ui-', ignore_cleanup_errors=True) as chrome_profile:
                try:
                    chrome=subprocess.Popen([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
                        '--remote-debugging-port=0','--remote-allow-origins=http://localhost',f'--user-data-dir={chrome_profile}','about:blank'],
                        creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    port_file=Path(chrome_profile)/'DevToolsActivePort'
                    for _ in range(100):
                        if port_file.exists():break
                        time.sleep(.1)
                    port=int(port_file.read_text().splitlines()[0])
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=10) as response:targets=json.load(response)
                    ws=websocket.create_connection(next(t['webSocketDebuggerUrl'] for t in targets if t['type']=='page'),origin='http://localhost',timeout=30)
                    serial=0
                    def call(method,params=None):
                        nonlocal serial
                        serial+=1;key=serial;ws.send(json.dumps({'id':key,'method':method,'params':params or {}}))
                        while True:
                            value=json.loads(ws.recv())
                            if value.get('id')==key:
                                if 'error' in value:raise RuntimeError(value['error'])
                                return value.get('result',{})
                    def js(expression):
                        value=call('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
                        if 'exceptionDetails' in value:raise AssertionError(value['exceptionDetails'])
                        return value['result'].get('value')
                    def wait(expression):
                        for _ in range(100):
                            try:
                                if js('Boolean('+expression+')'):return
                            except (AssertionError,RuntimeError):pass
                            time.sleep(.1)
                        raise AssertionError('Browser condition timed out: '+expression)
                    def key(name,code):
                        event={'key':name,'code':name,'windowsVirtualKeyCode':code,'nativeVirtualKeyCode':code}
                        if name=='Enter':event['text']='\r'
                        call('Input.dispatchKeyEvent',dict(event,type='keyDown'))
                        call('Input.dispatchKeyEvent',dict(event,type='keyUp'))
                    def screenshot(name):
                        value=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
                        (OUTPUT/name).write_bytes(base64.b64decode(value['data']))
                    call('Page.enable');call('Network.enable')
                    base=self.live_server_url
                    call('Network.setCookie',{'name':settings.SESSION_COOKIE_NAME,'value':session.session_key,'url':base})
                    for language in ('en','sw','am'):
                        call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':language,'url':base})
                        for width,height,label in [(1366,1000,'desktop'),(820,1180,'tablet'),(390,844,'mobile')]:
                            call('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':label=='mobile'})
                            call('Page.navigate',{'url':base+reverse('agricultural-experts')})
                            wait("document.querySelectorAll('.expert-profile-card').length===4 && document.readyState==='complete'")
                            self.assertEqual(js('document.documentElement.lang'),language)
                            self.assertFalse(js("document.querySelector('.consultation-page').innerText.includes('Clinical')"))
                            self.assertFalse(js('document.querySelector(".consultation-page").innerText.includes('+json.dumps(private_case.reference)+')'))
                            self.assertTrue(js("[...document.querySelectorAll('.expert-profile-card')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0 && r.right<=innerWidth+1})"))
                            js("document.querySelector('.consultation-explainer summary').focus()");key('Enter',13)
                            wait("document.querySelector('.consultation-explainer').open")
                            js("document.querySelector('.consultation-explainer').open=false")
                            screenshot(f'experts-{language}-{label}.png')
                            call('Page.navigate',{'url':base+reverse('case-detail',args=[case.pk])+'#follow-ups'})
                            wait("document.querySelector('[data-follow-up-form]') && document.readyState==='complete'")
                            with translation.override(language):expected=translation.gettext('Crop Follow-up')
                            self.assertEqual(js("document.querySelector('.crop-follow-up-heading').innerText"),expected)
                            self.assertTrue(js("[...document.querySelectorAll('.follow-up-form input:not([type=hidden]),.follow-up-form select,.follow-up-form textarea')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0 && r.right<=innerWidth+1 && getComputedStyle(e).borderTopStyle==='solid'})"))
                            js("document.getElementById('id_condition').focus()");key('Tab',9)
                            self.assertEqual(js('document.activeElement.id'),'id_observed_at')
                            before=CaseFollowUp.objects.filter(diagnosis=case).count()
                            root=call('DOM.getDocument')['root']['nodeId']
                            node=call('DOM.querySelector',{'nodeId':root,'selector':'#id_image'})['nodeId']
                            call('DOM.setFileInputFiles',{'nodeId':node,'files':[str(upload.resolve())]})
                            wait("!document.querySelector('.follow-up-preview').hidden && document.querySelector('.follow-up-preview img').naturalWidth>0")
                            self.assertTrue(js("document.querySelector('.follow-up-preview img').src.startsWith('blob:')"))
                            self.assertEqual(CaseFollowUp.objects.filter(diagnosis=case).count(),before)
                            js("document.getElementById('follow-ups').scrollIntoView({block:'start',behavior:'instant'})")
                            screenshot(f'followup-{language}-{label}.png')
                            if label=='mobile':
                                text='QA browser follow-up '+language
                                edited=(timezone.localtime()-timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M')
                                js("document.getElementById('id_condition').value='unchanged';document.getElementById('id_observed_at').value="+json.dumps(edited)+";document.getElementById('id_symptoms').value="+json.dumps(text)+";document.getElementById('id_actions_taken').value='QA reported treatment';document.querySelector('.follow-up-form').requestSubmit()")
                                wait("document.querySelector('.follow-up-entry') && document.body.innerText.includes("+json.dumps(text)+") && document.querySelector('.follow-up-form button:not([disabled])')")
                                old_token=js("document.getElementById('id_request_token').value")
                                call('Page.reload');wait("document.readyState==='complete' && document.getElementById('id_request_token') && document.getElementById('id_request_token').value!=="+json.dumps(old_token)+" && document.body.innerText.includes("+json.dumps(text)+")")
                                item=CaseFollowUp.objects.get(diagnosis=case,symptoms=text)
                                self.assertEqual(item.condition,'unchanged');self.assertTrue(item.image.storage.exists(item.image.name))
                                self.assertEqual(item.actions_taken,'QA reported treatment')
                            case.refresh_from_db();self.assertEqual(case.predicted_class,'Tomato_Early_blight')
                            self.assertEqual(DiagnosisCase.objects.count(),4);self.assertEqual(AdvisoryGenerationJob.objects.count(),0)
                            results.append({'language':language,'layout':label,'width':width,'expert_cards':4,'preview_local_only':True,'fields_within_viewport':True,
                                'font_family':js("getComputedStyle(document.querySelector('.follow-up-form')).fontFamily"),'saved_and_refreshed':label=='mobile'})
                            print('Browser verified:',language,label,flush=True)
                finally:
                    if ws:
                        try:call('Browser.close')
                        except Exception:pass
                        ws.close()
                    if chrome:
                        try:chrome.wait(timeout=15)
                        except subprocess.TimeoutExpired:chrome.terminate();chrome.wait(timeout=10)

    with tempfile.TemporaryDirectory(prefix='farmsra-ui-media-') as media:
        settings.MEDIA_ROOT=Path(media)
        runner=get_runner(settings)(interactive=False,verbosity=1)
        runner.setup_test_environment();old=runner.setup_databases(aliases={'default'})
        try:result=runner.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(BrowserChecks))
        finally:
            runner.teardown_databases(old);runner.teardown_test_environment()
        summary={'browser_tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'matrix':results}
        (OUTPUT/'browser-results.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
        print(json.dumps(summary,indent=2))
        return bool(result.failures or result.errors)


if __name__=='__main__':raise SystemExit(main())
