from django import forms
from django.contrib.auth.forms import UserChangeForm as BaseUserChangeForm
from django.contrib.auth.forms import UserCreationForm as BaseUserCreationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import User
from weather.location_forms import StructuredLocationMixin


class UserCreationForm(BaseUserCreationForm):
    class Meta(BaseUserCreationForm.Meta):
        model = User
        fields = ("email", "role")


class UserChangeForm(BaseUserChangeForm):
    class Meta(BaseUserChangeForm.Meta):
        model = User
        fields = "__all__"


class FarmerRegistrationForm(BaseUserCreationForm):
    full_name = forms.CharField(max_length=300, label=_("Full Name"))
    terms_accepted = forms.BooleanField(
        label=_("I understand that AI results are estimates, not confirmed diagnoses."),
        error_messages={'required':_('Please confirm that you understand the limits of AI results.')},
    )

    class Meta:
        model = User
        fields = (
            "full_name",
            "email",
            "password1",
            "password2",
            "preferred_language",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        styled_fields = (
            "full_name",
            "email",
            "password1",
            "password2",
            "preferred_language",
        )
        for field_name in styled_fields:
            field = self.fields[field_name]
            field.widget.attrs["class"] = " ".join(
                filter(None, (field.widget.attrs.get("class"), "form-control"))
            )
        self.fields['preferred_language'].label = _('Preferred language')
        self.fields['preferred_language'].required = False
        self.fields['email'].label = _('Email Address')
        self.fields['password1'].label = _('Password')
        self.fields['password2'].label = _('Confirm Password')
        self.fields['full_name'].widget.attrs['autocomplete'] = 'name'
        self.fields['email'].widget.attrs['autocomplete'] = 'email'
        for name in ('password1', 'password2'):
            self.fields[name].widget.attrs.update(autocomplete='new-password',
                **{'aria-describedby': 'registration-' + name + '-errors' + (' password-requirements' if name == 'password1' else '')})
        if not self.is_bound:
            from .models import normalize_language
            from django.utils.translation import get_language
            self.initial['preferred_language'] = normalize_language(get_language())

    def clean_preferred_language(self):
        from .models import normalize_language
        from django.utils.translation import get_language
        return self.cleaned_data.get('preferred_language') or normalize_language(get_language())

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(_("An account with this email address already exists."))
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        names = self.cleaned_data["full_name"].strip().split(maxsplit=1)
        user.first_name = names[0]
        user.last_name = names[1] if len(names) > 1 else ""
        user.role = User.Role.FARMER
        if commit:
            user.save()
        return user


class EmailAuthenticationForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user_cache = None

    def clean(self):
        from django.contrib.auth import authenticate

        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")
        if email and password:
            self.user_cache = authenticate(
                self.request, email=email.strip().lower(), password=password
            )
            if self.user_cache is None:
                raise ValidationError(_("Enter a valid email address and password."))
            if not self.user_cache.is_active:
                raise ValidationError(_("This account is inactive."))
        return cleaned_data

    def get_user(self):
        return self.user_cache

class FarmerAccountForm(forms.ModelForm):
    full_name = forms.CharField(max_length=300,label=_("Full Name"),widget=forms.TextInput(attrs={'autocomplete':'name'}))

    class Meta:
        model = User
        fields = ("full_name", "email")
        labels = {'email':_('Email Address')}
        widgets = {'email':forms.EmailInput(attrs={'autocomplete':'email'})}

    def clean_full_name(self):
        value=self.cleaned_data['full_name'].strip()
        parts=value.split(maxsplit=1)
        limit=User._meta.get_field('first_name').max_length
        if any(len(part)>limit for part in parts):
            raise ValidationError(_('Each part of the name must be %(limit)s characters or fewer.'),params={'limit':limit})
        return value

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["full_name"].initial = f"{self.instance.first_name} {self.instance.last_name}".strip()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError(_("An account with this email address already exists."))
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        names = self.cleaned_data["full_name"].strip().split(maxsplit=1)
        user.first_name = names[0]
        user.last_name = names[1] if len(names) > 1 else ""
        if commit:
            user.save(update_fields=['first_name','last_name','email']) if user.pk else user.save()
        return user


class FarmerLocationForm(StructuredLocationMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("farm_name", "country", "region", "subcounty", "ward", "town", "locality")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ("country",):
            self.fields[field_name].required = True


class SettingsPreferencesForm(forms.Form):
    language=forms.ChoiceField(label=_('Preferred language'),choices=[('en',_('English')),('sw',_('Swahili')),('am',_('Amharic'))],widget=forms.RadioSelect)
