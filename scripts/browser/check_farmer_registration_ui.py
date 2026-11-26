"""Headless Chrome QA against a disposable Django live-server test database.

Never creates application users/farms in the primary database. Optional dependency:
websocket-client and local Chrome. Evidence only under .artifacts/browser/.
"""
import base64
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
OUTPUT=ROOT/'.artifacts/browser/farmer-registration'


def main():
    import django
    django.setup()
    import websocket
    from django.conf import settings
    from django.contrib.staticfiles.testing import StaticLiveServerTestCase
    from django.db import connection
    from django.test.utils import get_runner
    from django.urls import reverse
    from users.models import User
    OUTPUT.mkdir(parents=True,exist_ok=True)
    primary_name=settings.DATABASES['default']['NAME']
    database='test_farmsra_ui_'+uuid.uuid4().hex[:10]
    settings.DATABASES['default']['TEST']['NAME']=database
    settings.EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
    settings.PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
    results=[]

    class BrowserChecks(StaticLiveServerTestCase):
        host='localhost'

        def test_farmer_registration_browser(self):
            self.assertEqual(connection.settings_dict['NAME'],database)
            self.assertNotEqual(connection.settings_dict['NAME'],primary_name)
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
                    url=base+reverse('register')
                    def open_registration():
                        call('Page.navigate',{'url':url})
                        wait("document.readyState==='complete' && location.href==="+json.dumps(url)+" && document.getElementById('farmer-registration-form') && !document.querySelector('.signup-password-toggle').hidden")
                    def fill(email,password='Strong-QA-leaf-739!',confirmation=None,consent=True):
                        values={'full_name':'QA Farmer','email':email,'password1':password,'password2':confirmation or password}
                        js("Object.entries("+json.dumps(values)+").forEach(([k,v])=>document.getElementById('id_'+k).value=v);document.getElementById('id_terms_accepted').checked="+json.dumps(consent))
                    for language in ('en','sw','am'):
                        call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':language,'url':base})
                        for width,height,label in [(1366,1000,'desktop'),(820,1180,'tablet'),(390,844,'mobile')]:
                            call('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':label=='mobile'})
                            open_registration()
                            self.assertEqual(js('document.documentElement.lang'),language)
                            self.assertEqual(js("document.getElementById('id_preferred_language').value"),language)
                            self.assertFalse(js("document.getElementById('id_terms_accepted').checked"))
                            self.assertTrue(js("document.getElementById('id_terms_accepted').required"))
                            self.assertFalse(js("document.getElementById('password-requirements').open"))
                            self.assertTrue(js("document.documentElement.scrollWidth<=innerWidth+1"))
                            self.assertTrue(js("[...document.querySelectorAll('#farmer-registration-form input,#farmer-registration-form select,#farmer-registration-form button')].every(e=>e.getBoundingClientRect().right<=innerWidth+1)"))
                            # Entire consent statement is a native clickable label.
                            rect=js("(()=>{const c=document.getElementById('id_terms_accepted').getBoundingClientRect(),t=document.querySelector('.signup-consent span').getBoundingClientRect();return {gap:t.left-c.right,offset:Math.abs(t.top-c.top)}})()")
                            self.assertLess(rect['gap'],14);self.assertLess(rect['offset'],8)
                            js("document.querySelector('.signup-consent span').click()")
                            self.assertTrue(js("document.getElementById('id_terms_accepted').checked"))
                            js("document.querySelector('.signup-consent span').click()")
                            # Mouse then keyboard show/hide and native Tab navigation.
                            js("document.querySelector('.signup-password-toggle').click()")
                            self.assertEqual(js("document.getElementById('id_password1').type"),'text')
                            js("document.querySelector('.signup-password-toggle').focus()")
                            key('Enter',13)
                            self.assertEqual(js("document.getElementById('id_password1').type"),'password')
                            self.assertEqual(js("document.querySelector('.signup-password-toggle').getAttribute('aria-pressed')"),'false')
                            js("document.getElementById('id_full_name').focus()")
                            key('Tab',9);self.assertEqual(js('document.activeElement.id'),'id_email')
                            js("document.querySelector('.signup-requirements summary').focus()")
                            key('Enter',13)
                            self.assertTrue(js("document.getElementById('password-requirements').open"))
                            js("document.getElementById('password-requirements').open=false;window.scrollTo(0,0)")
                            screenshot(f'registration-{language}-{label}.png')
                            if label=='mobile':
                                # Real touch dispatch on the checkbox's associated label.
                                call('Emulation.setTouchEmulationEnabled',{'enabled':True})
                                point=js("(()=>{const e=document.querySelector('.signup-consent span');e.scrollIntoView({block:'center',behavior:'instant'});const r=e.getBoundingClientRect();return {x:r.left+10,y:r.top+10}})()")
                                call('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[point]})
                                call('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
                                wait("document.getElementById('id_terms_accepted').checked")
                                fill('invalid-email',consent=False)
                                self.assertFalse(js("document.getElementById('farmer-registration-form').checkValidity()"))
                                fill('qa-'+language+'@example.invalid',password='123')
                                js("document.getElementById('farmer-registration-form').requestSubmit()")
                                wait("document.querySelector('.signup-errors') && document.readyState==='complete'")
                                self.assertEqual(js("document.getElementById('id_full_name').value"),'QA Farmer')
                                self.assertEqual(js("document.getElementById('id_password1').value"),'')
                                self.assertEqual(js("document.getElementById('id_email').value"),'qa-'+language+'@example.invalid')
                                self.assertTrue(js("document.getElementById('id_terms_accepted').checked"))
                                self.assertTrue(js("document.querySelectorAll('.errorlist').length>0"))
                                screenshot(f'registration-errors-{language}.png')
                                fill('qa-'+language+'@example.invalid')
                                before=User.objects.count()
                                js("(()=>{const f=document.getElementById('farmer-registration-form');const a=[];f.addEventListener('submit',e=>{a.push({prevented:e.defaultPrevented,disabled:f.querySelector('button[type=submit]').disabled,busy:f.getAttribute('aria-busy')});sessionStorage.setItem('qaSubmitFlags',JSON.stringify(a))});f.requestSubmit();f.requestSubmit()})()")
                                wait("document.readyState==='complete' && location.pathname==="+json.dumps(reverse('farm-add')))
                                self.assertEqual(User.objects.count(),before+1)
                                flags=json.loads(js("sessionStorage.getItem('qaSubmitFlags')"))
                                self.assertEqual(len(flags),2)
                                self.assertTrue(flags[0]['disabled']);self.assertEqual(flags[0]['busy'],'true')
                                self.assertTrue(flags[1]['prevented'])
                                user=User.objects.get(email='qa-'+language+'@example.invalid')
                                self.assertEqual(user.role,User.Role.FARMER)
                                self.assertEqual(user.preferred_language,language)
                                self.assertTrue(user.check_password('Strong-QA-leaf-739!'))
                                call('Network.deleteCookies',{'name':settings.SESSION_COOKIE_NAME,'url':base})
                            results.append({'language':language,'viewport':label,'passed':True})
                            print('Registration browser verified:',language,label,flush=True)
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
