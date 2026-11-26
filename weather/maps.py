from django.conf import settings


def map_options():
    """Public browser key belongs in the configured URL; never expose server credentials."""
    return {'tiles': settings.FARM_MAP_TILE_URL, 'attribution': settings.FARM_MAP_ATTRIBUTION,
            'maxZoom': settings.FARM_MAP_MAX_ZOOM}
