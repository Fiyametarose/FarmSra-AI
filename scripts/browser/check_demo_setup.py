"""Verify explicitly seeded local demo accounts through the real browser login UI.

Uses only ledger-owned demonstration records, a temporary Chrome profile and
ignored screenshots. Sends at most one labelled demo reply, tracked in the ledger.
Never creates accounts, alters genuine records, or stores credentials in source.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='.artifacts/demo/config.json')
    args = parser.parse_args()
    import django
    django.setup()
    import websocket
    from django.urls import reverse
    from users.demo import DemoSetup, write_json
    from expert_reviews.models import ExpertMessage
    demo = DemoSetup(args.config)
    demo.guard()
    demo.require_backup()
    base = 'http://127.0.0.1:9000'
    output = Path(args.config).resolve().parent/'browser'
    output.mkdir(exist_ok=True)
    results = {'logins':[], 'pages':[], 'permission_checks':[], 'reply_saved':False, 'admin':False}
    chrome = None
    ws = None
    with tempfile.TemporaryDirectory(prefix='farmsra-demo-chrome-',ignore_cleanup_errors=True) as profile:
        try:
            chrome = subprocess.Popen([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless=new',
                '--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',
                '--remote-allow-origins=http://localhost',f'--user-data-dir={profile}','about:blank'],
                creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            port_file = Path(profile)/'DevToolsActivePort'
            for _ in range(100):
                if port_file.exists():break
                time.sleep(.1)
            port = int(port_file.read_text().splitlines()[0])
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=10) as response:
                target = next(item for item in json.load(response) if item['type']=='page')
            ws = websocket.create_connection(target['webSocketDebuggerUrl'],origin='http://localhost',timeout=45)
            serial = 0
            def call(method,params=None):
                nonlocal serial
                serial += 1
                identity = serial
                ws.send(json.dumps({'id':identity,'method':method,'params':params or {}}))
                while True:
                    response = json.loads(ws.recv())
                    if response.get('id') == identity:
                        if 'error' in response:raise RuntimeError(response['error'])
                        return response.get('result',{})
            def js(expression):
                result = call('Runtime.evaluate',{'expression':expression,'awaitPromise':True,'returnByValue':True})
                if result.get('exceptionDetails'):raise AssertionError('Browser script failed')
                return result['result'].get('value')
            def wait(expression):
                for _ in range(200):
                    try:
                        if js('Boolean('+expression+')'):return
                    except AssertionError:pass
                    time.sleep(.1)
                raise AssertionError('Browser wait timed out: '+expression)
            def navigate(path):
                call('Page.navigate',{'url':base+path})
                wait("document.readyState==='complete' && location.pathname==="+json.dumps(path.split('?')[0]))
            def logout():
                js("(async()=>{const token=document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1];await fetch('/logout/',{method:'POST',headers:{'X-CSRFToken':token}})})()")
            def screenshot(name):
                js('window.scrollTo(0,0)')
                data = call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
                (output/name).write_bytes(base64.b64decode(data['data']))
            call('Page.enable')
            call('Network.enable')
            call('Emulation.setDeviceMetricsOverride',{'width':1366,'height':1000,'deviceScaleFactor':1,'mobile':False})
            for index, account in enumerate(demo.config['accounts']):
                navigate('/login/')
                wait("document.getElementById('id_email') && document.getElementById('id_password')")
                js("document.getElementById('id_email').value="+json.dumps(account['email'])+";document.getElementById('id_password').value="+json.dumps(account['password'])+";document.getElementById('id_email').form.requestSubmit()")
                dashboard = '/dashboard/' if account['role']=='farmer' else '/expert/'
                wait("document.readyState==='complete' && location.pathname==="+json.dumps(dashboard))
                results['logins'].append({'account':account['email'],'role':account['role'],'success':True})
                if index in (0,3):
                    user = demo.lookup('account-'+str(index))
                    case = demo.lookup('case-tomato-2')
                    referral = demo.lookup('referral-tomato-2')
                    pages = [('dashboard',[]),('farm-list',[]),('crop-list',[]),('history',[]),('case-detail',[case.pk]),('case-guidance',[case.pk])] if index==0 else [
                        ('expert-dashboard',[]),('expert-assigned-cases',[]),('expert-case-detail',[referral.pk])]
                    for language in ('en','sw','am'):
                        select = "document.querySelector('select[name=language]')"
                        js(select+'.value='+json.dumps(language)+';'+select+".dispatchEvent(new Event('change'))")
                        wait("document.documentElement.lang==="+json.dumps(language)+" && document.readyState==='complete'")
                        for route, params in pages:
                            navigate(reverse(route,args=params))
                            text = js('document.body.innerText')
                            assert '\ufffd' not in text and '????' not in text
                            if route in ('case-detail','expert-case-detail'):
                                assert 'SCRIPTED' in text
                                assert js("[...document.images].some(i=>i.src.includes('/image/') && i.complete && i.naturalWidth>0)")
                            if route=='farm-list':assert 'DEMO Farm A' in text and 'DEMO Farm B' in text
                            if route=='crop-list':assert 'DEMO Tomato' in text
                            if route=='history':assert js("document.querySelectorAll('a[href*=\"/cases/\"]').length") >= 4
                            results['pages'].append({'account':account['email'],'language':language,'route':route,'success':True})
                            screenshot(f'{index}-{route}-{language}.png')
                    if index==0:
                        foreign = demo.lookup('case-maize-2')
                        status = js('fetch('+json.dumps(reverse('case-detail',args=[foreign.pk]))+').then(r=>r.status)')
                        assert status==404
                        results['permission_checks'].append({'farmer_foreign_case':status})
                    else:
                        foreign = demo.lookup('referral-potato-3')
                        status = js('fetch('+json.dumps(reverse('expert-case-detail',args=[foreign.pk]))+').then(r=>r.status)')
                        assert status==404
                        results['permission_checks'].append({'expert_unassigned_referral':status})
                        if not demo.lookup('message-browser-confirmation'):
                            navigate(reverse('expert-case-detail',args=[referral.pk]))
                            body = 'SCRIPTED DEMO: Browser-verified expert reply. This is a fictional teaching conversation, not professional advice.'
                            js("document.getElementById('id_body').value="+json.dumps(body)+";document.getElementById('id_body').form.requestSubmit()")
                            wait("document.readyState==='complete' && document.body.innerText.includes('Browser-verified expert reply')")
                            message = ExpertMessage.objects.get(referral=referral,sender=user,body=body)
                            demo.remember('message-browser-confirmation',message)
                        results['reply_saved'] = True
                logout()
                print('Browser login verified:',account['role'],index+1,flush=True)
            if demo.config.get('administrator'):
                account = demo.config['administrator']
                navigate('/admin/login/?next=/admin/')
                wait("document.getElementById('id_username')")
                js("document.getElementById('id_username').value="+json.dumps(account['email'])+";document.getElementById('id_password').value="+json.dumps(account['password'])+";document.getElementById('id_username').form.requestSubmit()")
                wait("document.readyState==='complete' && location.pathname==='/admin/'")
                assert js("Boolean(document.querySelector('a[href=\"/admin/expert_reviews/expertprofile/\"]'))")
                assert js("Boolean(document.querySelector('a[href=\"/admin/expert_reviews/expertreferral/\"]'))")
                results['admin'] = True
                # Admin logout also uses its existing CSRF-protected form.
                js("document.querySelector('form[action=\"/admin/logout/\"]').requestSubmit()")
                wait("document.readyState==='complete' && location.pathname==='/'")
            write_json(output/'results.json',results)
            print('Demo browser verification passed:',len(results['logins']),'logins,',len(results['pages']),'localized page checks')
        finally:
            if ws:
                try:call('Browser.close')
                except Exception:pass
                ws.close()
            if chrome:
                try:chrome.wait(timeout=15)
                except subprocess.TimeoutExpired:chrome.terminate();chrome.wait(timeout=10)


if __name__=='__main__':
    main()
