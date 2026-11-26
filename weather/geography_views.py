import hashlib
import json
import urllib.parse
import urllib.request
import logging
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.utils.translation import gettext as _
from django.utils.translation import get_language
from django.db.models import Q
from django.db.models import Value
from django.db.models.functions import Replace
from .models import AdministrativeArea
from .geography import representative_point, contains
from .geocoding import geographic_parts, town_options
logger = logging.getLogger(__name__)


def division_label(name):
    # Literal gettext calls keep geographic labels extractable in all locales.
    return {'Region':_('Region'), 'County':_('County'), 'Zone':_('Zone'),
        'Woreda':_('Woreda'), 'Kebele':_('Kebele'), 'Ward':_('Ward'),
        'Subcounty':_('Subcounty'), 'Locality':_('Locality'), 'Subcity':_('Subcity'),
        'Constituency':_('Constituency'), 'Division':_('Division'), 'Location':_('Location'),
        'Sublocation':_('Sublocation'), 'Census area':_('Census area'),
        'City administration':_('City administration'), 'Contested area':_('Contested area'),
        'Special zone':_('Special zone'), 'Special woreda':_('Special woreda'),
        'Special administrative area':_('Special administrative area')}.get(name,name)


def city_fallback(query, country, area):
    """Search only names the farmer supplied, never a default/selected city."""
    parts = geographic_parts(query)
    queries = list(dict.fromkeys(([parts[0], parts[-1]] if parts else [])))
    unavailable = False
    for place in queries:
        options = town_options(place, country, None)
        unavailable = unavailable or getattr(options, 'unavailable', False)
        accepted = []
        for option in options:
            try:
                lat, lon = float(option['lat']), float(option['lon'])
                from .services import valid_coordinates
                if not valid_coordinates(lat,lon) or (area.geometry and not contains(area.geometry,lat,lon)):
                    continue
            except (KeyError, ValueError, TypeError):
                continue
            accepted.append({'id':'geonames:'+str(option.get('id','')), 'name':option['name'],
                'city':option.get('admin1',''), 'latitude':lat, 'longitude':lon,
                'type':'city/locality' if option.get('feature_code','').startswith('PPL') else 'geocoded place',
                'source':'Open-Meteo / GeoNames', 'precision':'search_candidate'})
        if accepted:
            return accepted, unavailable
        if getattr(options, 'unavailable', False):
            break
    return [], unavailable



@require_GET
def areas(request):
    parent_id = request.GET.get('parent', '')[:150]
    query = request.GET.get('q', '').strip()[:100]
    centers = request.GET.get('centers', '1') != '0'
    parent = AdministrativeArea.objects.defer('geometry').filter(pk=parent_id, active=True).first() if parent_id else None
    if parent_id and parent is None:
        return JsonResponse({'error':str(_('Invalid administrative parent.'))}, status=400)
    try:
        page = max(1, int(request.GET.get('page', '1')))
    except (TypeError, ValueError):
        return JsonResponse({'error':str(_('Invalid page.'))}, status=400)
    rows = AdministrativeArea.objects.defer('geometry').filter(active=True, selectable=True).filter(
        Q(selection_parent=parent) | Q(selection_parent__isnull=True, parent=parent))
    if parent is None:
        rows = rows.filter(level=0)
    if query:
        expression='name'
        normalized_query=query
        for character in (' ','-',"'",'’','/'):
            expression=Replace(expression,Value(character),Value(''))
            normalized_query=normalized_query.replace(character,'')
        matching=Q(name__icontains=query) | Q(aliases__icontains=query)
        if normalized_query:
            matching |= Q(search_name__icontains=normalized_query)
        rows = rows.annotate(search_name=expression).filter(matching)
    total = rows.count()
    rows = list(rows.order_by('name','id')[(page-1)*100:page*100])
    selected = request.GET.get('selected', '')[:150]
    retained = AdministrativeArea.objects.filter(pk=selected, active=True, selectable=True).filter(
        Q(selection_parent=parent) | Q(selection_parent__isnull=True,parent=parent)).first() if selected else None
    if retained and page == 1 and not query and retained.pk not in {row.pk for row in rows}:
        rows = [retained]+rows
    return JsonResponse({'options':[{'id':row.pk, 'name':row.name, 'country':row.country_code, 'level':row.level,
                         'division':row.division_name, 'hierarchy':row.hierarchy_kind,
                         'division_label':str(division_label(row.division_name)),
                         'display_name':row.name + (' ['+row.source_metadata['county_label']+']' if row.source_metadata.get('cross_county') else '') + (' ('+str(division_label(row.division_name))+')' if row.hierarchy_kind != 'administrative' else ''),
                         'year':row.source_year, 'source':row.source,
                         'center':representative_point(row.geometry) if centers and row.geometry else None} for row in rows],
                         'has_more':page*100<total, 'next_page':page+1 if page*100<total else None,
                         'page':page, 'total':total, 'parent':parent_id,
                         'parent_center':representative_point(parent.geometry) if centers and parent and parent.geometry else None,
                         'message':str(_('No more detailed locations are available. You can save the current selection.')) if not rows else ''})


