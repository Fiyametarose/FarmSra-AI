"""Read-only profile-page checks through real local demo browser logins.

Language changes are restored to each account's previous preference. No case pages,
new consultations, weather captures, inference or advisory requests are submitted.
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
    parser.add_argument('--polish',action='store_true',help='Also verify history photographs and all six consultations.')
    parser.add_argument('--presentation-audit',action='store_true',help='Check owned record pages for placeholder wording.')
    parser.add_argument('--output',type=Path,help='Private browser evidence directory.')
    parser.add_argument('--consultation-chat',action='store_true',help='Append twelve real saved-fact questions for Hana; record their provenance.')
    args = parser.parse_args()
    import django
    django.setup()
    import websocket
    from django.urls import reverse
    from django.utils import translation
    from users.demo import DemoSetup, write_json
    demo = DemoSetup(args.config)
    demo.guard()
    demo.require_backup()
    output = Path(args.config).resolve().parent/('polish-20261126/browser' if args.polish else 'profile-update/browser')
    if args.output:
        output = args.output
    output.mkdir(parents=True,exist_ok=True)
    results = {'logins':[], 'pages':[], 'permissions':[], 'administrator_scope':False}
    chrome = ws = None
    with tempfile.TemporaryDirectory(prefix='farmsra-profile-browser-',ignore_cleanup_errors=True) as profile:
        try:
            chrome = subprocess.Popen([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless=new','--disable-gpu',
                '--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--remote-allow-origins=http://localhost',
                f'--user-data-dir={profile}','about:blank'],creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            port_file = Path(profile)/'DevToolsActivePort'
            for _ in range(100):
                if port_file.exists():break
                time.sleep(.1)
            port = int(port_file.read_text().splitlines()[0])
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=10) as response:
                target = next(row for row in json.load(response) if row['type']=='page')
            ws = websocket.create_connection(target['webSocketDebuggerUrl'],origin='http://localhost',timeout=40)
            serial = 0
            def call(method,params=None):
                nonlocal serial
                serial += 1
                identity = serial
                ws.send(json.dumps({'id':identity,'method':method,'params':params or {}}))
                while True:
                    response = json.loads(ws.recv())
                    if response.get('id') == identity:
                        if response.get('error'):raise RuntimeError(response['error'])
                        return response.get('result',{})
            def js(expression):
                value = call('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
                if value.get('exceptionDetails'):raise AssertionError('Browser expression failed')
                return value['result'].get('value')
            def wait(expression):
                for _ in range(200):
                    try:
                        if js('Boolean('+expression+')'):return
                    except AssertionError:pass
                    time.sleep(.1)
                raise AssertionError('Browser condition timed out: '+expression)
            def navigate(path):
                call('Page.navigate',{'url':'http://127.0.0.1:9000'+path})
                wait("document.readyState==='complete' && location.pathname==="+json.dumps(path.split('?')[0]))
                if args.presentation_audit and not path.startswith('/admin/'):
                    text = js('document.body.innerText').casefold()
                    assert '\ufffd' not in text and '????' not in text,path
                    for phrase in ('demo farm','demo tomato plot','demo potato plot','demo maize plot',
                                   'scripted demo','scripted university','fictional consultation',
                                   'browser-verified expert','not a genuine field record',
                                   'simulated for local demonstration'):
                        assert phrase not in text,(path,phrase)
            def language(code):
                js("(()=>{const s=document.querySelector('select[name=language]');s.value="+json.dumps(code)+";s.dispatchEvent(new Event('change'));})()")
                wait("document.readyState==='complete' && document.documentElement.lang==="+json.dumps(code))
            def logout():
                js("(async()=>{const csrf=document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1];await fetch('/logout/',{method:'POST',headers:{'X-CSRFToken':csrf}})})()")
            call('Page.enable')
            call('Network.enable')
            call('Emulation.setDeviceMetricsOverride',{'width':1366,'height':1100,'deviceScaleFactor':1,'mobile':False})
            for index,account in enumerate(demo.config['accounts']):
                user = demo.lookup('account-'+str(index))
                original_language = user.preferred_language
                navigate('/login/')
                wait("document.getElementById('id_email')")
                js("document.getElementById('id_email').value="+json.dumps(account['email'])+";document.getElementById('id_password').value="+json.dumps(account['password'])+";document.getElementById('id_email').form.requestSubmit()")
                destination = '/dashboard/' if index<3 else '/expert/'
                wait("document.readyState==='complete' && location.pathname==="+json.dumps(destination))
                results['logins'].append({'email':account['email'],'name':user.get_full_name(),'success':True})
                try:
                    for code in ('en','sw','am'):
                        language(code)
                        if args.polish:
                            if index<3:
                                navigate(reverse('history'))
                                from diagnoses.models import DiagnosisCase
                                cases = list(DiagnosisCase.objects.filter(farmer=user))
                                owned_ids={e['pk'] for e in demo.ledger['records'].values() if e['model']=='diagnoses.DiagnosisCase'}
                                assert len([case for case in cases if str(case.pk) in owned_ids]) in (4,6)
                                image_count=sum(bool(case.image) for case in cases)
                                wait("[...document.querySelectorAll('tbody img')].length==="+str(image_count)+" && [...document.querySelectorAll('tbody img')].every(i=>i.complete && i.naturalWidth>0)")
                                for case in cases:
                                    if not case.image:
                                        continue
                                    path = reverse('case-image',args=[case.pk])
                                    selector = json.dumps('img[src="'+path+'"]')
                                    row = js('document.querySelector('+selector+').closest("tr").innerText')
                                    if case.status=='completed' and case.model_confidence is not None:
                                        with translation.override(code):
                                            assert str(case.localized_prediction) in row
                                        confidence = js('document.querySelector('+selector+').closest("tr").cells[2].innerText')
                                        assert float(confidence.replace('%','').replace(',','.').strip())==case.confidence_percent
                                results['pages'].append({'email':account['email'],'route':'history','language':code,'verified_images':len(cases)})
                                for route, model in [('farm-list','farms'),('crop-list','crops')]:
                                    navigate(reverse(route))
                                    from crops.models import Farm, Crop
                                    owned = (Farm if model=='farms' else Crop).objects.filter(farmer=user)
                                    text = js('document.body.innerText')
                                    assert all(obj.name in text for obj in owned)
                                    results['pages'].append({'email':account['email'],'route':route,'language':code,'records':owned.count()})
                                    if args.presentation_audit:
                                        detail_route = 'farm-edit' if model=='farms' else 'crop-detail'
                                        for obj in owned:
                                            navigate(reverse(detail_route,args=[obj.pk]))
                                            assert obj.name in js('document.body.innerText + " " + [...document.querySelectorAll("input")].map(e=>e.value).join(" ")')
                                            results['pages'].append({'email':account['email'],'route':detail_route,'language':code})
                                if args.presentation_audit:
                                    case = demo.lookup('case-'+('tomato-2' if index==0 else 'maize-2' if index==1 else 'potato-3'))
                                    # These original cases already have completed failure
                                    # records in English; do not enqueue provider calls
                                    # for the extra cases during a presentation audit.
                                    if code=='en' or index==0:
                                        for route in ('case-detail','case-guidance'):
                                            navigate(reverse(route,args=[case.pk]))
                                            results['pages'].append({'email':account['email'],'route':route,'language':code})
                            else:
                                from expert_reviews.models import ExpertReferral
                                refs = list(ExpertReferral.objects.filter(assigned_expert=user))
                                assert len(refs)==2 and sorted(r.state for r in refs)==['assigned','reviewed']
                                for referral in refs:
                                    navigate(reverse('expert-case-detail',args=[referral.pk]))
                                    text = js('document.body.innerText')
                                    for message in referral.messages.all():
                                        from expert_reviews.content import message_display
                                        assert message_display(message,code)['text'] in text
                                    from expert_reviews.content import record_display
                                    if hasattr(referral,'review'):
                                        assert record_display(referral.review,'findings',code)['text'] in text
                                        assert record_display(referral.review,'next_steps',code)['text'] in text
                                    for observation in referral.diagnosis.follow_ups.all():
                                        assert record_display(observation,'symptoms',code)['text'] in text
                                    results['pages'].append({'email':account['email'],'route':'expert-case-detail','referral':str(referral.pk),'language':code})
                        routes = ['dashboard','settings-account'] if index<3 else ['expert-dashboard','expert-settings']
                        if args.presentation_audit and index>=3:
                            routes += ['expert-assigned-cases','expert-history']
                        if index==0:routes.append('agricultural-experts')
                        for route in routes:
                            navigate(reverse(route))
                            text = js('document.body.innerText')
                            with translation.override(code):
                                expected_location = str(user.profile_location)
                                verification = str(user.expert_profile.get_verification_status_display()) if index>=3 else ''
                            assert user.get_full_name() in text, (index,route,'name')
                            if route in ('dashboard','settings-account','expert-dashboard','expert-settings'):
                                assert expected_location in text, (index,route,'location')
                            assert '\ufffd' not in text and '????' not in text
                            if route!='agricultural-experts':
                                assert 'Demo Farmer' not in text and 'Demo Expert' not in text
                            if index>=3 and route in ('expert-dashboard','expert-settings'):
                                assert verification in text
                                if route=='expert-settings':
                                    assert js("document.getElementById('id_availability').value")=='available'
                                    assert js("document.getElementById('id_specialization').value")==account['specialization']
                            if route=='agricultural-experts':
                                for expert_index in (3,4,5):
                                    expert = demo.lookup('account-'+str(expert_index))
                                    with translation.override(code):
                                        label = str(expert.expert_profile.get_verification_status_display())
                                        location = str(expert.profile_location)
                                    assert expert.get_full_name() in text and label in text and location in text
                            results['pages'].append({'email':account['email'],'route':route,'language':code})
                            if route!='agricultural-experts':
                                js('window.scrollTo(0,0)')
                                shot = call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
                                (output/f'{index}-{route}-{code}.png').write_bytes(base64.b64decode(shot['data']))
                    if args.consultation_chat and index==0:
                        from advisory.models import AIChatSession, AIChatMessage
                        from expert_reviews.models import ExpertMessage
                        original_case=demo.lookup('case-tomato-2')
                        referral=demo.lookup('referral-tomato-2')
                        assert referral.diagnosis_id==original_case.pk
                        latest=referral.messages.filter(sender__role='expert').latest('created_at','id')
                        navigate(reverse('case-detail',args=[original_case.pk]))
                        language('am')
                        navigate(reverse('case-detail',args=[original_case.pk]))
                        text=js('document.body.innerText')
                        from expert_reviews.content import message_display
                        assert message_display(latest,'am')['text'] in text
                        if js('document.getElementById("floatingChatPanel").hidden'):
                            js('document.getElementById("floatingChatLauncher").click()')
                        wait('document.getElementById("floatingChatScope").selectedOptions[0]?.dataset.case==='+json.dumps(str(original_case.pk)))
                        other=demo.lookup('case-potato-1')
                        for selected,width in ((original_case,1366),(other,390)):
                            call('Emulation.setDeviceMetricsOverride',{'width':width,'height':1000,'deviceScaleFactor':1,'mobile':width==390})
                            if selected.pk!=original_case.pk:
                                js('(()=>{const s=document.getElementById("floatingChatScope");s.value=[...s.options].find(o=>o.dataset.case==='+json.dumps(str(selected.pk))+').value;s.dispatchEvent(new Event("change"));})()')
                            questions=[('What disease was predicted?',selected.predicted_class),
                                ('What did the expert reply?',latest.body if selected==original_case else 'No accessible expert reply'),
                                ('What was the latest expert message?',latest.body if selected==original_case else 'No accessible expert reply'),
                                ('Who is my assigned expert?',referral.assigned_expert.get_full_name() if selected==original_case else 'Not recorded'),
                                ('Has the expert submitted a formal review?','No accessible expert review'),
                                ('What is my current consultation status?','Expert assigned' if selected==original_case else 'Not recorded')]
                            for number,(question,expected) in enumerate(questions):
                                key='browser-fact-answer-'+str(selected.pk)+'-'+str(number)
                                answer=demo.lookup(key)
                                if answer is None:
                                    count=AIChatMessage.objects.filter(session__case=selected,role='assistant').count()
                                    js('(()=>{const f=document.getElementById("floatingChatForm");f.elements.question.value='+json.dumps(question)+';f.requestSubmit();})()')
                                    wait('document.getElementById("floatingChatForm").dataset.busy==="0"')
                                    assert not js('!document.getElementById("floatingChatError").hidden')
                                    assert AIChatMessage.objects.filter(session__case=selected,role='assistant').count()==count+1
                                    answer=AIChatMessage.objects.filter(session__case=selected,role='assistant').latest('id')
                                    demo.remember(key,answer)
                                    demo.remember(key.replace('-answer-','-question-'),answer.session.messages.filter(role='farmer').latest('id'))
                                assert answer.language=='en' and expected in answer.content
                                assert answer.session.case_id==selected.pk
                                if selected.pk!=original_case.pk:
                                    assert latest.body not in answer.content
                                wait('document.getElementById("floatingChatMessages").innerText.includes('+json.dumps(answer.content)+')')
                                results.setdefault('consultation_chat',[]).append({'case':str(selected.pk),'question':question,
                                    'answer_id':answer.pk,'language':answer.language,'viewport':width,'matches_postgresql':True})
                            shot=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
                            (output/f'actual-chat-{width}.png').write_bytes(base64.b64decode(shot['data']))
                        call('Emulation.setDeviceMetricsOverride',{'width':1366,'height':1100,'deviceScaleFactor':1,'mobile':False})
                        demo.ledger['verification_chat_origin']='Explicit browser verification of saved PostgreSQL facts; not Gemini generation.'
                        demo.save_ledger()
                    foreign = demo.lookup('case-maize-2' if index==0 else 'case-tomato-2') if index<3 else demo.lookup('referral-potato-3' if index==3 else 'referral-tomato-2')
                    path = reverse('case-detail' if index<3 else 'expert-case-detail',args=[foreign.pk])
                    status = js('fetch('+json.dumps(path)+').then(r=>r.status)')
                    assert status==404
                    results['permissions'].append({'account':account['email'],'unauthorized_status':status})
                finally:
                    navigate(destination)
                    language(original_language)
                    logout()
                print('Profile browser verified:',user.get_full_name(),flush=True)
            admin = demo.config['administrator']
            navigate('/admin/login/?next=/admin/')
            wait("document.getElementById('id_username')")
            js("document.getElementById('id_username').value="+json.dumps(admin['email'])+";document.getElementById('id_password').value="+json.dumps(admin['password'])+";document.getElementById('id_username').form.requestSubmit()")
            wait("document.readyState==='complete' && location.pathname==='/admin/'")
            for index in (3,4,5):
                profile = demo.lookup('profile-'+str(index))
                navigate(reverse('admin:expert_reviews_expertprofile_change',args=[profile.pk]))
                assert js("document.getElementById('id_verification_status').value")=='verified'
                assert js("Boolean(document.querySelector('.field-verification_scope .readonly'))")
            results['administrator_scope'] = True
            js("document.querySelector('form[action=\"/admin/logout/\"]').requestSubmit()")
            wait("document.readyState==='complete' && location.pathname==='/'")
            write_json(output/'results.json',results)
            print('Verified',len(results['logins']),'logins and',len(results['pages']),'localized profile pages; admin scope visible.')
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
