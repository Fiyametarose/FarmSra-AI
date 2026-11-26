"""Read-only sourced administrative geography; no farm coordinates from centroids."""
import json
import logging
import urllib.request
from django.core.cache import cache
from .models import AdministrativeArea

logger = logging.getLogger(__name__)


def rings(geometry):
    if not geometry:
        return []
    if geometry.get('type') == 'Polygon':
        return [geometry['coordinates']]
    if geometry.get('type') == 'MultiPolygon':
        return geometry['coordinates']
    return []


def in_ring(x, y, ring):
    inside = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        cross = (x-a[0])*(b[1]-a[1])-(y-a[1])*(b[0]-a[0])
        if abs(cross) < 1e-9 and min(a[0],b[0])-1e-9 <= x <= max(a[0],b[0])+1e-9 and min(a[1],b[1])-1e-9 <= y <= max(a[1],b[1])+1e-9:
            return True
        if (a[1] > y) != (b[1] > y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
            inside = not inside
    return inside


def contains(geometry, lat, lon):
    return any(in_ring(lon, lat, polygon[0]) and not any(in_ring(lon, lat, hole) for hole in polygon[1:])
               for polygon in rings(geometry) if polygon)


def bounds(geometry):
    points = [p for poly in rings(geometry) for p in poly[0]]
    return (min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)) if points else None


def representative_point(geometry):
    """Interior scanline point, used only for administrative parent linkage/map center."""
    best = None
    for polygon in rings(geometry):
        points = polygon[0]
        for fraction in (.5, .33, .67):
            y = min(p[1] for p in points) + fraction*(max(p[1] for p in points)-min(p[1] for p in points))
            intersections = []
            for ring in polygon:
                for a, b in zip(ring, ring[1:]+ring[:1]):
                    if (a[1] > y) != (b[1] > y):
                        intersections.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
            intersections.sort()
            for left, right in zip(intersections[::2], intersections[1::2]):
                x = (left+right)/2
                if contains(geometry, y, x) and (best is None or right-left > best[0]):
                    best = (right-left, y, x)
    return [best[1], best[2]] if best else None


def consistent_parent(geometry, parents, level):
    point = representative_point(geometry)
    candidates = []
    for parent in parents:
        box = getattr(parent, '_bounds', None)
        if box is None and parent.geometry:
            parent._bounds = box = bounds(parent.geometry)
        if level == 1 or (point and box and box[0] <= point[1] <= box[2] and box[1] <= point[0] <= box[3] and contains(parent.geometry,*point)):
            candidates.append(parent)
    if len(candidates) != 1:
        return None
    parent = candidates[0]
    if level > 1:
        vertices = [p for poly in rings(geometry) for p in poly[0]]
        sampled = vertices[::max(1,len(vertices)//20)]
        if not sampled or sum(contains(parent.geometry,p[1],p[0]) for p in sampled)/len(sampled) < .8:
            return None
    return parent


def fetch_json(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'FarmSraAI/1.0 administrative-dataset-import'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def country_choices():
    choices = list(AdministrativeArea.objects.filter(level=0, active=True).values_list('country_code', 'name'))
    return choices or [('ET', 'Ethiopia'), ('KE', 'Kenya')]  # Legacy records remain editable if import is unavailable.


def structured_values(area, country):
    root = AdministrativeArea.objects.filter(country_code=country, level=0, active=True).first()
    values = {'country': country, 'country_name': root.name if root else country,
              'region': '', 'subcounty': '', 'ward': '', 'locality': '', 'town': ''}
    if area:
        detailed = []
        for node in area.ancestors():
            key = {1: 'region', 2: 'subcounty', 3: 'ward', 4: 'locality'}.get(node.level)
            if key:
                values[key] = node.name
            if node.level >= 4:
                detailed.append(node.name)
        if detailed:
            values['locality'] = ', '.join(reversed(list(dict.fromkeys(detailed))))
    return values


def formatted_address(values):
    return ', '.join(dict.fromkeys(v for v in [values.get('locality'), values.get('ward'),
                    values.get('subcounty'), values.get('region'), values.get('country_name')] if v))