@require_GET
def suggestions(request):
    country = request.GET.get('country', '').upper()[:2]
    area_id = request.GET.get('area', '')[:150]
    root = AdministrativeArea.objects.filter(level=0, country_code=country, active=True).first()
    area = AdministrativeArea.objects.filter(pk=area_id, active=True, country_code=country).first() if area_id else root
    query = request.GET.get('q', '').strip()[:150]
    if not root or not area or len(query) < 3:
        return JsonResponse({'options':[], 'message':str(_('Select country and enter at least three search characters.'))}, status=400)
    normalized = ', '.join(geographic_parts(', '.join([query, area.name, root.name])))
    key = 'place-suggestion-v2:' + hashlib.sha256((area.pk+normalized+(get_language() or 'en')).encode()).hexdigest()
    cached = cache.get(key)
    if cached is not None:
        return JsonResponse(cached)
    params = {'q':normalized, 'limit':10, 'lang':'en'}
    request_url = getattr(settings, 'WEATHER_ADDRESS_GEOCODER_URL', 'https://photon.komoot.io/api/')+'?'+urllib.parse.urlencode(params)
    photon_failed = False
    accepted = []
    try:
        logger.debug('Locality query country=%s area=%s query=%s', country, area.pk, json.dumps(normalized[:200]))
        req = urllib.request.Request(request_url, headers={'User-Agent':'FarmSraAI/1.0 farmer-location-picker'})
        with urllib.request.urlopen(req, timeout=5) as response:
            payload = json.load(response)
        for feature in payload.get('features', []):
            props = feature.get('properties', {})
            point = feature.get('geometry', {}).get('coordinates', [])
            if props.get('countrycode','').upper() != country or len(point) != 2:
                continue
            try:
                lon, lat = map(float, point)
                from .services import valid_coordinates
                if not valid_coordinates(lat, lon) or (area.geometry and not contains(area.geometry, lat, lon)):
                    continue
            except (TypeError, ValueError):
                continue
            accepted.append({'id':f'osm:{props.get("osm_type", "")}:{props.get("osm_id", "")}',
                             'name':props.get('name', ''), 'city':props.get('city',''),
                             'latitude':lat, 'longitude':lon, 'type':props.get('osm_value',''),
                             'source':'Photon / OpenStreetMap', 'precision':'search_candidate'})
        logger.info('Locality response country=%s accepted=%s returned=%s', country, len(accepted), len(payload.get('features',[])))
    except Exception as exc:
        logger.warning('Locality provider failure error_type=%s http_status=%s', type(exc).__name__, getattr(exc,'code',None))
        photon_failed = True
    meteo_unavailable = False
    if not accepted:
        accepted, meteo_unavailable = city_fallback(query, country, area)
    if not accepted and photon_failed and meteo_unavailable:
        return JsonResponse({'options':[], 'message':str(_('Geocoding service is temporarily unavailable. Use the map or enter coordinates.'))}, status=503)
    result = {'options':accepted, 'message':str(_('Search results only center the map. Confirm your actual farm pin.')) if accepted else str(_('No verified matches in the selected area. Select your farm on the map.'))}
    cache.set(key, result, 86400 if accepted else 60)
    return JsonResponse(result)
