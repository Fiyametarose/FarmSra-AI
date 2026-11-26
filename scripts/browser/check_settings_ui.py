"""Real local form/browser regression. Only the fresh QA user's records are removed."""
import os,sys,json,time,subprocess,urllib.request,uuid,base64
from pathlib import Path
REPOSITORY_ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPOSITORY_ROOT))
os.chdir(REPOSITORY_ROOT)
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.test import Client
from django.conf import settings
from django.urls import reverse
from users.models import User
from crops.models import Farm
from weather.models import AdministrativeArea
from weather.geography import structured_values,formatted_address,representative_point
from weather.coordinates import save_coordinates
import websocket

out=Path('.artifacts/browser/settings-browser');out.mkdir(parents=True,exist_ok=True)
qa=User.objects.create_user(email=f'combo-qa-{uuid.uuid4().hex}@example.invalid',password=None)
area=AdministrativeArea.objects.filter(country_code='ET',level=3,active=True,parent__parent__name='Amhara').order_by('name').first()
values=structured_values(area,'ET')
farm=None
chain=[node.pk for node in area.ancestors() if node.level]
client=Client();client.force_login(qa);session=client.session
log=(out/'server.log').open('w',encoding='utf-8')
server=subprocess.Popen([sys.executable,'manage.py','runserver','127.0.0.1:8768','--noreload'],stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
chrome=None;ws=None;results={}
try:
    for _ in range(40):
        try:urllib.request.urlopen('http://127.0.0.1:8768/',timeout=1);break
        except Exception:time.sleep(.2)
    chrome=subprocess.Popen([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless=new','--remote-debugging-port=9230','--remote-allow-origins=http://localhost:9230','--no-first-run','--no-default-browser-check','--window-size=1280,1000',f'--user-data-dir={out.resolve()/str(int(time.time()))}','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(50):
        try:targets=json.load(urllib.request.urlopen('http://127.0.0.1:9230/json'));break
        except Exception:time.sleep(.2)
    ws=websocket.create_connection(next(t for t in targets if t['type']=='page')['webSocketDebuggerUrl'],origin='http://localhost:9230',timeout=40)
    seq=0
    def call(method,params=None):
        global seq
        seq+=1;key=seq;ws.send(json.dumps({'id':key,'method':method,'params':params or {}}))
        while True:
            payload=json.loads(ws.recv())
            if payload.get('id')==key:
                if 'error' in payload:raise RuntimeError(payload['error'])
                return payload.get('result',{})
    def js(code):
        result=call('Runtime.evaluate',{'expression':code,'returnByValue':True,'awaitPromise':True})
        if 'exceptionDetails' in result:raise RuntimeError(result['exceptionDetails'].get('exception',{}).get('description',result['exceptionDetails']))
        return result.get('result',{}).get('value')
    def wait(expression):
        for _ in range(100):
            try:
                if js('Boolean('+expression+')'):return True
            except RuntimeError as exc:
                if not any(text in str(exc) for text in ('navigated','context','target closed')):raise
            time.sleep(.15)
        raise AssertionError('Browser wait failed: '+expression)
    def key(name):
        call('Input.dispatchKeyEvent',{'type':'keyDown','key':name,'code':name,'windowsVirtualKeyCode':{'ArrowDown':40,'Enter':13,'Tab':9,'Escape':27}[name]})
        call('Input.dispatchKeyEvent',{'type':'keyUp','key':name,'code':name})
    def click(selector,touch=False):
        js("document.querySelector("+json.dumps(selector)+").scrollIntoView({block:'center',behavior:'instant'})")
        time.sleep(.15)  # Let the emulated mobile visual viewport finish scrolling.
        coords=js("(()=>{const r=document.querySelector("+json.dumps(selector)+").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()")
        if touch:
            call('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[coords]});call('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        else:
            call('Input.dispatchMouseEvent',{'type':'mousePressed','button':'left','clickCount':1,**coords});call('Input.dispatchMouseEvent',{'type':'mouseReleased','button':'left','clickCount':1,**coords})
    call('Network.enable');call('Page.enable')
    call('Network.setBlockedURLs',{'urls':['*://tile.openstreetmap.org/*']})
    call('Network.setCookie',{'name':settings.SESSION_COOKIE_NAME,'value':session.session_key,'url':'http://127.0.0.1:8768/'})
    base='http://127.0.0.1:8768'
    def fill(selector,text):
        click(selector);js('document.querySelector('+json.dumps(selector)+').select()')
        call('Input.insertText',{'text':text})
    from expert_reviews.models import ExpertProfile
    from notifications.models import Notification
    qa.first_name='QA';qa.last_name='Farmer';qa.save(update_fields=['first_name','last_name'])
    expert=User.objects.create_user(email='expert-'+str(uuid.uuid4())+'@example.invalid',password=None,role='expert',first_name='QA',last_name='Expert')
    profile=ExpertProfile.objects.create(user=expert,specialization='Existing specialization',professional_description='Existing description',service_areas='Existing service area',speaks_english=True,speaks_amharic=True,availability='available',verification_status='verified')
    sessions=[session]
    for user in (qa,expert):
        client.force_login(user);current_session=client.session;sessions.append(current_session)
        call('Network.setCookie',{'name':settings.SESSION_COOKIE_NAME,'value':current_session.session_key,'url':base+'/'})
        routes=['settings-account','settings-preferences','settings-notifications'] if user.role=='farmer' else ['expert-settings','expert-settings-preferences','expert-settings-notifications']
        for language in ('en','sw','am'):
            call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':language,'url':base+'/'})
            call('Emulation.setDeviceMetricsOverride',{'width':1280,'height':1000,'deviceScaleFactor':1,'mobile':False})
            call('Page.navigate',{'url':base+reverse(routes[0])})
            wait("document.getElementById('id_full_name')")
            user.refresh_from_db()
            assert js("document.getElementById('id_full_name').value==="+json.dumps(user.get_full_name()))
            js("document.getElementById('id_full_name').focus()");key('Tab');assert js("document.activeElement.id==='id_email'")
            assert js("!document.getElementById('expert_phone')&&!document.querySelector('input[name=verification_status]')")
            if user.role=='expert':assert not js("document.querySelector('a[href=\""+reverse('farm-list')+"\"]')")
            if user.role=='expert' and language!='en':assert js("!document.querySelector('.settings-content').innerText.includes('Verified')")
            desired='QA '+user.role+' '+language
            fill('#id_full_name',desired);fill('#id_email',expert.email if user.role=='farmer' else qa.email)
            click('[data-settings-form] button[type=submit]');wait("document.getElementById('id_email_error')")
            assert js("document.getElementById('id_full_name').value==="+json.dumps(desired))
            expected_email='qa-'+user.role+'-'+language+'-'+uuid.uuid4().hex+'@example.invalid'
            fill('#id_email',expected_email)
            if user.role=='expert':
                fill('#id_specialization','Plant pathology '+language)
                fill('#id_professional_description','Professional description '+language)
                fill('#id_service_areas','Service area '+language)
                js("document.getElementById('id_speaks_english').checked=true;document.getElementById('id_speaks_amharic').checked=false;document.getElementById('id_availability').value='available'")
            click('[data-settings-form] button[type=submit]');wait("document.querySelector('.messages .callout-success')")
            user.refresh_from_db();assert user.get_full_name()==desired and user.email==expected_email
            if user.role=='expert':profile.refresh_from_db();assert profile.verification_status=='verified' and profile.specialization=='Plant pathology '+language and not profile.speaks_amharic
            call('Page.navigate',{'url':base+reverse(routes[0])});wait("document.getElementById('id_full_name')?.value==="+json.dumps(desired))
            wait("document.querySelector('.settings-nav a[aria-current=page]')")
            assert js("getComputedStyle(document.querySelector('.settings-actions .btn-primary')).backgroundColor==='rgb(27, 110, 74)'")
            assert js("[...document.querySelectorAll('.settings-field input,.settings-field textarea,.settings-field select')].every(e=>!!document.querySelector('label[for=\"'+e.id+'\"]'))")
            shot=call('Page.captureScreenshot',{'format':'png'});(out/(user.role+'-'+language+'-desktop.png')).write_bytes(base64.b64decode(shot['data']))
            # Mobile layout, sidebar focus/keyboard behavior and then tablet bounds.
            call('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
            time.sleep(.4)
            assert js("document.documentElement.scrollWidth<=innerWidth+1")
            assert js("document.getElementById('appSidebar').inert")
            click('#sidebarToggle');assert js("document.getElementById('sidebarToggle').getAttribute('aria-expanded')==='true'&&!document.getElementById('appSidebar').inert")
            key('Escape');assert js("document.activeElement.id==='sidebarToggle'&&document.getElementById('appSidebar').inert")
            js("document.querySelector('.settings-shell').scrollIntoView({block:'start'})")
            shot=call('Page.captureScreenshot',{'format':'png'});(out/(user.role+'-'+language+'-mobile.png')).write_bytes(base64.b64decode(shot['data']))
            call('Emulation.setDeviceMetricsOverride',{'width':820,'height':1180,'deviceScaleFactor':1,'mobile':True});time.sleep(.3)
            assert js("document.documentElement.scrollWidth<=innerWidth+1")
            call('Emulation.setDeviceMetricsOverride',{'width':1280,'height':1000,'deviceScaleFactor':1,'mobile':False})
            call('Page.navigate',{'url':base+reverse(routes[1])});wait("document.querySelector('input[name=language][type=radio]')")
            target='sw' if language=='en' else 'am'
            click('input[name=language][value='+target+']');click('[data-settings-form] button[type=submit]')
            wait("document.documentElement.lang==="+json.dumps(target)+"&&document.querySelector('.messages .callout-success')")
            user.refresh_from_db();assert user.preferred_language==target
            call('Page.navigate',{'url':base+reverse(routes[2])});wait("document.querySelector('.settings-info')")
            assert not js("document.querySelector('.settings-content input[type=checkbox]')")
            note=Notification.objects.create(recipient=user,event_type='new_message',event_key='qa-'+language)
            click('.settings-content a.btn-primary');wait("location.pathname==="+json.dumps(reverse('notifications:inbox')))
            wait('document.querySelector('+json.dumps('form[action="'+reverse('notifications:mark-all-read')+'"] button')+')')
            click('form[action="'+reverse('notifications:mark-all-read')+'"] button')
            for retry in range(30):
                note.refresh_from_db()
                if note.read_at:break
                time.sleep(.1)
            assert note.read_at is not None
            results[user.role+'-'+language]={'accountPopulated':True,'duplicateValidationRetainedName':True,'accountPersistedAfterRefresh':True,'profileAndPrivilegesPreserved':True,'labelsAssociated':True,'desktopMobileTabletNoOverflow':True,'sidebarKeyboardAndInert':True,'languagePersisted':True,'notificationInboxControlWorked':True}
        call('Page.navigate',{'url':base+reverse(routes[0])});wait("document.querySelector('.sidebar-logout-btn')")
        click('.sidebar-logout-btn');wait("location.pathname==='/'")
        call('Page.navigate',{'url':base+reverse(routes[0])});wait("location.pathname==="+json.dumps(reverse('login')))
        results[user.role+'-logout']=True
    (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(results,ensure_ascii=True,indent=2))
finally:
    if ws:ws.close()
    if chrome:chrome.terminate()
    server.terminate();log.close()
    for saved_session in locals().get('sessions',[session]):saved_session.delete()
    if 'expert' in locals():expert.delete()
    qa.delete()
