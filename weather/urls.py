from django.urls import path
from . import views
from . import geography_views

app_name = 'weather'

urlpatterns = [
    path('geography/areas/', geography_views.areas, name='areas'),
    path('geography/suggestions/', geography_views.suggestions, name='suggestions'),
    path('locations/farm/', views.location_picker, name='farm-location'),
    path('locations/farms/<uuid:farm_id>/', views.location_picker, name='registered-farm-location'),
    path('locations/crops/<uuid:crop_id>/', views.location_picker, name='crop-location'),
    path('widget/', views.weather_widget, name='widget'),
    path('cases/<uuid:case_id>/capture/', views.capture_case_weather, name='capture-case-weather'),
    path('cases/<uuid:case_id>/refresh/', views.refresh_case_weather, name='refresh-case-weather'),
]
