from django.urls import path
from . import views

urlpatterns = [
    path('farms/', views.farm_list, name='farm-list'),
    path('farms/add/', views.farm_edit, name='farm-add'),
    path('farms/<uuid:farm_id>/edit/', views.farm_edit, name='farm-edit'),
    path('farms/<uuid:farm_id>/archive/', views.farm_archive, name='farm-archive'),
    path('farms/<uuid:farm_id>/delete/', views.farm_delete, name='farm-delete'),
    path("", views.crop_list, name="crop-list"),
    path("add/", views.crop_add, name="crop-add"),
    path("<uuid:crop_id>/", views.crop_detail, name="crop-detail"),
    path("<uuid:crop_id>/edit/", views.crop_edit, name="crop-edit"),
    path("<uuid:crop_id>/archive/", views.crop_archive, name="crop-archive"),
    path("<uuid:crop_id>/delete/", views.crop_archive, name="crop-delete"),
    path("<uuid:crop_id>/restore/", views.crop_restore, name="crop-restore"),
]
