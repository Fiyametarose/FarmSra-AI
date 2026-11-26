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
from crops.models import Farm,Crop
from weather.models import AdministrativeArea
from weather.geography import structured_values,formatted_address,representative_point
from weather.coordinates import save_coordinates
import websocket

out=Path('.artifacts/browser/crop-workflow-browser');out.mkdir(parents=True,exist_ok=True)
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
        js("document.querySelector("+json.dumps(selector)+").scrollIntoView({block:'center'})")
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
    a=Farm.objects.create(farmer=qa,name='QA Mekelle farm',location='Mekelle, Ethiopia')
    b=Farm.objects.create(farmer=qa,name='QA Nairobi farm',location='Nairobi, Kenya')
    def go(path):call('Page.navigate',{'url':base+path})
    def select(selector,value):
        js("(()=>{const s=document.querySelector("+json.dumps(selector)+");s.value="+json.dumps(value)+";s.dispatchEvent(new Event('change',{bubbles:true}));})()")
    created=[]
    for language in ('en','sw','am'):
        call('Network.setCookie',{'name':settings.LANGUAGE_COOKIE_NAME,'value':language,'url':base+'/'})
        ids=[]
        for index,(species,site) in enumerate([('tomato',a),('maize',a),('potato',a),('tomato',b)]):
            go(reverse('farm-list'))
            selector='[data-farm-id="'+str(site.pk)+'"] a[href="'+reverse('crop-add')+'?farm='+str(site.pk)+'"]'
            wait('document.querySelector('+json.dumps(selector)+')')
            click(selector)
            wait("document.getElementById('id_farm')?.value==="+json.dumps(str(site.pk)))
            name='QA '+language+' '+species+' '+str(index)
            fill('#id_name',name);select('#id_species',species)
            js("document.getElementById('id_planting_date').value='2099-01-01';document.querySelector('form.compact-form').noValidate=true")
            click('form.compact-form button[type=submit]')
            wait("document.querySelector('.errorlist')&&document.getElementById('id_farm')?.value==="+json.dumps(str(site.pk)))
            assert js("document.getElementById('id_name').value==="+json.dumps(name))
            js("document.getElementById('id_planting_date').value='2026-01-01'")
            click('form.compact-form button[type=submit]')
            wait("location.pathname==="+json.dumps(reverse('crop-list')))
            saved=Crop.objects.get(farmer=qa,name=name)
            assert saved.farm_id==site.pk and saved.species==species and saved.planting_date.isoformat()=='2026-01-01'
            assert saved.location=='' and saved.growing_location_mode=='farm'
            wait('document.querySelector('+json.dumps('[data-crop-id="'+str(saved.pk)+'"]')+')')
            assert js("!!document.querySelector('.messages .callout-success')")
            ids.append(saved.pk);created.append(saved.pk)
        assert qa.farms.count()==2
        go(reverse('crop-list'))
        wait("document.getElementById('filter-farm')")
        select('#filter-farm',str(b.pk));click('.registration-filters button')
        wait("new URLSearchParams(location.search).get('farm')==="+json.dumps(str(b.pk)))
        wait("document.querySelector('.registration-cards')")
        shown=set(js("[...document.querySelectorAll('[data-crop-id]')].map(e=>e.dataset.cropId)"))
        assert shown==set(map(str,Crop.objects.filter(farmer=qa,farm=b,archived_at=None).values_list('pk',flat=True)))
        select('#filter-species','potato');click('.registration-filters button')
        wait("new URLSearchParams(location.search).get('species')==='potato'")
        wait("document.querySelector('.registration-cards')")
        assert not js("document.querySelectorAll('[data-crop-id]').length")
        target=Crop.objects.get(pk=ids[0])
        go(reverse('crop-edit',args=[target.pk]));wait("document.getElementById('id_farm')")
        assert js("document.getElementById('id_planting_date').value==='2026-01-01'")
        fill('#id_name',target.name+' edited');select('#id_farm',str(b.pk));click('form.compact-form button[type=submit]')
        wait("location.pathname==="+json.dumps(reverse('crop-list')))
        target.refresh_from_db();assert target.farm_id==b.pk and target.name.endswith('edited')
        link='[data-crop-id="'+str(target.pk)+'"] a[href*="registered_crop="]'
        wait('document.querySelector('+json.dumps(link)+')');click(link)
        wait("document.getElementById('id_registered_crop')?.value==="+json.dumps(str(target.pk)))
        go(reverse('crop-delete',args=[target.pk]));wait("document.querySelector('form button.btn-primary')")
        assert target.archived_at is None
        click('form button.btn-primary');wait("location.pathname==="+json.dumps(reverse('crop-list')))
        target.refresh_from_db();assert target.archived_at is not None
        go(reverse('crop-list')+'?state=archived')
        wait('document.querySelector('+json.dumps('[data-crop-id="'+str(target.pk)+'"]')+')')
        go(reverse('crop-restore',args=[target.pk]));wait("document.querySelector('form button.btn-primary')")
        click('form button.btn-primary');wait("location.pathname==="+json.dumps(reverse('crop-list')))
        target.refresh_from_db();assert target.archived_at is None
        screenshot=call('Page.captureScreenshot',{'format':'png'});(out/(language+'.png')).write_bytes(base64.b64decode(screenshot['data']))
        results[language]={'oneFarmThreeSpecies':True,'twoFarms':True,'fourCropRowsPersistedInPostgreSQL':True,'noDuplicatedFarmLocations':True,'immediateListAndSuccessNotice':True,'validationPreservedValues':True,'farmAndSpeciesFilters':True,'editAndReassignment':True,'diagnosisPrefilledCorrectCrop':True,'safeDeleteAndRestore':True}
    results['persistedQACrops']=Crop.objects.filter(farmer=qa).count()
    (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(results,ensure_ascii=True,indent=2))
finally:
    if ws:ws.close()
    if chrome:chrome.terminate()
    server.terminate();log.close();session.delete()
    Crop.objects.filter(farmer_id=qa.pk).delete()
    Farm.objects.filter(farmer_id=qa.pk).delete();qa.delete()
