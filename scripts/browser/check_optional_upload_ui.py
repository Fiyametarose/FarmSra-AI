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
OUTPUT=ROOT/'.artifacts/browser/optional-upload'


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

        def test_optional_upload_browser_validation(self):
            self.assertEqual(connection.settings_dict['NAME'],database)
            self.assertNotEqual(connection.settings_dict['NAME'],primary_name)
            from crops.models import Farm,Crop
            from weather.models import AdministrativeArea
            from weather.coordinates import save_coordinates
            from weather.tests.test_dashboard import observation
            from diagnoses.inference import Prediction
            from unittest.mock import patch
            farmer=User.objects.create_user(email='qa-upload@example.invalid',password=None,first_name='QA',last_name='Farmer',town='Unrelated profile',country='KE')
            other=User.objects.create_user(email='qa-private@example.invalid',password=None)
            root=AdministrativeArea.objects.create(pk='iso3166:ET',name='Ethiopia',country_code='ET',level=0,source='https://example.test')
            area=AdministrativeArea.objects.create(pk='test:tigray',name='Tigray',country_code='ET',level=1,parent=root,division_name='Region',source='https://example.test',
                geometry={'type':'Polygon','coordinates':[[[39,13],[40,13],[40,14],[39,14],[39,13]]]})
            a=Farm.objects.create(farmer=farmer,name='Farm A',location='Mekelle, Ethiopia')
            b=Farm.objects.create(farmer=farmer,name='Farm B',location='Amhara, Ethiopia')
            save_coordinates(a,13.49,39.47,'map_confirmed','farm');save_coordinates(b,11.6,37.4,'map_confirmed','farm')
            crop=Crop.objects.create(farmer=farmer,farm=a,name='Tomato A',species='tomato',growing_location_mode='farm')
            crop_b=Crop.objects.create(farmer=farmer,farm=b,name='Tomato B',species='tomato',growing_location_mode='farm')
            Crop.objects.create(farmer=other,name='Private crop',species='tomato')
            Crop.objects.create(farmer=farmer,farm=a,name='Wrong species',species='maize')
            Crop.objects.create(farmer=farmer,farm=a,name='Archived crop',species='tomato',archived_at=timezone.now())
            data=io.BytesIO();Image.new('RGB',(360,240),(45,135,70)).save(data,format='PNG');raw=data.getvalue()
            upload=OUTPUT/'qa-leaf.png';upload.write_bytes(raw)
            self.enterContext(patch('diagnoses.views.predict',return_value=Prediction('Tomato_Early_blight',0,.91,'browser-fixture')))
            self.enterContext(patch('weather.services.get_weather_by_coords',side_effect=lambda *a,**k:observation(timezone.now())))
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
                    url=base+reverse('case-upload',args=['tomato'])
                    def open_upload(address=url):
                        call('Page.navigate',{'url':address})
                        wait("document.readyState==='complete' && location.href==="+json.dumps(address)+" && document.getElementById('uploadForm')")
                    def set_photo():
                        node=call('DOM.getDocument')['root']['nodeId']
                        field=call('DOM.querySelector',{'nodeId':node,'selector':'#id_image'})['nodeId']
                        call('DOM.setFileInputFiles',{'nodeId':field,'files':[str(upload)]})
                        wait("document.getElementById('image-preview').naturalWidth>0")
                    def submit():
                        before=DiagnosisCase.objects.count()
                        js("document.getElementById('uploadForm').requestSubmit()")
                        wait("document.readyState==='complete' && document.querySelector('.crop-follow-up-heading')")
                        self.assertEqual(DiagnosisCase.objects.count(),before+1)
                        return DiagnosisCase.objects.order_by('-created_at').first()
                    for language in ('en','sw','am'):
                        call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':language,'url':base})
                        for width,height,label in [(1366,1000,'desktop'),(820,1180,'tablet'),(390,844,'mobile')]:
                            call('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':label=='mobile'})
                            open_upload()
                            self.assertEqual(js('document.documentElement.lang'),language)
                            self.assertEqual(js("document.getElementById('id_registered_crop').value"),'')
                            self.assertFalse(js("document.getElementById('id_registered_crop').required"))
                            self.assertTrue(js("document.getElementById('id_image').required"))
                            self.assertTrue(js("document.getElementById('id_image').validity.valueMissing"))
                            self.assertTrue(js("document.getElementById('id_registered_crop').validity.valid"))
                            self.assertEqual(js("[...document.getElementById('id_registered_crop').options].filter(o=>o.value).length"),2)
                            self.assertFalse(js("Boolean(document.getElementById('id_location')||document.getElementById('use-device-location'))"))
                            self.assertFalse(js("document.getElementById('standalone-location-details').open"))
                            self.assertFalse(js("Boolean(document.querySelector('#uploadForm .callout-warning'))"))
                            set_photo();self.assertTrue(js("document.getElementById('uploadForm').checkValidity()"))
                            self.assertFalse(js("document.getElementById('photo-actions').hidden"))
                            # Real keyboard navigation reaches the native file input.
                            js("document.getElementById('id_image').focus()")
                            key('Tab',9)
                            self.assertEqual(js("document.activeElement.id"),'replace-photo')
                            js("document.getElementById('remove-photo').click()")
                            self.assertTrue(js("document.getElementById('id_image').validity.valueMissing"))
                            self.assertTrue(js("document.getElementById('image-preview').hidden"))
                            self.assertEqual(js("document.activeElement.id"),'id_image')
                            set_photo()
                            # Exercise drag/drop with the browser's actual File object.
                            js("(()=>{const transfer=new DataTransfer();transfer.items.add(document.getElementById('id_image').files[0]);document.getElementById('remove-photo').click();document.getElementById('photo-dropzone').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:transfer}));})()")
                            wait("document.getElementById('image-preview').naturalWidth>0")
                            self.assertTrue(js("document.getElementById('uploadForm').checkValidity()"))
                            # Replace uses the same secure native input, without opening an OS dialog in QA.
                            js("window.browseRequested=0;document.getElementById('id_image').addEventListener('click',e=>{e.preventDefault();window.browseRequested++},{once:true});document.getElementById('replace-photo').click()")
                            self.assertEqual(js('window.browseRequested'),1)
                            set_photo()
                            self.assertTrue(js("[...document.querySelectorAll('#uploadForm input,#uploadForm select,#uploadForm textarea')].filter(e=>e.getBoundingClientRect().width).every(e=>e.getBoundingClientRect().right<=innerWidth+1)"))
                            screenshot(f'quick-{language}-{label}.png')
                            if label=='mobile':
                                item=submit();self.assertIsNone(item.registered_crop_id);self.assertEqual(item.location,'');self.assertFalse(item.weather_snapshots.exists())
                            open_upload(url+'?registered_crop='+str(crop_b.pk))
                            self.assertEqual(js("document.getElementById('id_registered_crop').value"),str(crop_b.pk))
                            self.assertIn(b.location,js("document.getElementById('registered-location-summary').innerText"))
                            self.assertTrue(js("document.getElementById('standalone-location').hidden"))
                            set_photo();self.assertTrue(js("document.getElementById('uploadForm').checkValidity()"))
                            screenshot(f'registered-{language}-{label}.png')
                            if label=='mobile':
                                item=submit();self.assertEqual(item.registered_crop_id,crop_b.pk);self.assertEqual(item.location,b.location)
                            open_upload()
                            js("(()=>{document.getElementById('standalone-location-details').open=true;const field=document.getElementById('id_country');field.value='ET';field.dispatchEvent(new Event('change',{bubbles:true}));})()")
                            wait("[...document.getElementById('area-level-0').options].some(o=>o.value==='test:tigray')")
                            js("(()=>{const field=document.getElementById('area-level-0');field.value='test:tigray';field.dispatchEvent(new Event('change',{bubbles:true}));})()")
                            self.assertEqual(js("document.getElementById('id_area_id').value"),area.pk)
                            set_photo();self.assertTrue(js("document.getElementById('uploadForm').checkValidity()"))
                            screenshot(f'standalone-location-{language}-{label}.png')
                            if label=='mobile':
                                item=submit();self.assertIsNone(item.registered_crop_id);self.assertEqual(item.location,'Tigray, Ethiopia')
                                self.assertEqual(item.weather_context.location_precision,'administrative')
                            self.assertEqual(Farm.objects.count(),2);self.assertEqual(Crop.objects.count(),5)
                            results.append({'language':language,'layout':label,'quick_optional':True,'registered_preselection':True,
                                'native_validation':True,'administrative_location':True,'saved':label=='mobile',
                                'preview_remove_replace_drop':True,'keyboard_tab':True})
                            print('Upload browser verified:',language,label,flush=True)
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
