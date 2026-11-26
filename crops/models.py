import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _
from weather.coordinates import RegisteredCoordinates


class Farm(RegisteredCoordinates):
    archived_at = models.DateTimeField(null=True, blank=True, editable=False)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farmer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='farms')
    name = models.CharField(max_length=200, blank=True)
    is_profile = models.BooleanField(default=False)
    location = models.CharField(max_length=500, blank=True)
    country = models.CharField(max_length=2, blank=True)
    country_name = models.CharField(max_length=200, blank=True)
    region = models.CharField(max_length=100, blank=True)
    subcounty = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    locality = models.CharField(max_length=100, blank=True)
    town = models.CharField(max_length=100, blank=True)
    admin_area = models.ForeignKey('weather.AdministrativeArea', null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        ordering = ['name', 'id']
        constraints = [*RegisteredCoordinates.Meta.constraints,
                       models.UniqueConstraint(fields=['farmer'], condition=models.Q(is_profile=True), name='one_profile_farm_per_farmer')]

    def __str__(self):
        return self.name or self.location or str(self.pk)

class Crop(RegisteredCoordinates):
    archived_at = models.DateTimeField(null=True, blank=True, editable=False)
    farm = models.ForeignKey(Farm, null=True, blank=True, on_delete=models.PROTECT, related_name='crops')
    growing_location_mode = models.CharField(max_length=10, choices=[('explicit', _('Own growing location')), ('farm', _('Farm location'))], default='explicit')
    admin_area = models.ForeignKey('weather.AdministrativeArea', null=True, blank=True, on_delete=models.PROTECT)
    country = models.CharField(max_length=2, blank=True)
    country_name = models.CharField(max_length=200, blank=True)
    region = models.CharField(max_length=100, blank=True)
    subcounty = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    locality = models.CharField(max_length=100, blank=True)
    class Species(models.TextChoices):
        TOMATO = "tomato", _("Tomato")
        POTATO = "potato", _("Potato")
        MAIZE = "maize", _("Maize")

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        HARVESTED = "harvested", _("Harvested")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="registered_crops"
    )
    name = models.CharField(max_length=200)
    species = models.CharField(max_length=10, choices=Species)
    planting_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=500, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = RegisteredCoordinates.Meta.constraints

    def __str__(self):
        return f"{self.name} ({self.get_species_display()})"
