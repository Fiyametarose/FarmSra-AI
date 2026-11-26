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
OUTPUT=ROOT/'.artifacts/browser/localization'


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

        def test_localized_pages_and_switching(self):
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
            from crops.models import Farm,Crop
            from weather.models import AdministrativeArea
            from weather.coordinates import save_coordinates
            from weather.tests.test_dashboard import observation
            from notifications.models import Notification
            from expert_reviews.models import ExpertMessage
            from unittest.mock import patch
            root=AdministrativeArea.objects.create(pk='iso3166:ET',name='Ethiopia',country_code='ET',level=0,source='https://example.test')
            area=AdministrativeArea.objects.create(pk='test:tigray',name='Tigray',country_code='ET',level=1,parent=root,division_name='Region',source='https://example.test')
            farm=Farm.objects.create(farmer=farmer,name='Hidase farm',location='Hidase, Adi Haki, Mekelle, Tigray, Ethiopia',country='ET',admin_area=area)
            save_coordinates(farm,13.49,39.47,'map_confirmed','farm')
            crop=Crop.objects.create(farmer=farmer,farm=farm,growing_location_mode='farm',name='Stored crop name',species='tomato')
            for saved_case in cases:
                saved_case.registered_crop=crop;saved_case.save(update_fields=['registered_crop'])
            referral=cases[1].expert_referrals.get()
            ExpertMessage.objects.create(referral=referral,sender=farmer,body='Stored message unchanged')
            Notification.objects.create(recipient=farmer,event_type='new_message',event_key='browser-localization',metadata={'referral_id':str(referral.pk)})
            self.enterContext(patch('weather.services.get_weather_by_coords',side_effect=lambda *a,**k:observation(timezone.now())))
            roles=[(farmer,[('dashboard',None,'Dashboard'),('settings-account',None,'Account'),('settings-preferences',None,'Preferences'),
                ('settings-notifications',None,'Notifications'),('farm-list',None,'My Farms'),('farm-add',None,'Add farm'),('crop-list',None,'My Crops'),
                ('crop-add',None,'Register Crop'),('crop-detail',[crop.pk],'Crop Details'),('case-upload',['tomato'],'Upload Photo'),
                ('case-detail',[cases[1].pk],'Crop Follow-up'),('case-guidance',[case.pk],'Current Weather'),
                ('history',None,'Diagnosis History'),('agricultural-experts',None,'Expert Directory'),('notifications:inbox',None,'Notifications')]),
                (experts[0],[('expert-dashboard',None,'Expert Dashboard'),('expert-assigned-cases',None,'Assigned Cases'),('expert-history',None,'Review History'),
                ('expert-settings',None,'Account'),('expert-settings-preferences',None,'Preferences'),('expert-settings-notifications',None,'Notifications'),
                ('expert-case-detail',[referral.pk],'Professional Assessment')])]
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
                    for user,pages in roles:
                        client=Client();client.force_login(user)
                        call('Network.setCookie',{'name':settings.SESSION_COOKIE_NAME,'value':client.session.session_key,'url':base})
                        call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':'en','url':base})
                        call('Page.navigate',{'url':base+reverse(pages[0][0])})
                        wait("document.readyState==='complete' && document.querySelector('select[name=language]')")
                        for language in ('en','sw','am'):
                            if language!='en':
                                js("document.querySelector('select[name=language]').value="+json.dumps(language)+";document.querySelector('select[name=language]').dispatchEvent(new Event('change'))")
                                wait("document.documentElement.lang==="+json.dumps(language)+" && document.readyState==='complete'")
                                user.refresh_from_db();self.assertEqual(user.preferred_language,language)
                            for width,height,label in [(1366,1000,'desktop'),(390,844,'mobile')]:
                                visible_pages=pages if label=='desktop' else [page for page in pages if page[0] in ('dashboard','farm-add','crop-detail','case-detail','expert-case-detail','expert-settings')]
                                call('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':label=='mobile'})
                                for route,args,message in visible_pages:
                                    url=base+reverse(route,args=args)
                                    call('Page.navigate',{'url':url})
                                    wait("document.readyState==='complete' && location.href==="+json.dumps(url)+" && document.documentElement.lang==="+json.dumps(language))
                                    with translation.override(language):expected=translation.gettext(message)
                                    text=js('document.body.innerText')
                                    self.assertIn(expected,text,(language,route))
                                    self.assertNotIn('\ufffd',text);self.assertNotIn('????',text)
                                    if route=='dashboard':
                                        wait("document.querySelector('#weather-widget .weather-current')")
                                        with translation.override(language):humidity=translation.gettext('Humidity')
                                        self.assertIn(humidity,js("document.querySelector('#weather-widget').innerText"))
                                        js("document.getElementById('floatingChatLauncher').click()")
                                        wait("document.getElementById('floatingChatPanel').hidden===false")
                                        with translation.override(language):assistant=translation.gettext('Ask about your crops')
                                        self.assertIn(assistant,js("document.getElementById('floatingChatPanel').innerText"))
                                        screenshot(f'assistant-{language}-{label}.png')
                                        js("document.getElementById('floatingChatClose').click()")
                                    if route=='farm-add':wait("document.querySelector('#location-selector input[role=combobox]')")
                                    if route=='case-detail':
                                        self.assertIn('Stored message unchanged',text)
                                        with translation.override(language):assigned=translation.gettext('Assigned').upper()
                                        self.assertIn(assigned,text)
                                        # Exercise a failed farmer message through the real page.
                                        js("document.getElementById('id_body').value='x'.repeat(2001);document.getElementById('id_body').form.submit()")
                                        wait("document.readyState==='complete' && document.querySelector('#id_body_error')")
                                        if language!='en':self.assertNotIn('Ensure this value',js("document.querySelector('#id_body_error').innerText"))
                                    if route=='expert-case-detail':
                                        with translation.override(language):action_status=translation.gettext('Not Started')
                                        self.assertIn(action_status,text)
                                        js("document.getElementById('findings').value='';document.getElementById('findings').form.submit()")
                                        wait("document.readyState==='complete' && document.getElementById('review-findings-errors')")
                                        if language!='en':self.assertNotIn('This field is required.',js("document.getElementById('review-findings-errors').innerText"))
                                    screenshot(f'{user.role}-{route.replace(":","-")}-{language}-{label}.png')
                                    results.append({'role':user.role,'language':language,'page':route,'layout':label,'localized_label':expected,
                                        'font_family':js("getComputedStyle(document.querySelector('main')).fontFamily")})
                            print('Browser localized:',user.role,language,flush=True)
                    self.assertEqual(ExpertMessage.objects.filter(body='Stored message unchanged').count(),1)
                    self.assertEqual(AdvisoryGenerationJob.objects.count(),0)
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
