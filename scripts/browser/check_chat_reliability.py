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
OUTPUT=ROOT/'.artifacts/browser/chat-reliability'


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
    from diagnoses.models import DiagnosisCase
    from advisory.models import AIChatMessage
    from unittest.mock import patch
    OUTPUT.mkdir(parents=True,exist_ok=True)
    primary_name=settings.DATABASES['default']['NAME']
    database='test_farmsra_ui_'+uuid.uuid4().hex[:10]
    settings.DATABASES['default']['TEST']['NAME']=database
    settings.EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
    settings.PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
    results=[]

    class BrowserChecks(StaticLiveServerTestCase):
        host='localhost'

        def test_chat_context_browser(self):
            self.assertEqual(connection.settings_dict['NAME'],database)
            self.assertNotEqual(connection.settings_dict['NAME'],primary_name)
            self.enterContext(patch('advisory.chat.MAX_QUESTIONS_PER_HOUR',1000))
            self.enterContext(patch('advisory.chat.MAX_QUESTIONS_PER_CASE',1000))
            farmer=User.objects.create_user('qa-chat@example.invalid')
            case_a=DiagnosisCase.objects.create(farmer=farmer,crop='tomato',status='completed',predicted_class='Tomato_Early_blight',model_confidence=.9)
            case_b=DiagnosisCase.objects.create(farmer=farmer,crop='maize',status='completed',predicted_class='Corn_Common_rust',model_confidence=.94)
            self.client.force_login(farmer)
            session=self.client.session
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
                    for language,question in (
                            ('en','What is my diagnosis result?'),
                            ('sw','Matokeo ya uchunguzi wangu ni yapi?'),
                            ('am','የምርመራ ውጤቴ ምንድን ነው?')):
                        call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':language,'url':base})
                        for width,height,label in [(1366,1000,'desktop'),(820,1180,'tablet'),(390,844,'mobile')]:
                            call('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':label=='mobile'})
                            address=base+reverse('case-chat',args=[case_a.pk])
                            call('Page.navigate',{'url':address})
                            wait("document.readyState==='complete' && Boolean(document.getElementById('floatingChatLauncher'))")
                            js("localStorage.setItem('farmsra-chat-session','unrelated-stale-session'); if(document.getElementById('floatingChatPanel').hidden) document.getElementById('floatingChatLauncher').click()")
                            wait("document.getElementById('floatingChatScope').selectedOptions[0]?.dataset.case==="+json.dumps(str(case_a.pk)))
                            self.assertEqual(js('document.documentElement.lang'),language)
                            def send():
                                before=AIChatMessage.objects.filter(role='assistant').count()
                                flags=js("(()=>{const f=document.getElementById('floatingChatForm');f.elements.question.value="+json.dumps(question)+";f.requestSubmit();return {busy:f.dataset.busy,scopeDisabled:document.getElementById('floatingChatScope').disabled}})()")
                                self.assertEqual(flags,{'busy':'1','scopeDisabled':True})
                                wait("document.getElementById('floatingChatForm').dataset.busy==='0'")
                                self.assertEqual(AIChatMessage.objects.filter(role='assistant').count(),before+1)
                                self.assertFalse(js("!document.getElementById('floatingChatError').hidden"))
                            send()
                            self.assertIn('Tomato_Early_blight',js("document.getElementById('floatingChatMessages').innerText"))
                            self.assertEqual(AIChatMessage.objects.filter(role='assistant').latest('id').language,language)
                            js("(()=>{const s=document.getElementById('floatingChatScope');s.value=[...s.options].find(o=>o.dataset.case==="+json.dumps(str(case_b.pk))+").value;s.dispatchEvent(new Event('change'))})()")
                            send()
                            self.assertIn('Corn_Common_rust',js("document.getElementById('floatingChatMessages').innerText"))
                            self.assertNotIn('Tomato_Early_blight',js("document.getElementById('floatingChatMessages').innerText"))
                            screenshot(f'chat-{language}-{label}.png')
                            call('Page.navigate',{'url':base+reverse('dashboard')})
                            wait("document.readyState==='complete' && Boolean(document.getElementById('floatingChatLauncher'))")
                            js("if(document.getElementById('floatingChatPanel').hidden) document.getElementById('floatingChatLauncher').click()")
                            wait("document.getElementById('floatingChatScope').options.length>=3")
                            self.assertEqual(js("document.getElementById('floatingChatScope').value"),'general')
                            send()
                            text=js("document.getElementById('floatingChatMessages').innerText")
                            self.assertNotIn('Tomato_Early_blight',text)
                            self.assertNotIn('Corn_Common_rust',text)
                            results.append({'language':language,'viewport':label,'case_selection':True,'switching':True,'general_isolation':True})
                            print('Chat browser verified:',language,label,flush=True)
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
