from django.db import models
from django.utils.translation import gettext_lazy as _


class AdministrativeArea(models.Model):
    id = models.CharField(primary_key=True, max_length=150)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='children')
    country_code = models.CharField(max_length=2, db_index=True)
    iso3 = models.CharField(max_length=3, blank=True)
    level = models.PositiveSmallIntegerField(db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    division_name = models.CharField(max_length=100, blank=True)
    source = models.URLField(max_length=500)
    source_version = models.CharField(max_length=100, blank=True)
    source_year = models.CharField(max_length=30, blank=True)
    license = models.CharField(max_length=200, blank=True)
    geometry = models.JSONField(null=True, blank=True)
    active = models.BooleanField(default=True)
    # Source ancestry is immutable on correction. Selection ancestry may omit a
    # source-only grouping or use a separately verified electoral relationship.
    selection_parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='selection_children')
    selectable = models.BooleanField(default=True)
    hierarchy_kind = models.CharField(max_length=32, default='administrative')
    aliases = models.JSONField(default=list, blank=True)
    source_metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['name', 'id']
        indexes = [models.Index(fields=['parent', 'active', 'name'])]

    def __str__(self):
        return self.name

    def ancestors(self, selection=True):
        result, node, seen = [], self, set()
        while node is not None:
            if node.pk in seen:
                raise ValueError('Cyclic geographic ancestry.')
            seen.add(node.pk)
            result.append(node)
            node = (node.selection_parent or node.parent) if selection else node.parent
        return list(reversed(result))


class WeatherContext(models.Model):
    location_precision = models.CharField(max_length=16, blank=True)
    coordinate_source = models.CharField(max_length=32, blank=True)
    class LocationSource(models.TextChoices):
        EXPLICIT = "explicit", _("Case location")
        REGISTERED_CROP = "registered_crop", _("Registered crop")
        REGISTERED_FARM = "registered_farm", _("Registered farm")
        FARM_PROFILE = "farm_profile", _("Farm profile")
        DEVICE_GPS = "device_gps", _("Browser coordinates (unverified)")
        CORRECTION = "correction", _("Manual correction")

    diagnosis = models.OneToOneField(
        "diagnoses.DiagnosisCase",
        on_delete=models.CASCADE,
        related_name="weather_context",
    )
    location_name = models.CharField(max_length=500)
    location_source = models.CharField(max_length=20, choices=LocationSource)
    latitude = models.FloatField()
    longitude = models.FloatField()
    provider = models.CharField(max_length=100)
    observed_at = models.DateTimeField()
    temperature = models.FloatField(null=True, blank=True)
    humidity = models.FloatField(null=True, blank=True)
    precipitation = models.FloatField(null=True, blank=True)
    wind_speed = models.FloatField(null=True, blank=True)
    condition = models.CharField(max_length=100, blank=True)
    weather_code = models.IntegerField(null=True, blank=True)
    forecast = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Weather for {self.diagnosis} at {self.location_name}"


class WeatherSnapshot(models.Model):
    """Append-only weather observation linked to a case; WeatherContext keeps the latest one."""

    location_precision = models.CharField(max_length=16, blank=True)
    coordinate_source = models.CharField(max_length=32, blank=True)

    diagnosis = models.ForeignKey(
        "diagnoses.DiagnosisCase",
        on_delete=models.CASCADE,
        related_name="weather_snapshots",
    )
    location_name = models.CharField(max_length=500)
    location_source = models.CharField(max_length=20, choices=WeatherContext.LocationSource)
    latitude = models.FloatField()
    longitude = models.FloatField()
    provider = models.CharField(max_length=100)
    observed_at = models.DateTimeField()
    temperature = models.FloatField(null=True, blank=True)
    humidity = models.FloatField(null=True, blank=True)
    precipitation = models.FloatField(null=True, blank=True)
    wind_speed = models.FloatField(null=True, blank=True)
    condition = models.CharField(max_length=100, blank=True)
    weather_code = models.IntegerField(null=True, blank=True)
    forecast = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["observed_at", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["diagnosis", "observed_at", "latitude", "longitude"],
                name="weather_unique_case_observation",
            )
        ]

    def __str__(self):
        return f"Weather for {self.diagnosis} at {self.observed_at}"
