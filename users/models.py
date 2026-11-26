from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.db.models.functions import Lower

from .managers import UserManager
from weather.coordinates import RegisteredCoordinates


def normalize_language(code):
    base = (code or "").split("-")[0].lower()
    return base if base in User.Language.values else User.Language.ENGLISH.value


class User(AbstractUser, RegisteredCoordinates):
    LOCAL_DEMO_GROUP = 'FarmSra local demonstration accounts'
    farm_name = models.CharField(max_length=200, blank=True)
    country_name = models.CharField(max_length=200, blank=True)
    admin_area = models.ForeignKey('weather.AdministrativeArea', null=True, blank=True, on_delete=models.PROTECT)
    class Role(models.TextChoices):
        FARMER = "farmer", _("Farmer")
        EXPERT = "expert", _("Expert")
        ADMINISTRATOR = "administrator", _("Administrator")

    class Country(models.TextChoices):
        KENYA = "KE", "Kenya"
        ETHIOPIA = "ET", "Ethiopia"

    class Language(models.TextChoices):
        ENGLISH = "en", _("English")
        SWAHILI = "sw", _("Swahili")
        AMHARIC = "am", _("Amharic")

    username = None
    email = models.EmailField("email address")
    role = models.CharField(max_length=13, choices=Role, default=Role.FARMER)
    preferred_language = models.CharField(
        max_length=2, choices=Language, default=Language.ENGLISH
    )
    country = models.CharField(max_length=2, blank=True)
    region = models.CharField("region or county", max_length=100, blank=True)
    subcounty = models.CharField("zone or sub-county", max_length=100, blank=True)
    ward = models.CharField("woreda or ward", max_length=100, blank=True)
    town = models.CharField("city or town", max_length=100, blank=True)
    locality = models.CharField("kebele or locality", max_length=100, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        constraints = [*RegisteredCoordinates.Meta.constraints,
            models.UniqueConstraint(Lower("email"), name="users_user_email_ci_unique"),
            models.CheckConstraint(
                condition=models.Q(role__in=["farmer", "expert", "administrator"]),
                name="users_user_valid_role",
            )
        ]

    def clean(self):
        super().clean()
        self.email = self.email.strip().lower()

    @property
    def is_local_demo(self):
        return bool(self.pk and self.groups.filter(name=self.LOCAL_DEMO_GROUP).exists())

    @property
    def profile_location(self):
        """Display profile geography independently of registered growing sites."""
        if not self.admin_area_id:
            return self.farm_location
        chain = self.admin_area.ancestors()
        if self.country == 'KE' and self.ward and self.subcounty and self.is_local_demo:
            # Administrative subcounties and electoral wards are separate systems.
            constituency = (self.admin_area.source_metadata.get('constituency') or
                            next((node.name for node in chain if node.division_name == 'Constituency'), ''))
            parts = [f'{_("County")}: {self.region}', f'{_("Subcounty")}: {self.subcounty}',
                     f'{_("Ward")}: {self.ward}']
            if constituency:
                parts.append(f'{_("Constituency")}: {constituency}')
            return '; '.join([*parts, self.get_country_display()])
        return ' → '.join([node.name for node in chain if node.level] + [self.get_country_display()])

    @property
    def farm_location(self):
        parts = [self.locality, self.town, self.ward, self.subcounty, self.region]
        if self.country:
            parts.append(self.get_country_display())
        return ", ".join(part for part in parts if part)

    def get_country_display(self):
        return self.country_name or dict(self.Country.choices).get(self.country, self.country)

    def __str__(self):
        return self.email
