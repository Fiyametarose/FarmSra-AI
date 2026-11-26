# Production code reference and source tree

Current local source, 26 November 2026. Companion to [the study guide](CODEBASE_STUDY_GUIDE.md). Module descriptions are human-reviewed. Signatures/ranges, return expressions and call names below are extracted from current Python ASTs; they are not replacement implementations. A return expression describes source syntax rather than a guaranteed runtime type. Caller hints resolve imports/local names approximately; Django URL callbacks, decorators, model/form hooks, templates, aliases and mocked functions require manual review. Absence of a static caller never proves dead code. Nested local functions are listed only in the ignored JSON inventory; class methods are included here.

## config

### [config/__init__.py](../../config/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [config/asgi.py](../../config/asgi.py)

ASGI deployment entry point; exports the configured Django application.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [config/settings.py](../../config/settings.py)

Environment-driven Django wiring: PostgreSQL, email, storage roots, localization, provider limits and the single configurable provisional-confidence threshold. It configures dependencies rather than running inference or issuing advice.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [config/urls.py](../../config/urls.py)

Root URL composition, authentication endpoints, language switching and app route inclusion. Media handling is development-only; protected diagnosis images use application views.

Cross-app imports (including guarded/lazy imports): `users`.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [config/wsgi.py](../../config/wsgi.py)

WSGI deployment entry point; exports the configured Django application.

No locally defined public function/class; active through imports, configuration or framework discovery.


## users

### [users/__init__.py](../../users/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [users/admin.py](../../users/admin.py)

Administrator management of users and role-specific identity settings.

- `class UserAdmin(BaseUserAdmin)` — [users/admin.py:9](../../users/admin.py#L9) (through line 63).

### [users/apps.py](../../users/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class UsersConfig(AppConfig)` — [users/apps.py:4](../../users/apps.py#L4) (through line 6).

### [users/backends.py](../../users/backends.py)

Case-insensitive email/password authentication and inactive/local-demo access restrictions. This is the authentication boundary, separate from per-record authorization.

- `class EmailBackend(ModelBackend)` — [users/backends.py:6](../../users/backends.py#L6) (through line 24).
  Static call hints: [users/tests/test_demo_profiles.py:116](../../users/tests/test_demo_profiles.py#L116).
- `user_can_authenticate(self, user)` — [users/backends.py:7](../../users/backends.py#L7) (through line 9).
  Return expression(s): `super().user_can_authenticate(user) and (not (not settings.DEBUG and user.is_local_demo))`.
- `authenticate(self, request, username=None, email=None, password=None, **kwargs)` — [users/backends.py:11](../../users/backends.py#L11) (through line 24).
  Return expression(s): `None`; `user`.
  Storage/provider/transaction call names: `User.objects.get`.

### [users/demo.py](../../users/demo.py)

Explicit local demonstration provisioning and report generation. It uses real models/inference where enabled and must never run implicitly during normal requests.

Cross-app imports (including guarded/lazy imports): `advisory`, `crops`, `diagnoses`, `expert_reviews`, `notifications`, `weather`.

- `write_json(path, value)` — [users/demo.py:28](../../users/demo.py#L28) (through line 40).
  No explicit return; inspect side effects/framework hook contract.
  Static call hints: [scripts/browser/check_demo_profiles.py:279](../../scripts/browser/check_demo_profiles.py#L279), [scripts/browser/check_demo_setup.py:151](../../scripts/browser/check_demo_setup.py#L151), [users/demo.py:89](../../users/demo.py#L89), [users/demo.py:567](../../users/demo.py#L567), [users/demo.py:647](../../users/demo.py#L647), [users/management/commands/seed_demo.py:41](../../users/management/commands/seed_demo.py#L41).
- `class DemoSetup()` — [users/demo.py:43](../../users/demo.py#L43) (through line 648).
  Static call hints: [scripts/browser/check_demo_profiles.py:36](../../scripts/browser/check_demo_profiles.py#L36), [scripts/browser/check_demo_setup.py:33](../../scripts/browser/check_demo_setup.py#L33), [users/management/commands/seed_demo.py:26](../../users/management/commands/seed_demo.py#L26), [users/tests/test_demo.py:60](../../users/tests/test_demo.py#L60), [users/tests/test_demo.py:82](../../users/tests/test_demo.py#L82), [users/tests/test_demo.py:95](../../users/tests/test_demo.py#L95).
- `__init__(self, config_path)` — [users/demo.py:44](../../users/demo.py#L44) (through line 50).
  No explicit return; inspect side effects/framework hook contract.
- `guard(self)` — [users/demo.py:52](../../users/demo.py#L52) (through line 76).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `User.objects.filter(email__iexact=row['email']).first`, `User.objects.filter`.
- `require_backup(self)` — [users/demo.py:78](../../users/demo.py#L78) (through line 85).
  No explicit return; inspect side effects/framework hook contract.
- `save_ledger(self)` — [users/demo.py:87](../../users/demo.py#L87) (through line 89).
  No explicit return; inspect side effects/framework hook contract.
- `signature(obj)` — [users/demo.py:92](../../users/demo.py#L92) (through line 95).
  Return expression(s): `{field: str(getattr(obj, field)) for field in fields if hasattr(obj, field)}`.
- `remember(self, key, obj)` — [users/demo.py:97](../../users/demo.py#L97) (through line 100).
  Return expression(s): `obj`.
  Storage/provider/transaction call names: `self.save_ledger`.
- `lookup(self, key)` — [users/demo.py:102](../../users/demo.py#L102) (through line 118).
  Return expression(s): `obj`; `None`.
  Storage/provider/transaction call names: `apps.get_model(entry['model']).objects.filter(pk=entry['pk']).first`, `apps.get_model(entry['model']).objects.filter`.
- `identifier(self, key)` — [users/demo.py:120](../../users/demo.py#L120) (through line 121).
  Return expression(s): `uuid.uuid5(uuid.UUID(self.ledger['owner']), key)`.
- `locked(self)` — [users/demo.py:124](../../users/demo.py#L124) (through line 133).
  No explicit return; inspect side effects/framework hook contract.
- `preflight(self)` — [users/demo.py:135](../../users/demo.py#L135) (through line 152).
  Return expression(s): `assets`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter`.
- `client(self, user)` — [users/demo.py:154](../../users/demo.py#L154) (through line 162).
  Return expression(s): `self.clients[user.pk]`.
  Storage/provider/transaction call names: `client.login`.
- `post(self, user, route, args, data)` — [users/demo.py:164](../../users/demo.py#L164) (through line 167).
  No explicit return; inspect side effects/framework hook contract.
- `apply(self)` — [users/demo.py:169](../../users/demo.py#L169) (through line 187).
  Return expression(s): `self.summary()`.
  Storage/provider/transaction call names: `self.save_ledger`, `client.logout`.
- `accounts(self)` — [users/demo.py:189](../../users/demo.py#L189) (through line 211).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `transaction.atomic`, `ExpertProfile.objects.get_or_create`, `user.save`.
- `validate_profiles(self)` — [users/demo.py:213](../../users/demo.py#L213) (through line 236).
  Return expression(s): `plans`; `[]`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(pk=row.get('profile_area_id'), active=True, selectable=True).first`, `AdministrativeArea.objects.filter(pk=row.get('administrative_subcounty_id'), active=True, division_name='Subcounty').first`, `AdministrativeArea.objects.filter`.
- `apply_profiles(self)` — [users/demo.py:238](../../users/demo.py#L238) (through line 250).
  Update only the six owned profiles, without touching any growing site.
  Return expression(s): `self.summary()`.
  Storage/provider/transaction call names: `client.logout`.
- `reconcile_profiles(self)` — [users/demo.py:252](../../users/demo.py#L252) (through line 317).
  Return expression(s): `None`.
  Storage/provider/transaction call names: `transaction.atomic`, `Group.objects.get_or_create`, `self.save_ledger`, `user.save`, `values.update`, `payload.update`.
- `farms_and_crops(self)` — [users/demo.py:319](../../users/demo.py#L319) (through line 359).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `AdministrativeArea.objects.get`, `form.save`, `item.save`, `user.save`.
- `cases(self, assets)` — [users/demo.py:361](../../users/demo.py#L361) (through line 400).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `form.save`, `self.save_ledger`, `data.update`.
- `observations_and_consultations(self)` — [users/demo.py:402](../../users/demo.py#L402) (through line 439).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `form.save`.
- `complete_consultations(self)` — [users/demo.py:441](../../users/demo.py#L441) (through line 488).
  Append approved scripted examples through authorized application routes.
  Return expression(s): `None`.
  Storage/provider/transaction call names: `self.save_ledger`.
- `reconcile_content(self)` — [users/demo.py:490](../../users/demo.py#L490) (through line 530).
  Apply explicitly approved text corrections only to ledger-owned rows.
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `self.save_ledger`, `transaction.atomic`, `obj.__class__.objects.filter(pk=obj.pk).update`, `obj.__class__.objects.filter`.
- `write_message_translations(self)` — [users/demo.py:532](../../users/demo.py#L532) (through line 569).
  Export only hash-bound, ledger-owned messages; never edit canonical text.
  Return expression(s): `None`.
  Storage/provider/transaction call names: `self.save_ledger`.
- `enqueue_advisories(self)` — [users/demo.py:571](../../users/demo.py#L571) (through line 581).
  Return expression(s): `self.summary()`.
  Storage/provider/transaction call names: `self.save_ledger`.
- `summary(self)` — [users/demo.py:583](../../users/demo.py#L583) (through line 595).
  Return expression(s): `result`.
  Storage/provider/transaction call names: `AdvisoryGenerationJob.objects.filter(pk__in=self.ledger['jobs'].values()).values`, `AdvisoryGenerationJob.objects.filter`.
- `cleanup(self, confirm)` — [users/demo.py:597](../../users/demo.py#L597) (through line 648).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `self.save_ledger`, `Farm.objects.filter(farmer_id__in=users).exclude(pk__in=farms).exists`, `Crop.objects.filter(farmer_id__in=users).exclude(pk__in=crops).exists`, `DiagnosisCase.objects.filter(farmer_id__in=users).exclude(pk__in=cases).exists`, `CaseFollowUp.objects.filter(diagnosis_id__in=cases).exclude(pk__in=ids(CaseFollowUp)).exists`, `ExpertReferral.objects.filter(diagnosis_id__in=cases).exclude(pk__in=ids(ExpertReferral)).exists`, `ExpertMessage.objects.filter(referral_id__in=ids(ExpertReferral)).exclude(pk__in=ids(ExpertMessage)).exists`, `ExpertReferral.objects.filter(assigned_expert_id__in=users).exclude(pk__in=ids(ExpertReferral)).exists`, `AIChatMessage.objects.filter(session__farmer_id__in=users).exclude(pk__in=ids(AIChatMessage)).exists`, `AdvisoryGenerationJob.objects.filter(diagnosis_id__in=cases, status='running').exists`.

### [users/forms.py](../../users/forms.py)

Farmer-only self-registration, password/consent validation, account editing, legacy location editing and preferences. ModelChoiceFields and model validation are not substitutes for view ownership checks.

Cross-app imports (including guarded/lazy imports): `weather`.

- `class UserCreationForm(BaseUserCreationForm)` — [users/forms.py:11](../../users/forms.py#L11) (through line 14).
- `class Meta(BaseUserCreationForm.Meta)` — [users/forms.py:12](../../users/forms.py#L12) (through line 14).
- `class UserChangeForm(BaseUserChangeForm)` — [users/forms.py:17](../../users/forms.py#L17) (through line 20).
- `class Meta(BaseUserChangeForm.Meta)` — [users/forms.py:18](../../users/forms.py#L18) (through line 20).
- `class FarmerRegistrationForm(BaseUserCreationForm)` — [users/forms.py:23](../../users/forms.py#L23) (through line 88).
  Static call hints: [users/tests/test_registration_ui.py:38](../../users/tests/test_registration_ui.py#L38), [users/views.py:72](../../users/views.py#L72).
- `class Meta()` — [users/forms.py:30](../../users/forms.py#L30) (through line 38).
- `__init__(self, *args, **kwargs)` — [users/forms.py:40](../../users/forms.py#L40) (through line 67).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `self.fields[name].widget.attrs.update`.
- `clean_preferred_language(self)` — [users/forms.py:69](../../users/forms.py#L69) (through line 72).
  Return expression(s): `self.cleaned_data.get('preferred_language') or normalize_language(get_language())`.
- `clean_email(self)` — [users/forms.py:74](../../users/forms.py#L74) (through line 78).
  Return expression(s): `email`.
  Storage/provider/transaction call names: `User.objects.filter(email__iexact=email).exists`, `User.objects.filter`.
- `save(self, commit=True)` — [users/forms.py:80](../../users/forms.py#L80) (through line 88).
  Return expression(s): `user`.
  Storage/provider/transaction call names: `super().save`, `user.save`.
- `class EmailAuthenticationForm(forms.Form)` — [users/forms.py:91](../../users/forms.py#L91) (through line 120).
- `__init__(self, request=None, *args, **kwargs)` — [users/forms.py:98](../../users/forms.py#L98) (through line 101).
  No explicit return; inspect side effects/framework hook contract.
- `clean(self)` — [users/forms.py:103](../../users/forms.py#L103) (through line 117).
  Return expression(s): `cleaned_data`.
- `get_user(self)` — [users/forms.py:119](../../users/forms.py#L119) (through line 120).
  Return expression(s): `self.user_cache`.
- `class FarmerAccountForm(forms.ModelForm)` — [users/forms.py:122](../../users/forms.py#L122) (through line 157).
  Static call hints: [expert_reviews/views.py:352](../../expert_reviews/views.py#L352), [users/views.py:97](../../users/views.py#L97).
- `class Meta()` — [users/forms.py:125](../../users/forms.py#L125) (through line 129).
- `clean_full_name(self)` — [users/forms.py:131](../../users/forms.py#L131) (through line 137).
  Return expression(s): `value`.
- `__init__(self, *args, **kwargs)` — [users/forms.py:139](../../users/forms.py#L139) (through line 142).
  No explicit return; inspect side effects/framework hook contract.
- `clean_email(self)` — [users/forms.py:144](../../users/forms.py#L144) (through line 148).
  Return expression(s): `email`.
  Storage/provider/transaction call names: `User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists`, `User.objects.filter(email__iexact=email).exclude`, `User.objects.filter`.
- `save(self, commit=True)` — [users/forms.py:150](../../users/forms.py#L150) (through line 157).
  Return expression(s): `user`.
  Storage/provider/transaction call names: `super().save`, `user.save`.
- `class FarmerLocationForm(StructuredLocationMixin, forms.ModelForm)` — [users/forms.py:160](../../users/forms.py#L160) (through line 168).
  Static call hints: [users/views.py:108](../../users/views.py#L108).
- `class Meta()` — [users/forms.py:161](../../users/forms.py#L161) (through line 163).
- `__init__(self, *args, **kwargs)` — [users/forms.py:165](../../users/forms.py#L165) (through line 168).
  No explicit return; inspect side effects/framework hook contract.
- `class SettingsPreferencesForm(forms.Form)` — [users/forms.py:171](../../users/forms.py#L171) (through line 172).
  Static call hints: [users/views.py:124](../../users/views.py#L124).

### [users/management/__init__.py](../../users/management/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [users/management/commands/__init__.py](../../users/management/commands/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [users/management/commands/seed_demo.py](../../users/management/commands/seed_demo.py)

Explicit guarded local-demo command; credentials/runtime evidence are private and are never application source.

- `class Command(BaseCommand)` — [users/management/commands/seed_demo.py:9](../../users/management/commands/seed_demo.py#L9) (through line 52).
- `add_arguments(self, parser)` — [users/management/commands/seed_demo.py:12](../../users/management/commands/seed_demo.py#L12) (through line 20).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [users/management/commands/seed_demo.py:22](../../users/management/commands/seed_demo.py#L22) (through line 52).
  No explicit return; inspect side effects/framework hook contract.

### [users/managers.py](../../users/managers.py)

User and superuser construction, email normalization and administrator constraints. Password hashing remains Django-owned.

- `class UserManager(BaseUserManager)` — [users/managers.py:4](../../users/managers.py#L4) (through line 30).
- `create_user(self, email, password=None, **extra_fields)` — [users/managers.py:7](../../users/managers.py#L7) (through line 15).
  Return expression(s): `user`.
  Storage/provider/transaction call names: `user.save`.
- `create_superuser(self, email, password=None, **extra_fields)` — [users/managers.py:17](../../users/managers.py#L17) (through line 30).
  Return expression(s): `self.create_user(email, password, **extra_fields)`.

### [users/models.py](../../users/models.py)

Email-based user identity, roles, language preference and legacy profile location fields. Profile residence/legacy farm information is not a replacement for a diagnosis growing-location snapshot.

Cross-app imports (including guarded/lazy imports): `weather`.

- `normalize_language(code)` — [users/models.py:10](../../users/models.py#L10) (through line 12).
  Return expression(s): `base if base in User.Language.values else User.Language.ENGLISH.value`.
  Static call hints: [advisory/views.py:39](../../advisory/views.py#L39), [advisory/views.py:75](../../advisory/views.py#L75), [advisory/views.py:104](../../advisory/views.py#L104), [advisory/views.py:280](../../advisory/views.py#L280), [advisory/views.py:264](../../advisory/views.py#L264), [advisory/views.py:323](../../advisory/views.py#L323).
- `class User(AbstractUser, RegisteredCoordinates)` — [users/models.py:15](../../users/models.py#L15) (through line 97).
  Static call hints: [users/demo.py:76](../../users/demo.py#L76).
- `class Role(models.TextChoices)` — [users/models.py:20](../../users/models.py#L20) (through line 23).
- `class Country(models.TextChoices)` — [users/models.py:25](../../users/models.py#L25) (through line 27).
- `class Language(models.TextChoices)` — [users/models.py:29](../../users/models.py#L29) (through line 32).
- `class Meta()` — [users/models.py:52](../../users/models.py#L52) (through line 59).
- `clean(self)` — [users/models.py:61](../../users/models.py#L61) (through line 63).
  No explicit return; inspect side effects/framework hook contract.
- `is_local_demo(self)` — [users/models.py:66](../../users/models.py#L66) (through line 67).
  Return expression(s): `bool(self.pk and self.groups.filter(name=self.LOCAL_DEMO_GROUP).exists())`.
- `profile_location(self)` — [users/models.py:70](../../users/models.py#L70) (through line 84).
  Display profile geography independently of registered growing sites.
  Return expression(s): `' → '.join([node.name for node in chain if node.level] + [self.get_country_display()])`; `self.farm_location`; `'; '.join([*parts, self.get_country_display()])`.
- `farm_location(self)` — [users/models.py:87](../../users/models.py#L87) (through line 91).
  Return expression(s): `', '.join((part for part in parts if part))`.
- `get_country_display(self)` — [users/models.py:93](../../users/models.py#L93) (through line 94).
  Return expression(s): `self.country_name or dict(self.Country.choices).get(self.country, self.country)`.
- `__str__(self)` — [users/models.py:96](../../users/models.py#L96) (through line 97).
  Return expression(s): `self.email`.

### [users/views.py](../../users/views.py)

Registration/login/logout, role home routing and protected account/preference settings. preferences_page is shared by role-protected entry points; it is not independently exposed as a URL.

Cross-app imports (including guarded/lazy imports): `crops`.

Direct render/load references: `users/register.html`, `users/settings_account.html`, `users/settings_location.html`, `users/settings_notifications.html`, `users/settings_preferences.html`, `users/welcome.html`, `users/workspace_unavailable.html`.

- `farmer_required(view_func)` — [users/views.py:17](../../users/views.py#L17) (through line 23).
  Return expression(s): `wrapped`; `view_func(request, *args, **kwargs)`.
- `role_home_name(user)` — [users/views.py:24](../../users/views.py#L24) (through line 31).
  Return expression(s): `'workspace-unavailable'`; `'dashboard'`; `'expert-dashboard'`; `'admin:index'`.
  Static call hints: [users/views.py:36](../../users/views.py#L36), [users/views.py:46](../../users/views.py#L46), [users/views.py:71](../../users/views.py#L71).
- `welcome(request)` — [users/views.py:34](../../users/views.py#L34) (through line 37).
  Return expression(s): `render(request, 'users/welcome.html')`; `redirect(role_home_name(request.user))`.
- `class FarmSraLoginView(LoginView)` — [users/views.py:40](../../users/views.py#L40) (through line 51).
- `get_success_url(self)` — [users/views.py:45](../../users/views.py#L45) (through line 46).
  Return expression(s): `reverse(role_home_name(self.request.user))`.
- `form_valid(self, form)` — [users/views.py:48](../../users/views.py#L48) (through line 51).
  Return expression(s): `response`.
- `set_language(request)` — [users/views.py:55](../../users/views.py#L55) (through line 62).
  Return expression(s): `response`.
  Storage/provider/transaction call names: `request.user.save`.
- `class FarmSraLogoutView(LogoutView)` — [users/views.py:65](../../users/views.py#L65) (through line 66).
- `register(request)` — [users/views.py:69](../../users/views.py#L69) (through line 81).
  Return expression(s): `render(request, 'users/register.html', {'form': form})`; `redirect(role_home_name(request.user))`; `response`.
  Storage/provider/transaction call names: `form.save`, `user.save`.
- `workspace_unavailable(request)` — [users/views.py:84](../../users/views.py#L84) (through line 93).
  Return expression(s): `render(request, 'users/workspace_unavailable.html', status=503)`; `redirect('login')`; `redirect('dashboard')`; `redirect('expert-dashboard')`; `redirect('admin:index')`.
- `settings_account(request)` — [users/views.py:96](../../users/views.py#L96) (through line 102).
  Return expression(s): `render(request, 'users/settings_account.html', {'form': form})`; `redirect('settings-account')`.
  Storage/provider/transaction call names: `form.save`.
- `settings_location(request)` — [users/views.py:105](../../users/views.py#L105) (through line 114).
  Return expression(s): `render(request, 'users/settings_location.html', {'form': form})`; `redirect('farm-list')`.
  Storage/provider/transaction call names: `form.save`.
- `settings_preferences(request)` — [users/views.py:118](../../users/views.py#L118) (through line 119).
  Return expression(s): `preferences_page(request, 'settings-preferences')`.
- `preferences_page(request, route_name)` — [users/views.py:122](../../users/views.py#L122) (through line 133).
  Return expression(s): `render(request, 'users/settings_preferences.html', {'form': form})`; `response`.
  Storage/provider/transaction call names: `request.user.save`.
  Static call hints: [expert_reviews/views.py:378](../../expert_reviews/views.py#L378), [users/views.py:119](../../users/views.py#L119).
- `settings_notifications(request)` — [users/views.py:137](../../users/views.py#L137) (through line 138).
  Return expression(s): `render(request, 'users/settings_notifications.html')`.

## crops

### [crops/__init__.py](../../crops/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [crops/admin.py](../../crops/admin.py)

Standard Django admin discovery scaffold. Its small size is not a reason to invent an abstraction or relocate it.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [crops/apps.py](../../crops/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class CropsConfig(AppConfig)` — [crops/apps.py:4](../../crops/apps.py#L4) (through line 6).

### [crops/farms.py](../../crops/farms.py)

Explicit compatibility bridge from a saved legacy user profile into its is_profile Farm record. It has one meaningful update_or_create operation and is not a geographic lookup or ownership inference.

- `sync_profile_farm(user)` — [crops/farms.py:4](../../crops/farms.py#L4) (through line 10).
  Copy an explicitly saved profile; never infer crop ownership from a town name.
  Return expression(s): `farm`.
  Storage/provider/transaction call names: `values.update`, `Farm.objects.update_or_create`.
  Static call hints: [crops/management/commands/bootstrap_farms.py:15](../../crops/management/commands/bootstrap_farms.py#L15), [users/views.py:112](../../users/views.py#L112), [weather/views.py:161](../../weather/views.py#L161).

### [crops/forms.py](../../crops/forms.py)

Owner-scoped active-farm choices, crop species/date checks and dropdown-only farm registration through AdministrativeLocationMixin. Crop location is referenced through its farm, not duplicated by normal registration.

Cross-app imports (including guarded/lazy imports): `weather`.

- `class CropForm(forms.ModelForm)` — [crops/forms.py:6](../../crops/forms.py#L6) (through line 49).
  Static call hints: [crops/tests/test_management.py:38](../../crops/tests/test_management.py#L38), [crops/tests/test_management.py:84](../../crops/tests/test_management.py#L84), [crops/views.py:61](../../crops/views.py#L61), [crops/views.py:80](../../crops/views.py#L80), [users/demo.py:352](../../users/demo.py#L352), [weather/tests/test_farm_registration.py:106](../../weather/tests/test_farm_registration.py#L106).
- `class Meta()` — [crops/forms.py:7](../../crops/forms.py#L7) (through line 14).
- `__init__(self, *args, farmer=None, **kwargs)` — [crops/forms.py:16](../../crops/forms.py#L16) (through line 26).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `Farm.objects.filter`, `Farm.objects.none`.
- `save(self, commit=True)` — [crops/forms.py:28](../../crops/forms.py#L28) (through line 34).
  Return expression(s): `crop`.
  Storage/provider/transaction call names: `super().save`, `crop.save`.
- `clean_species(self)` — [crops/forms.py:36](../../crops/forms.py#L36) (through line 41).
  Return expression(s): `species`.
- `clean_planting_date(self)` — [crops/forms.py:43](../../crops/forms.py#L43) (through line 49).
  Return expression(s): `planting_date`.
- `class FarmForm(AdministrativeLocationMixin, forms.ModelForm)` — [crops/forms.py:52](../../crops/forms.py#L52) (through line 61).
  Static call hints: [crops/views.py:97](../../crops/views.py#L97), [scripts/maintenance/verify_nationwide_geography.py:131](../../scripts/maintenance/verify_nationwide_geography.py#L131), [scripts/maintenance/verify_nationwide_geography.py:143](../../scripts/maintenance/verify_nationwide_geography.py#L143), [scripts/maintenance/verify_nationwide_geography.py:154](../../scripts/maintenance/verify_nationwide_geography.py#L154), [scripts/maintenance/verify_nationwide_geography.py:160](../../scripts/maintenance/verify_nationwide_geography.py#L160), [scripts/maintenance/verify_nationwide_geography.py:120](../../scripts/maintenance/verify_nationwide_geography.py#L120).
- `class Meta()` — [crops/forms.py:53](../../crops/forms.py#L53) (through line 55).
- `clean_name(self)` — [crops/forms.py:57](../../crops/forms.py#L57) (through line 61).
  Return expression(s): `value`.

### [crops/management/__init__.py](../../crops/management/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [crops/management/commands/__init__.py](../../crops/management/commands/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [crops/management/commands/audit_crop_registrations.py](../../crops/management/commands/audit_crop_registrations.py)

Read-only registration consistency counts/reporting; does not silently reassign crops.

Cross-app imports (including guarded/lazy imports): `diagnoses`.

- `class Command(BaseCommand)` — [crops/management/commands/audit_crop_registrations.py:9](../../crops/management/commands/audit_crop_registrations.py#L9) (through line 26).
- `add_arguments(self, parser)` — [crops/management/commands/audit_crop_registrations.py:12](../../crops/management/commands/audit_crop_registrations.py#L12) (through line 13).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [crops/management/commands/audit_crop_registrations.py:15](../../crops/management/commands/audit_crop_registrations.py#L15) (through line 26).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `Farm.objects.all`, `Crop.objects.all`, `DiagnosisCase.objects.all`.

### [crops/management/commands/bootstrap_farms.py](../../crops/management/commands/bootstrap_farms.py)

Explicit compatibility migration tool for profile farms; not a startup signal or implicit request write.

Cross-app imports (including guarded/lazy imports): `users`.

- `class Command(BaseCommand)` — [crops/management/commands/bootstrap_farms.py:6](../../crops/management/commands/bootstrap_farms.py#L6) (through line 17).
- `handle(self, *args, **options)` — [crops/management/commands/bootstrap_farms.py:9](../../crops/management/commands/bootstrap_farms.py#L9) (through line 17).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `User.objects.filter`.

### [crops/models.py](../../crops/models.py)

Farmer-owned Farm and Crop records, species/date validation, archive state and farm relationships. One farm supports multiple crops; historical cases are not deleted by archiving.

Cross-app imports (including guarded/lazy imports): `weather`.

- `class Farm(RegisteredCoordinates)` — [crops/models.py:8](../../crops/models.py#L8) (through line 30).
  Static call hints: [crops/views.py:96](../../crops/views.py#L96), [scripts/maintenance/verify_nationwide_geography.py:131](../../scripts/maintenance/verify_nationwide_geography.py#L131), [scripts/maintenance/verify_nationwide_geography.py:143](../../scripts/maintenance/verify_nationwide_geography.py#L143), [scripts/maintenance/verify_nationwide_geography.py:154](../../scripts/maintenance/verify_nationwide_geography.py#L154), [scripts/maintenance/verify_nationwide_geography.py:160](../../scripts/maintenance/verify_nationwide_geography.py#L160), [scripts/maintenance/verify_nationwide_geography.py:120](../../scripts/maintenance/verify_nationwide_geography.py#L120).
- `class Meta()` — [crops/models.py:24](../../crops/models.py#L24) (through line 27).
- `__str__(self)` — [crops/models.py:29](../../crops/models.py#L29) (through line 30).
  Return expression(s): `self.name or self.location or str(self.pk)`.
- `class Crop(RegisteredCoordinates)` — [crops/models.py:32](../../crops/models.py#L32) (through line 72).
  Static call hints: [crops/views.py:62](../../crops/views.py#L62), [users/demo.py:351](../../users/demo.py#L351).
- `class Species(models.TextChoices)` — [crops/models.py:43](../../crops/models.py#L43) (through line 46).
- `class Status(models.TextChoices)` — [crops/models.py:48](../../crops/models.py#L48) (through line 50).
- `class Meta()` — [crops/models.py:67](../../crops/models.py#L67) (through line 69).
- `__str__(self)` — [crops/models.py:71](../../crops/models.py#L71) (through line 72).
  Return expression(s): `f'{self.name} ({self.get_species_display()})'`.

### [crops/urls.py](../../crops/urls.py)

Named URL routing for this app; Django resolves these callbacks dynamically. Route names are compatibility contracts and were retained.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [crops/views.py](../../crops/views.py)

Farmer-scoped farm/crop CRUD, filtering, archive/restore and safe deletion. Saves redirect to current owner lists; farm deletion archives when crop history must be retained.

Cross-app imports (including guarded/lazy imports): `users`.

Direct render/load references: `crops/archive_confirm.html`, `crops/crop_detail.html`, `crops/crop_form.html`, `crops/crop_list.html`, `crops/crop_restore_confirm.html`, `crops/farm_delete_confirm.html`, `crops/farm_form.html`, `crops/farm_list.html`.

- `farmer_required(view_func)` — [crops/views.py:16](../../crops/views.py#L16) (through line 22).
  Return expression(s): `wrapped`; `view_func(request, *args, **kwargs)`.
- `owned_crop(request, crop_id)` — [crops/views.py:24](../../crops/views.py#L24) (through line 25).
  Return expression(s): `get_object_or_404(Crop, id=crop_id, farmer=request.user)`.
  Static call hints: [crops/views.py:73](../../crops/views.py#L73), [crops/views.py:79](../../crops/views.py#L79), [crops/views.py:121](../../crops/views.py#L121), [crops/views.py:132](../../crops/views.py#L132).
- `selected_owned_farm(request, active=False)` — [crops/views.py:28](../../crops/views.py#L28) (through line 35).
  Return expression(s): `None`; `get_object_or_404(Farm, pk=value, farmer=request.user, **{'archived_at__isnull': True} if active else {})`.
  Static call hints: [crops/views.py:40](../../crops/views.py#L40), [crops/views.py:60](../../crops/views.py#L60).
- `crop_list(request)` — [crops/views.py:38](../../crops/views.py#L38) (through line 56).
  Return expression(s): `render(request, 'crops/crop_list.html', {'crops': crops, 'farms': request.user.farms.all(), 'selected_farm': farm, 'selected_species': species, 'selected_state'`; `HttpResponseBadRequest(_('Select a valid crop species.'))`; `HttpResponseBadRequest(_('Select a valid registration status.'))`.
- `crop_add(request)` — [crops/views.py:59](../../crops/views.py#L59) (through line 69).
  Return expression(s): `render(request, 'crops/crop_form.html', {'form': form, 'is_edit': False})`; `redirect('crop-list')`.
  Storage/provider/transaction call names: `form.save`, `crop.save`.
- `crop_detail(request, crop_id)` — [crops/views.py:72](../../crops/views.py#L72) (through line 75).
  Return expression(s): `render(request, 'crops/crop_detail.html', {'crop': crop, 'diagnoses': diagnoses})`.
- `crop_edit(request, crop_id)` — [crops/views.py:78](../../crops/views.py#L78) (through line 85).
  Return expression(s): `render(request, 'crops/crop_form.html', {'form': form, 'is_edit': True, 'crop': crop})`; `redirect('crop-list')`.
  Storage/provider/transaction call names: `form.save`.
- `farm_list(request)` — [crops/views.py:89](../../crops/views.py#L89) (through line 91).
  Return expression(s): `render(request, 'crops/farm_list.html', {'farms': farms})`.
- `farm_edit(request, farm_id=None)` — [crops/views.py:95](../../crops/views.py#L95) (through line 104).
  Return expression(s): `render(request, 'crops/farm_form.html', {'form': form, 'farm': farm, 'is_edit': bool(farm_id), 'return_to_crop': request.GET.get('return_to') == 'crop'})`; `redirect('farm-list')`; `redirect(reverse('crop-add') + '?' + urlencode({'farm': saved.pk}))`.
  Storage/provider/transaction call names: `form.save`.
- `farm_archive(request, farm_id)` — [crops/views.py:108](../../crops/views.py#L108) (through line 116).
  Return expression(s): `render(request, 'crops/archive_confirm.html', {'object': farm, 'is_farm': True})`; `redirect('farm-list')`.
  Storage/provider/transaction call names: `transaction.atomic`, `farm.save`, `farm.crops.filter(farmer=request.user, archived_at__isnull=True).update`.
- `crop_archive(request, crop_id)` — [crops/views.py:120](../../crops/views.py#L120) (through line 127).
  Return expression(s): `render(request, 'crops/archive_confirm.html', {'object': crop})`; `redirect('crop-list')`.
  Storage/provider/transaction call names: `crop.save`.
- `crop_restore(request, crop_id)` — [crops/views.py:131](../../crops/views.py#L131) (through line 141).
  Return expression(s): `render(request, 'crops/crop_restore_confirm.html', {'crop': crop})`; `redirect('crop-list')`; `redirect('crop-edit', crop_id=crop.pk)`.
  Storage/provider/transaction call names: `crop.save`.
- `farm_delete(request, farm_id)` — [crops/views.py:145](../../crops/views.py#L145) (through line 159).
  Return expression(s): `render(request, 'crops/farm_delete_confirm.html', {'farm': farm, 'has_crops': farm.crops.exists()})`; `redirect('farm-list')`.
  Storage/provider/transaction call names: `transaction.atomic`, `Farm.objects.select_for_update().get`, `farm.save`, `farm.crops.filter(farmer=request.user, archived_at__isnull=True).update`, `farm.delete`, `Farm.objects.select_for_update`.

## diagnoses

### [diagnoses/__init__.py](../../diagnoses/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [diagnoses/admin.py](../../diagnoses/admin.py)

Django administrator discovery/registration for diagnosis records.

- `class DiagnosisCaseAdmin(admin.ModelAdmin)` — [diagnoses/admin.py:7](../../diagnoses/admin.py#L7) (through line 11).

### [diagnoses/apps.py](../../diagnoses/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class DiagnosesConfig(AppConfig)` — [diagnoses/apps.py:4](../../diagnoses/apps.py#L4) (through line 6).

### [diagnoses/followups.py](../../diagnoses/followups.py)

Idempotent observation saves and explicit reassessment orchestration, including storage rollback cleanup. These two workflows intentionally have different cleanup/reference guarantees.

Cross-app imports (including guarded/lazy imports): `advisory`, `users`, `weather`.

- `save_follow_up_observation(case, observation)` — [diagnoses/followups.py:16](../../diagnoses/followups.py#L16) (through line 56).
  Serialize submissions and reserve the token before writing an optional photo.
  Return expression(s): `(observation, True)`; `(existing, False)`.
  Storage/provider/transaction call names: `transaction.atomic`, `DiagnosisCase.objects.select_for_update().get`, `observation.save`, `storage.get_available_name`, `storage.save`, `DiagnosisCase.objects.select_for_update`, `storage.delete`.
  Static call hints: [diagnoses/views.py:289](../../diagnoses/views.py#L289), [users/demo.py:419](../../users/demo.py#L419).
- `class ReassessmentUnavailable(Exception)` — [diagnoses/followups.py:59](../../diagnoses/followups.py#L59) (through line 60).
- `request_reassessment(follow_up_id, farmer)` — [diagnoses/followups.py:63](../../diagnoses/followups.py#L63) (through line 143).
  Explicitly reassess a case from one follow-up.
  Return expression(s): `(follow_up, new_case, job)`; `(follow_up, follow_up.reassessment, None)`.
  Storage/provider/transaction call names: `CaseFollowUp.objects.filter(pk=follow_up_id, diagnosis__farmer=farmer, reassessment_requested_at__isnull=True, diagnosis__parent_case__isnull=True, diagnosis__status=DiagnosisCase.Status.COMPLETED).select_related('diagnosis', 'diagnosis__farmer', 'diagnosis__registered_crop').first`, `CaseFollowUp.objects.filter(pk=follow_up_id, diagnosis__farmer=farmer, reassessment_requested_at__isnull=True, diagnosis__parent_case__isnull=True, diagnosis__status=DiagnosisCase.Status.COMPLETED).select_related`, `transaction.atomic`, `CaseFollowUp.objects.select_for_update().select_related('diagnosis').get`, `follow_up.save`, `new_case.save`, `storage.get_available_name`, `storage.save`, `CaseFollowUp.objects.filter`, `CaseFollowUp.objects.select_for_update().select_related`.
  Static call hints: [diagnoses/tests/test_reassessment_storage.py:55](../../diagnoses/tests/test_reassessment_storage.py#L55), [diagnoses/tests/test_reassessment_storage.py:65](../../diagnoses/tests/test_reassessment_storage.py#L65), [diagnoses/tests/test_reassessment_storage.py:74](../../diagnoses/tests/test_reassessment_storage.py#L74), [diagnoses/tests/test_reassessment_storage.py:71](../../diagnoses/tests/test_reassessment_storage.py#L71), [diagnoses/tests/test_reassessment_storage.py:80](../../diagnoses/tests/test_reassessment_storage.py#L80), [diagnoses/tests/test_reassessment_storage.py:89](../../diagnoses/tests/test_reassessment_storage.py#L89).

### [diagnoses/forms.py](../../diagnoses/forms.py)

Shared secure image validation, optional crop association, owner/species checks, optional standalone administrative selection and follow-up validation. The upload location snapshot is captured once at registration.

Cross-app imports (including guarded/lazy imports): `crops`, `weather`.

- `validate_crop_image(upload)` — [diagnoses/forms.py:18](../../diagnoses/forms.py#L18) (through line 39).
  Return expression(s): `upload`.
  Static call hints: [diagnoses/forms.py:126](../../diagnoses/forms.py#L126), [diagnoses/forms.py:161](../../diagnoses/forms.py#L161).
- `class DiagnosisUploadForm(forms.ModelForm)` — [diagnoses/forms.py:42](../../diagnoses/forms.py#L42) (through line 126).
  Static call hints: [crops/tests/test_management.py:143](../../crops/tests/test_management.py#L143), [diagnoses/tests/test_crops_integration.py:18](../../diagnoses/tests/test_crops_integration.py#L18), [diagnoses/tests/test_crops_integration.py:24](../../diagnoses/tests/test_crops_integration.py#L24), [diagnoses/tests/test_crops_integration.py:34](../../diagnoses/tests/test_crops_integration.py#L34), [diagnoses/tests/test_crops_integration.py:44](../../diagnoses/tests/test_crops_integration.py#L44), [diagnoses/tests/test_crops_integration.py:54](../../diagnoses/tests/test_crops_integration.py#L54).
- `class Meta()` — [diagnoses/forms.py:46](../../diagnoses/forms.py#L46) (through line 53).
- `__init__(self, *args, farmer=None, crop_species=None, **kwargs)` — [diagnoses/forms.py:55](../../diagnoses/forms.py#L55) (through line 72).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `Crop.objects.none`, `AdministrativeArea.objects.filter`, `AdministrativeArea.objects.none`.
- `location_config(self)` — [diagnoses/forms.py:75](../../diagnoses/forms.py#L75) (through line 80).
  Return expression(s): `{'country': self['country'].value(), 'chain': [p.pk for p in node.ancestors() if p.level] if node else [], 'hierarchies': getattr(settings, 'FARM_ADMIN_HIERARCH`.
- `selected_crop(self)` — [diagnoses/forms.py:83](../../diagnoses/forms.py#L83) (through line 88).
  Return expression(s): `self.fields['registered_crop'].queryset.filter(pk=value).first() if value else None`; `None`.
- `selected_location_summary(self)` — [diagnoses/forms.py:91](../../diagnoses/forms.py#L91) (through line 94).
  Return expression(s): `crop_location_name(crop) if crop else ''`.
- `clean(self)` — [diagnoses/forms.py:96](../../diagnoses/forms.py#L96) (through line 111).
  Return expression(s): `values`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(country_code=country, level=0, active=True).exists`, `AdministrativeArea.objects.filter`.
- `save(self, commit=True)` — [diagnoses/forms.py:113](../../diagnoses/forms.py#L113) (through line 123).
  Return expression(s): `case`.
  Storage/provider/transaction call names: `super().save`, `case.save`.
- `clean_image(self)` — [diagnoses/forms.py:125](../../diagnoses/forms.py#L125) (through line 126).
  Return expression(s): `validate_crop_image(self.cleaned_data['image'])`.
- `class CaseFollowUpForm(forms.ModelForm)` — [diagnoses/forms.py:129](../../diagnoses/forms.py#L129) (through line 173).
  Static call hints: [diagnoses/tests/test_followup_interface.py:69](../../diagnoses/tests/test_followup_interface.py#L69), [diagnoses/views.py:255](../../diagnoses/views.py#L255), [diagnoses/views.py:275](../../diagnoses/views.py#L275), [users/demo.py:413](../../users/demo.py#L413).
- `class Meta()` — [diagnoses/forms.py:133](../../diagnoses/forms.py#L133) (through line 146).
- `__init__(self, *args, **kwargs)` — [diagnoses/forms.py:148](../../diagnoses/forms.py#L148) (through line 157).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `self.fields['condition'].error_messages.update`.
- `clean_image(self)` — [diagnoses/forms.py:159](../../diagnoses/forms.py#L159) (through line 161).
  Return expression(s): `validate_crop_image(upload) if upload else None`.
- `clean_observed_at(self)` — [diagnoses/forms.py:163](../../diagnoses/forms.py#L163) (through line 167).
  Return expression(s): `observed_at`.
- `clean(self)` — [diagnoses/forms.py:169](../../diagnoses/forms.py#L169) (through line 173).
  Return expression(s): `cleaned`.

### [diagnoses/inference.py](../../diagnoses/inference.py)

Cached loading of crop-specific Keras MobileNetV2 exports with label/metadata checks, RGB resizing, validated model probabilities and input-image hashing. It does not select farm weather or generate text.

- `class ModelUnavailableError(RuntimeError)` — [diagnoses/inference.py:13](../../diagnoses/inference.py#L13) (through line 14).
  Static call hints: [diagnoses/inference.py:48](../../diagnoses/inference.py#L48), [diagnoses/inference.py:56](../../diagnoses/inference.py#L56), [diagnoses/inference.py:64](../../diagnoses/inference.py#L64), [diagnoses/inference.py:80](../../diagnoses/inference.py#L80), [diagnoses/inference.py:86](../../diagnoses/inference.py#L86), [diagnoses/inference.py:53](../../diagnoses/inference.py#L53).
- `class InferenceError(RuntimeError)` — [diagnoses/inference.py:17](../../diagnoses/inference.py#L17) (through line 18).
  Static call hints: [diagnoses/inference.py:96](../../diagnoses/inference.py#L96), [diagnoses/inference.py:120](../../diagnoses/inference.py#L120), [diagnoses/inference.py:123](../../diagnoses/inference.py#L123), [diagnoses/inference.py:125](../../diagnoses/inference.py#L125), [diagnoses/inference.py:127](../../diagnoses/inference.py#L127), [diagnoses/inference.py:111](../../diagnoses/inference.py#L111).
- `class Prediction()` — [diagnoses/inference.py:22](../../diagnoses/inference.py#L22) (through line 27).
  Static call hints: [advisory/tests/test_workflow.py:134](../../advisory/tests/test_workflow.py#L134), [diagnoses/inference.py:129](../../diagnoses/inference.py#L129), [diagnoses/tests/test_followups.py:179](../../diagnoses/tests/test_followups.py#L179), [diagnoses/tests/test_optional_upload.py:118](../../diagnoses/tests/test_optional_upload.py#L118), [diagnoses/tests/test_processing.py:54](../../diagnoses/tests/test_processing.py#L54), [diagnoses/tests/test_processing.py:55](../../diagnoses/tests/test_processing.py#L55).
- `artifact_paths(crop)` — [diagnoses/inference.py:30](../../diagnoses/inference.py#L30) (through line 40).
  Return expression(s): `(expected, folder / f'{crop}_classes.json')`.
  Static call hints: [diagnoses/inference.py:45](../../diagnoses/inference.py#L45), [diagnoses/tests/test_image_isolation.py:31](../../diagnoses/tests/test_image_isolation.py#L31).
- `load_artifacts(crop)` — [diagnoses/inference.py:44](../../diagnoses/inference.py#L44) (through line 87).
  Return expression(s): `(model, labels, model_path.name)`.
  Static call hints: [diagnoses/inference.py:101](../../diagnoses/inference.py#L101), [diagnoses/tests/test_image_isolation.py:48](../../diagnoses/tests/test_image_isolation.py#L48), [diagnoses/tests/test_inference.py:39](../../diagnoses/tests/test_inference.py#L39).
- `preprocess_image(image_source)` — [diagnoses/inference.py:90](../../diagnoses/inference.py#L90) (through line 97).
  Return expression(s): `np.expand_dims(pixels, axis=0)`.
  Static call hints: [diagnoses/inference.py:112](../../diagnoses/inference.py#L112), [diagnoses/tests/test_inference.py:18](../../diagnoses/tests/test_inference.py#L18).
- `predict(crop, image_source)` — [diagnoses/inference.py:100](../../diagnoses/inference.py#L100) (through line 135).
  Return expression(s): `Prediction(class_name=labels[class_index], class_index=class_index, confidence=float(probabilities[class_index]), model_identifier=identifier, image_sha256=hash`.
  Static call hints: [diagnoses/tests/test_image_isolation.py:19](../../diagnoses/tests/test_image_isolation.py#L19), [diagnoses/tests/test_image_isolation.py:19](../../diagnoses/tests/test_image_isolation.py#L19), [diagnoses/tests/test_inference.py:28](../../diagnoses/tests/test_inference.py#L28), [diagnoses/views.py:150](../../diagnoses/views.py#L150), [users/demo.py:396](../../users/demo.py#L396).

### [diagnoses/labels.py](../../diagnoses/labels.py)

Localized human-readable trained-class labels. It changes display text rather than the trained class identifiers or stored predictions.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [diagnoses/locations.py](../../diagnoses/locations.py)

Immutable upload-time growing-location evidence for a registered crop or explicit standalone selection. It records provenance and distinguishes approximate administrative weather coordinates from a farm pin.

Cross-app imports (including guarded/lazy imports): `weather`.

- `crop_location_name(crop)` — [diagnoses/locations.py:5](../../diagnoses/locations.py#L5) (through line 6).
  Return expression(s): `crop.farm.location if crop.farm_id else crop.location`.
  Static call hints: [diagnoses/forms.py:94](../../diagnoses/forms.py#L94), [diagnoses/locations.py:25](../../diagnoses/locations.py#L25).
- `upload_location_snapshot(farmer, crop=None, country='', area=None)` — [diagnoses/locations.py:9](../../diagnoses/locations.py#L9) (through line 48).
  Return expression(s): `snapshot`.
  Storage/provider/transaction call names: `snapshot.update`, `AdministrativeArea.objects.filter(pk=snapshot['admin_area_id']).first`, `AdministrativeArea.objects.filter`.
  Static call hints: [diagnoses/forms.py:116](../../diagnoses/forms.py#L116), [weather/tests/test_diagnosis_weather.py:32](../../weather/tests/test_diagnosis_weather.py#L32), [weather/tests/test_diagnosis_weather.py:90](../../weather/tests/test_diagnosis_weather.py#L90), [weather/tests/test_diagnosis_weather.py:98](../../weather/tests/test_diagnosis_weather.py#L98).

### [diagnoses/models.py](../../diagnoses/models.py)

DiagnosisCase state, exact prediction values, original image and growing-location evidence; CaseFollowUp records observations and optional reassessment links. Derived confidence labels use settings without rewriting probabilities.

Cross-app imports (including guarded/lazy imports): `weather`.

- `case_image_path(instance, filename)` — [diagnoses/models.py:8](../../diagnoses/models.py#L8) (through line 10).
  Return expression(s): `f'cases/{instance.farmer_id}/{instance.id}.{extension}'`.
- `follow_up_image_path(instance, filename)` — [diagnoses/models.py:13](../../diagnoses/models.py#L13) (through line 15).
  Return expression(s): `f'cases/{instance.diagnosis.farmer_id}/follow-ups/{instance.id}.{extension}'`.
- `class DiagnosisCase(models.Model)` — [diagnoses/models.py:18](../../diagnoses/models.py#L18) (through line 138).
  Static call hints: [diagnoses/followups.py:98](../../diagnoses/followups.py#L98), [scripts/browser/check_experts_followup_ui.py:71](../../scripts/browser/check_experts_followup_ui.py#L71), [scripts/browser/check_experts_followup_ui.py:71](../../scripts/browser/check_experts_followup_ui.py#L71), [scripts/browser/check_localization_ui.py:71](../../scripts/browser/check_localization_ui.py#L71), [scripts/browser/check_localization_ui.py:71](../../scripts/browser/check_localization_ui.py#L71), [users/demo.py:385](../../users/demo.py#L385).
- `class LocationSource(models.TextChoices)` — [diagnoses/models.py:21](../../diagnoses/models.py#L21) (through line 22).
- `class Crop(models.TextChoices)` — [diagnoses/models.py:24](../../diagnoses/models.py#L24) (through line 27).
  Static call hints: [diagnoses/views.py:110](../../diagnoses/views.py#L110).
- `class Status(models.TextChoices)` — [diagnoses/models.py:29](../../diagnoses/models.py#L29) (through line 33).
- `class Meta()` — [diagnoses/models.py:71](../../diagnoses/models.py#L71) (through line 72).
- `reference(self)` — [diagnoses/models.py:75](../../diagnoses/models.py#L75) (through line 76).
  Return expression(s): `f'FS-{self.created_at.year}-{str(self.id)[:6].upper()}'`.
- `confidence_percent(self)` — [diagnoses/models.py:79](../../diagnoses/models.py#L79) (through line 82).
  Return expression(s): `round(self.model_confidence * 100, 1)`; `None`.
- `weather_location_mismatch(self)` — [diagnoses/models.py:85](../../diagnoses/models.py#L85) (through line 89).
  Return expression(s): `bool(point and weather and (abs(weather.latitude - point['lat']) > 1e-07 or abs(weather.longitude - point['lon']) > 1e-07))`.
- `display_prediction(self)` — [diagnoses/models.py:92](../../diagnoses/models.py#L92) (through line 101).
  Return expression(s): `label.replace('__', ' ').replace('_', ' ').strip()`.
- `is_spider_mite(self)` — [diagnoses/models.py:104](../../diagnoses/models.py#L104) (through line 105).
  Return expression(s): `self.predicted_class == 'Tomato_Spider_mites_Two_spotted_spider_mite'`.
- `localized_prediction(self)` — [diagnoses/models.py:108](../../diagnoses/models.py#L108) (through line 113).
  Return expression(s): `str(DISEASE_LABELS.get(self.predicted_class, self.display_prediction))`; `self.display_prediction`.
- `is_uncertain(self)` — [diagnoses/models.py:116](../../diagnoses/models.py#L116) (through line 120).
  Return expression(s): `self.model_confidence is None or self.model_confidence < settings.DIAGNOSIS_CONFIDENCE_THRESHOLD`.
- `is_eligible_for_advisory(self)` — [diagnoses/models.py:123](../../diagnoses/models.py#L123) (through line 135).
  Return expression(s): `True`; `False`.
- `__str__(self)` — [diagnoses/models.py:137](../../diagnoses/models.py#L137) (through line 138).
  Return expression(s): `f'{self.get_crop_display()} {self.reference}'`.
- `class CaseFollowUp(models.Model)` — [diagnoses/models.py:141](../../diagnoses/models.py#L141) (through line 169).
- `class Condition(models.TextChoices)` — [diagnoses/models.py:142](../../diagnoses/models.py#L142) (through line 145).
- `class Meta()` — [diagnoses/models.py:165](../../diagnoses/models.py#L165) (through line 166).
- `__str__(self)` — [diagnoses/models.py:168](../../diagnoses/models.py#L168) (through line 169).
  Return expression(s): `f'Follow-up for {self.diagnosis} at {self.observed_at}'`.

### [diagnoses/processing.py](../../diagnoses/processing.py)

Conditional claim/complete/fail/recover updates for prediction jobs, fenced by owner and claimed timestamp. Keeps transaction state transitions separate from model execution.

- `claim_case(case_id, farmer_id)` — [diagnoses/processing.py:9](../../diagnoses/processing.py#L9) (through line 20).
  Return expression(s): `claimed_at if updated == 1 else None`.
  Storage/provider/transaction call names: `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PENDING).update`, `DiagnosisCase.objects.filter`.
  Static call hints: [diagnoses/tests/test_processing.py:36](../../diagnoses/tests/test_processing.py#L36), [diagnoses/tests/test_processing.py:36](../../diagnoses/tests/test_processing.py#L36), [diagnoses/tests/test_processing.py:48](../../diagnoses/tests/test_processing.py#L48), [diagnoses/tests/test_processing.py:53](../../diagnoses/tests/test_processing.py#L53), [diagnoses/views.py:142](../../diagnoses/views.py#L142), [users/demo.py:393](../../users/demo.py#L393).
- `complete_case(case_id, farmer_id, claimed_at, prediction)` — [diagnoses/processing.py:23](../../diagnoses/processing.py#L23) (through line 39).
  Return expression(s): `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PROCESSING, updated_at=claimed_at).update(status=DiagnosisCase.Status.`.
  Storage/provider/transaction call names: `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PROCESSING, updated_at=claimed_at).update`, `DiagnosisCase.objects.filter`.
  Static call hints: [diagnoses/tests/test_processing.py:58](../../diagnoses/tests/test_processing.py#L58), [diagnoses/tests/test_processing.py:62](../../diagnoses/tests/test_processing.py#L62), [diagnoses/views.py:154](../../diagnoses/views.py#L154), [users/demo.py:400](../../users/demo.py#L400).
- `fail_case(case_id, farmer_id, claimed_at, message)` — [diagnoses/processing.py:42](../../diagnoses/processing.py#L42) (through line 52).
  Return expression(s): `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PROCESSING, updated_at=claimed_at).update(status=DiagnosisCase.Status.`.
  Storage/provider/transaction call names: `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PROCESSING, updated_at=claimed_at).update`, `DiagnosisCase.objects.filter`.
  Static call hints: [diagnoses/views.py:152](../../diagnoses/views.py#L152), [users/demo.py:398](../../users/demo.py#L398).
- `stale_before()` — [diagnoses/processing.py:55](../../diagnoses/processing.py#L55) (through line 56).
  Return expression(s): `timezone.now() - timedelta(seconds=settings.PROCESSING_STALE_AFTER_SECONDS)`.
  Static call hints: [diagnoses/processing.py:64](../../diagnoses/processing.py#L64), [diagnoses/views.py:123](../../diagnoses/views.py#L123).
- `recover_stale_case(case_id, farmer_id)` — [diagnoses/processing.py:59](../../diagnoses/processing.py#L59) (through line 69).
  Return expression(s): `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PROCESSING, updated_at__lte=stale_before()).update(status=DiagnosisCas`.
  Storage/provider/transaction call names: `DiagnosisCase.objects.filter(id=case_id, farmer_id=farmer_id, status=DiagnosisCase.Status.PROCESSING, updated_at__lte=stale_before()).update`, `DiagnosisCase.objects.filter`.
  Static call hints: [diagnoses/tests/test_processing.py:52](../../diagnoses/tests/test_processing.py#L52), [diagnoses/views.py:178](../../diagnoses/views.py#L178).

### [diagnoses/urls.py](../../diagnoses/urls.py)

Named URL routing for this app; Django resolves these callbacks dynamically. Route names are compatibility contracts and were retained.

Cross-app imports (including guarded/lazy imports): `advisory`.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [diagnoses/views.py](../../diagnoses/views.py)

Farmer dashboard, image-upload/request orchestration, inference endpoint, complete case-page context, history and protected images. Own-case checks precede disclosure; template context and inference services remain separate.

Cross-app imports (including guarded/lazy imports): `advisory`, `expert_reviews`, `users`, `weather`.

Direct render/load references: `diagnoses/dashboard.html`, `diagnoses/select_crop.html`.

- `farmer_required(view_func)` — [diagnoses/views.py:42](../../diagnoses/views.py#L42) (through line 49).
  Return expression(s): `wrapped`; `view_func(request, *args, **kwargs)`.
- `owned_case(request, case_id)` — [diagnoses/views.py:52](../../diagnoses/views.py#L52) (through line 56).
  Return expression(s): `case`.
  Static call hints: [diagnoses/views.py:118](../../diagnoses/views.py#L118), [diagnoses/views.py:140](../../diagnoses/views.py#L140), [diagnoses/views.py:177](../../diagnoses/views.py#L177), [diagnoses/views.py:184](../../diagnoses/views.py#L184), [diagnoses/views.py:266](../../diagnoses/views.py#L266), [diagnoses/views.py:309](../../diagnoses/views.py#L309).
- `dashboard(request)` — [diagnoses/views.py:60](../../diagnoses/views.py#L60) (through line 72).
  Return expression(s): `render(request, 'diagnoses/dashboard.html', {'recent_cases': recent_cases, 'recent_crops': recent_crops, 'crop_count': crop_count, 'total_diagnoses_count': tota`.
- `select_crop(request)` — [diagnoses/views.py:76](../../diagnoses/views.py#L76) (through line 77).
  Return expression(s): `render(request, 'diagnoses/select_crop.html', {'crops': DiagnosisCase.Crop})`.
- `upload(request, crop)` — [diagnoses/views.py:81](../../diagnoses/views.py#L81) (through line 113).
  Return expression(s): `render(request, 'diagnoses/upload.html', {'form': form, 'crop': crop, 'crop_name': DiagnosisCase.Crop(crop).label, 'crop_locations': {str(item.pk): item.farm.lo`; `redirect('case-analyzing', case_id=case.id)`.
  Storage/provider/transaction call names: `form.save`, `case.save`.
- `analyzing(request, case_id)` — [diagnoses/views.py:117](../../diagnoses/views.py#L117) (through line 134).
  Return expression(s): `render(request, 'diagnoses/analyzing.html', {'case': case, 'should_submit': case.status == DiagnosisCase.Status.PENDING, 'recovery_available': recovery_availabl`; `redirect('case-detail', case_id=case.id)`.
- `process_case(request, case_id)` — [diagnoses/views.py:139](../../diagnoses/views.py#L139) (through line 171).
  Return expression(s): `redirect('case-detail', case_id=case.id)`; `redirect('case-analyzing', case_id=case.id)`; `JsonResponse({'case_status': case.status, 'advisory_status': latest_job.status if latest_job else None, 'detail_url': request.build_absolute_uri(reverse('case-d`.
- `recover_case(request, case_id)` — [diagnoses/views.py:176](../../diagnoses/views.py#L176) (through line 179).
  Return expression(s): `redirect('case-analyzing', case_id=case.id)`.
- `case_detail(request, case_id)` — [diagnoses/views.py:183](../../diagnoses/views.py#L183) (through line 184).
  Return expression(s): `render_case_detail(request, owned_case(request, case_id))`.
- `render_case_detail(request, case, follow_up_form=None, status=200, *, message_form=None)` — [diagnoses/views.py:187](../../diagnoses/views.py#L187) (through line 260).
  Return expression(s): `render(request, 'diagnoses/case_detail.html', {'case': case, 'case_weather': case_weather_state(case, refresh=request.method == 'GET' and status == 200), 'activ`.
  Storage/provider/transaction call names: `active_referral.messages.exclude(sender=request.user).filter(read_at__isnull=True).update`, `ExpertMessage.objects.filter(referral__diagnosis=case, referral__state=ExpertReferral.State.REVOKED).select_related`, `ExpertMessage.objects.filter`.
  Static call hints: [diagnoses/views.py:184](../../diagnoses/views.py#L184), [diagnoses/views.py:285](../../diagnoses/views.py#L285), [diagnoses/views.py:300](../../diagnoses/views.py#L300), [diagnoses/views.py:296](../../diagnoses/views.py#L296), [expert_reviews/views.py:246](../../expert_reviews/views.py#L246).
- `add_follow_up(request, case_id)` — [diagnoses/views.py:265](../../diagnoses/views.py#L265) (through line 303).
  Return expression(s): `redirect(reverse('case-detail', args=[case.id]) + '#follow-ups')`; `render_case_detail(request, case, follow_up_form=form, status=400)`; `render_case_detail(request, case, follow_up_form=form, status=503)`.
  Storage/provider/transaction call names: `form.save`.
- `reassess_case(request, case_id, follow_up_id)` — [diagnoses/views.py:308](../../diagnoses/views.py#L308) (through line 318).
  Return expression(s): `redirect(reverse('case-detail', args=[case.id]) + '#follow-ups')`; `redirect('case-analyzing', case_id=new_case.id)`.
- `follow_up_image(request, case_id, follow_up_id)` — [diagnoses/views.py:322](../../diagnoses/views.py#L322) (through line 327).
  Return expression(s): `image_response(follow_up.image)`.
- `history(request)` — [diagnoses/views.py:331](../../diagnoses/views.py#L331) (through line 336).
  Return expression(s): `render(request, 'diagnoses/history.html', {'cases': request.user.diagnosis_cases.filter(parent_case__isnull=True)})`.
- `image_response(field)` — [diagnoses/views.py:339](../../diagnoses/views.py#L339) (through line 354).
  Return expression(s): `response`.
  Static call hints: [diagnoses/views.py:327](../../diagnoses/views.py#L327), [diagnoses/views.py:359](../../diagnoses/views.py#L359), [expert_reviews/views.py:219](../../expert_reviews/views.py#L219).
- `case_image(request, case_id)` — [diagnoses/views.py:358](../../diagnoses/views.py#L358) (through line 359).
  Return expression(s): `image_response(owned_case(request, case_id).image)`.
- `case_guidance(request, case_id)` — [diagnoses/views.py:363](../../diagnoses/views.py#L363) (through line 380).
  Return expression(s): `render(request, 'diagnoses/guidance.html', {'case': case, 'case_weather': case_weather_state(case, refresh=True), 'advisory': state['version'], 'advisory_pendin`.
- `agricultural_experts(request)` — [diagnoses/views.py:385](../../diagnoses/views.py#L385) (through line 399).
  Return expression(s): `render(request, 'diagnoses/experts.html', {'active_referrals': active_referrals, 'expert_users': User.objects.filter(role=User.Role.EXPERT, is_active=True).sele`.
  Storage/provider/transaction call names: `ExpertReferral.objects.filter(diagnosis__farmer=request.user).exclude(state=ExpertReferral.State.REVOKED).select_related('diagnosis', 'assigned_expert').order_by`, `ExpertReferral.objects.filter(diagnosis__farmer=request.user).exclude(state=ExpertReferral.State.REVOKED).select_related`, `User.objects.filter(role=User.Role.EXPERT, is_active=True).select_related('expert_profile').order_by`, `ExpertReferral.objects.filter(diagnosis__farmer=request.user).exclude`, `User.objects.filter(role=User.Role.EXPERT, is_active=True).select_related`, `ExpertReferral.objects.filter`, `User.objects.filter`.

## advisory

### [advisory/__init__.py](../../advisory/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [advisory/actions.py](../../advisory/actions.py)

Compatibility creation of persisted recommendations from completed advisory sections, excluding historical non-applicable placeholders. Farmer-facing action UI removal did not authorize deleting this history.

- `ensure_actions(version, farmer)` — [advisory/actions.py:7](../../advisory/actions.py#L7) (through line 17).
  Create Not Started trackers for a saved advisory version; never change existing ones.
  Return expression(s): `None`.
  Storage/provider/transaction call names: `RecommendationAction.objects.get_or_create`.
  Static call hints: [diagnoses/views.py:214](../../diagnoses/views.py#L214).

### [advisory/admin.py](../../advisory/admin.py)

Knowledge lifecycle, extraction/indexing actions and administrator-only knowledge management. Admin hooks are active even when no Python caller is found.

Cross-app imports (including guarded/lazy imports): `users`.

- `class AdministratorOnlyAdmin(admin.ModelAdmin)` — [advisory/admin.py:12](../../advisory/admin.py#L12) (through line 32).
- `_authorized(self, request)` — [advisory/admin.py:13](../../advisory/admin.py#L13) (through line 17).
  Return expression(s): `request.user.is_active and request.user.is_staff and (request.user.role == User.Role.ADMINISTRATOR)`.
- `has_module_permission(self, request)` — [advisory/admin.py:19](../../advisory/admin.py#L19) (through line 20).
  Return expression(s): `self._authorized(request)`.
- `has_view_permission(self, request, obj=None)` — [advisory/admin.py:22](../../advisory/admin.py#L22) (through line 23).
  Return expression(s): `self._authorized(request)`.
- `has_add_permission(self, request)` — [advisory/admin.py:25](../../advisory/admin.py#L25) (through line 26).
  Return expression(s): `self._authorized(request)`.
- `has_change_permission(self, request, obj=None)` — [advisory/admin.py:28](../../advisory/admin.py#L28) (through line 29).
  Return expression(s): `self._authorized(request)`.
- `has_delete_permission(self, request, obj=None)` — [advisory/admin.py:31](../../advisory/admin.py#L31) (through line 32).
  Return expression(s): `False`.
- `class KnowledgeVersionInline(admin.TabularInline)` — [advisory/admin.py:35](../../advisory/admin.py#L35) (through line 44).
- `has_add_permission(self, request, obj=None)` — [advisory/admin.py:43](../../advisory/admin.py#L43) (through line 44).
  Return expression(s): `False`.
- `class KnowledgeDocumentAdmin(AdministratorOnlyAdmin)` — [advisory/admin.py:48](../../advisory/admin.py#L48) (through line 83).
  Static call hints: [advisory/tests/test_knowledge.py:62](../../advisory/tests/test_knowledge.py#L62).
- `save_model(self, request, obj, form, change)` — [advisory/admin.py:60](../../advisory/admin.py#L60) (through line 79).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `super().save_model`, `version.save`.
- `coverage(self, obj)` — [advisory/admin.py:82](../../advisory/admin.py#L82) (through line 83).
  Return expression(s): `f"{', '.join(obj.crops)} / {', '.join(obj.diseases)}"`.
- `class KnowledgeDocumentVersionAdmin(AdministratorOnlyAdmin)` — [advisory/admin.py:87](../../advisory/admin.py#L87) (through line 211).
  Static call hints: [advisory/tests/test_knowledge.py:120](../../advisory/tests/test_knowledge.py#L120), [advisory/tests/test_knowledge.py:208](../../advisory/tests/test_knowledge.py#L208).
- `save_model(self, request, obj, form, change)` — [advisory/admin.py:113](../../advisory/admin.py#L113) (through line 133).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `super().save_model`.
- `text_preview(self, obj)` — [advisory/admin.py:136](../../advisory/admin.py#L136) (through line 138).
  Return expression(s): `format_html("<pre style='white-space:pre-wrap;max-height:32rem;overflow:auto'>{}</pre>", text)`.
- `approve_versions(self, request, queryset)` — [advisory/admin.py:141](../../advisory/admin.py#L141) (through line 179).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `KnowledgeDocumentVersion.objects.filter(document=version.document, is_active=True).exclude`, `version.save`, `previous.save`, `KnowledgeDocumentVersion.objects.filter`.
- `_disable(self, request, queryset, status, reason='')` — [advisory/admin.py:181](../../advisory/admin.py#L181) (through line 194).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `version.save`.
- `reject_versions(self, request, queryset)` — [advisory/admin.py:197](../../advisory/admin.py#L197) (through line 198).
  No explicit return; inspect side effects/framework hook contract.
- `deactivate_versions(self, request, queryset)` — [advisory/admin.py:201](../../advisory/admin.py#L201) (through line 202).
  No explicit return; inspect side effects/framework hook contract.
- `mark_outdated(self, request, queryset)` — [advisory/admin.py:205](../../advisory/admin.py#L205) (through line 206).
  No explicit return; inspect side effects/framework hook contract.
- `retry_indexing(self, request, queryset)` — [advisory/admin.py:209](../../advisory/admin.py#L209) (through line 211).
  No explicit return; inspect side effects/framework hook contract.

### [advisory/apps.py](../../advisory/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class AdvisoryConfig(AppConfig)` — [advisory/apps.py:3](../../advisory/apps.py#L3) (through line 5).

### [advisory/chat.py](../../advisory/chat.py)

Chat routing between saved facts, navigation, crop catalog and evidence-backed Gemini answers. It owns bounded provider retries, response/language/number/chemical checks and safe failure messages.

Cross-app imports (including guarded/lazy imports): `expert_reviews`.

- `diagnostic(category, route='knowledge')` — [advisory/chat.py:27](../../advisory/chat.py#L27) (through line 29).
  No explicit return; inspect side effects/framework hook contract.
  Static call hints: [advisory/chat.py:511](../../advisory/chat.py#L511), [advisory/chat.py:511](../../advisory/chat.py#L511), [advisory/chat.py:588](../../advisory/chat.py#L588), [advisory/chat.py:584](../../advisory/chat.py#L584), [advisory/chat.py:843](../../advisory/chat.py#L843), [advisory/chat.py:761](../../advisory/chat.py#L761).
- `display_answer(text, sources=())` — [advisory/chat.py:32](../../advisory/chat.py#L32) (through line 36).
  Return expression(s): `text.replace(chr(96), '')`.
  Static call hints: [advisory/chat.py:765](../../advisory/chat.py#L765), [advisory/chat.py:833](../../advisory/chat.py#L833), [advisory/chat.py:765](../../advisory/chat.py#L765), [advisory/tests/test_chat_reliability.py:41](../../advisory/tests/test_chat_reliability.py#L41), [advisory/views.py:95](../../advisory/views.py#L95), [advisory/views.py:177](../../advisory/views.py#L177).
- `_get_timeout(env_var, default_connect, default_read)` — [advisory/chat.py:58](../../advisory/chat.py#L58) (through line 70).
  Return expression(s): `(default_connect, default_read)`; `(default_connect, max(1, parts[0]))`; `(max(1, parts[0]), max(1, parts[1]))`.
- `class ChatUnavailable(Exception)` — [advisory/chat.py:99](../../advisory/chat.py#L99) (through line 100).
  A controlled failure; the message is safe and translated for display.
  Static call hints: [advisory/chat.py:808](../../advisory/chat.py#L808), [advisory/chat.py:813](../../advisory/chat.py#L813).
- `navigation_answer(question, language)` — [advisory/chat.py:103](../../advisory/chat.py#L103) (through line 150).
  Handle short greetings and navigation requests without calling Gemini.
  Return expression(s): `replies.get(language, replies['en'])`; `translated(language, "You're welcome. What else would you like to know about your crops?", 'Karibu. Ungependa kujua nini kingine kuhusu mazao yako?', 'ምንም አይደል።`; `{'en': 'Hello! How can I help you with your crops?', 'sw': 'Habari! Ninawezaje kukusaidia kuhusu mazao yako?', 'am': 'ሰላም! ስለ ሰብሎችዎ በምን ልርዳዎት?'}.get(language, '`; `None`.
  Static call hints: [advisory/chat.py:766](../../advisory/chat.py#L766).
- `safe_url(url)` — [advisory/chat.py:183](../../advisory/chat.py#L183) (through line 185).
  Return expression(s): `url if parsed.scheme == 'https' and parsed.netloc else ''`.
  Static call hints: [advisory/chat.py:195](../../advisory/chat.py#L195).
- `source_record(evidence)` — [advisory/chat.py:188](../../advisory/chat.py#L188) (through line 202).
  Return expression(s): `{'chunk_id': evidence['chunk_id'], 'source_id': evidence.get('source_id', ''), 'title': evidence.get('title', ''), 'publisher': evidence.get('publisher', ''), '`.
  Static call hints: [advisory/chat.py:292](../../advisory/chat.py#L292), [advisory/chat.py:294](../../advisory/chat.py#L294), [advisory/chat.py:830](../../advisory/chat.py#L830), [advisory/tests/test_knowledge.py:192](../../advisory/tests/test_knowledge.py#L192), [advisory/tests/test_prototype.py:277](../../advisory/tests/test_prototype.py#L277).
- `unique_sources(records)` — [advisory/chat.py:205](../../advisory/chat.py#L205) (through line 212).
  Return expression(s): `unique`.
  Static call hints: [advisory/chat.py:292](../../advisory/chat.py#L292), [advisory/chat.py:294](../../advisory/chat.py#L294), [advisory/chat.py:829](../../advisory/chat.py#L829).
- `conservative_notice(case, language)` — [advisory/chat.py:215](../../advisory/chat.py#L215) (through line 236).
  Return expression(s): `_("The model's tentative result for this case is a healthy plant. That is not a guarantee, and this assistant answers only from disease guidance sources, so it `; `_("The model's output for this case (two-spotted spider mites) is a pest result outside the disease scope of this assistant, so no disease guidance is given for`; `_("The model's confidence for this case is below the reliability threshold, so the result is uncertain and this assistant does not give disease-specific guidanc`.
  Static call hints: [advisory/chat.py:784](../../advisory/chat.py#L784).
- `insufficient_evidence_notice(language)` — [advisory/chat.py:239](../../advisory/chat.py#L239) (through line 244).
  Return expression(s): `_('The retrieved sources do not answer this question, so no guidance is given. Please consult your local extension service or request a voluntary expert review.`.
  Static call hints: [advisory/chat.py:825](../../advisory/chat.py#L825).
- `_clean_excerpt(text)` — [advisory/chat.py:247](../../advisory/chat.py#L247) (through line 253).
  Return expression(s): `re.sub('[#*]+', ' ', text)`.
  Static call hints: [advisory/chat.py:258](../../advisory/chat.py#L258).
- `_complete_sentences(text)` — [advisory/chat.py:256](../../advisory/chat.py#L256) (through line 262).
  Return expression(s): `sentences`.
  Static call hints: [advisory/chat.py:275](../../advisory/chat.py#L275).
- `_shorten(sentence)` — [advisory/chat.py:265](../../advisory/chat.py#L265) (through line 268).
  Return expression(s): `sentence[:FALLBACK_SENTENCE_CHARS].rsplit(' ', 1)[0].rstrip(',;:') + '…'`; `sentence`.
  Static call hints: [advisory/chat.py:291](../../advisory/chat.py#L291).
- `excerpt_fallback(evidence, language, query='')` — [advisory/chat.py:271](../../advisory/chat.py#L271) (through line 296).
  A short, deduplicated, readable extract of the retrieved sources.
  Return expression(s): `('\n\n'.join([intro, '\n'.join(lines)]), sources)`.
  Static call hints: [advisory/tests/test_chat.py:673](../../advisory/tests/test_chat.py#L673), [advisory/tests/test_chat.py:686](../../advisory/tests/test_chat.py#L686).
- `class GeminiError(Exception)` — [advisory/chat.py:299](../../advisory/chat.py#L299) (through line 300).
  Static call hints: [advisory/chat.py:446](../../advisory/chat.py#L446), [advisory/chat.py:344](../../advisory/chat.py#L344), [advisory/chat.py:346](../../advisory/chat.py#L346), [advisory/chat.py:444](../../advisory/chat.py#L444), [advisory/chat.py:414](../../advisory/chat.py#L414), [advisory/chat.py:417](../../advisory/chat.py#L417).
- `looks_english(question)` — [advisory/chat.py:303](../../advisory/chat.py#L303) (through line 308).
  True when the question needs no translation before searching the English index.
  Return expression(s): `not words & _SWAHILI_MARKERS`; `False`.
  Static call hints: [advisory/chat.py:788](../../advisory/chat.py#L788), [advisory/tests/test_chat.py:637](../../advisory/tests/test_chat.py#L637), [advisory/tests/test_chat.py:638](../../advisory/tests/test_chat.py#L638), [advisory/tests/test_chat.py:639](../../advisory/tests/test_chat.py#L639), [advisory/tests/test_chat.py:640](../../advisory/tests/test_chat.py#L640).
- `_gemini_error(response)` — [advisory/chat.py:311](../../advisory/chat.py#L311) (through line 323).
  Return the API error message and machine-readable reasons, without exposing keys.
  Return expression(s): `(message, reasons)`.
  Static call hints: [advisory/chat.py:406](../../advisory/chat.py#L406).
- `_gemini_attempts()` — [advisory/chat.py:326](../../advisory/chat.py#L326) (through line 331).
  Limit retry count to avoid tying up synchronous Django requests indefinitely.
  Return expression(s): `max(1, min(3, int(os.environ.get('GEMINI_MAX_ATTEMPTS', '2'))))`; `2`.
  Static call hints: [advisory/chat.py:359](../../advisory/chat.py#L359).
- `_generate(prompt, max_tokens, timeout, schema=None)` — [advisory/chat.py:334](../../advisory/chat.py#L334) (through line 446).
  Generate Gemini text with bounded retries for transient API failures.
  Return expression(s): `text`.
  Static call hints: [advisory/chat.py:457](../../advisory/chat.py#L457), [advisory/chat.py:581](../../advisory/chat.py#L581).
- `english_search_query(question)` — [advisory/chat.py:449](../../advisory/chat.py#L449) (through line 462).
  Translate a non-English question into a plain-text English search query, or None.
  Return expression(s): `query[:120] or None`; `None`.
  Static call hints: [advisory/chat.py:789](../../advisory/chat.py#L789).
- `_stems(text)` — [advisory/chat.py:465](../../advisory/chat.py#L465) (through line 470).
  Return expression(s): `{word[:5] for word in re.findall('[a-z]{4,}', text.lower()) if word not in _STOPWORDS}`.
  Static call hints: [advisory/chat.py:280](../../advisory/chat.py#L280), [advisory/chat.py:283](../../advisory/chat.py#L283), [advisory/chat.py:478](../../advisory/chat.py#L478), [advisory/chat.py:481](../../advisory/chat.py#L481), [advisory/chat.py:485](../../advisory/chat.py#L485).
- `_evidence_text(item)` — [advisory/chat.py:473](../../advisory/chat.py#L473) (through line 474).
  Return expression(s): `f"{item['text']} {item.get('text_en') or ''}"`.
  Static call hints: [advisory/chat.py:478](../../advisory/chat.py#L478), [advisory/chat.py:493](../../advisory/chat.py#L493).
- `_sentences_are_grounded(answer_en, evidence, case_context)` — [advisory/chat.py:477](../../advisory/chat.py#L477) (through line 489).
  Return expression(s): `True`; `False`.
  Static call hints: [advisory/chat.py:540](../../advisory/chat.py#L540).
- `_numbers_and_schedules_supported(texts, evidence, case_context)` — [advisory/chat.py:492](../../advisory/chat.py#L492) (through line 505).
  Return expression(s): `True`; `False`.
  Static call hints: [advisory/chat.py:536](../../advisory/chat.py#L536).
- `validate_answer(data, evidence, case_context, language)` — [advisory/chat.py:508](../../advisory/chat.py#L508) (through line 542).
  Return (answer, cited_ids), or None when the generated data is unacceptable.
  Return expression(s): `(answer, list(dict.fromkeys(cited)))`; `None`; `reject('payload')`; `reject('answer_type')`; `reject('answer_length')`.
  Static call hints: [advisory/chat.py:826](../../advisory/chat.py#L826), [advisory/tests/test_global_chat.py:112](../../advisory/tests/test_global_chat.py#L112), [advisory/tests/test_language_detection.py:67](../../advisory/tests/test_language_detection.py#L67), [advisory/tests/test_language_detection.py:69](../../advisory/tests/test_language_detection.py#L69), [advisory/tests/test_language_detection.py:71](../../advisory/tests/test_language_detection.py#L71).
- `generate_chat_answer(case_context, evidence, question, history, language)` — [advisory/chat.py:545](../../advisory/chat.py#L545) (through line 590).
  Return expression(s): `data`; `None`.
  Static call hints: [advisory/chat.py:816](../../advisory/chat.py#L816).
- `bounded_history(messages)` — [advisory/chat.py:593](../../advisory/chat.py#L593) (through line 599).
  Return expression(s): `[{'role': message.role, 'text': message.content[:HISTORY_MESSAGE_CHARS], 'language': message.language} for message in messages if message.kind == 'question' or `.
  Static call hints: [advisory/chat.py:817](../../advisory/chat.py#L817), [advisory/tests/test_chat_reliability.py:201](../../advisory/tests/test_chat_reliability.py#L201).
- `general_context(user, crop)` — [advisory/chat.py:602](../../advisory/chat.py#L602) (through line 613).
  Return expression(s): `{'crop': crop, 'case_location': None, 'farm_location': None, 'predicted_class': None, 'confidence': None, 'symptoms': '', 'weather': None, 'history': [], 'missi`.
  Static call hints: [advisory/chat.py:740](../../advisory/chat.py#L740), [advisory/tests/test_chat_reliability.py:122](../../advisory/tests/test_chat_reliability.py#L122).
- `_is_disease_catalog_request(question, history_messages=())` — [advisory/chat.py:619](../../advisory/chat.py#L619) (through line 661).
  Recognize broad disease-list requests and short follow-up requests.
  Return expression(s): `False`; `True`; `not prior or any((t in prior for t in disease_terms))`.
  Static call hints: [advisory/chat.py:778](../../advisory/chat.py#L778), [advisory/tests/test_language_detection.py:77](../../advisory/tests/test_language_detection.py#L77), [advisory/tests/test_language_detection.py:76](../../advisory/tests/test_language_detection.py#L76).
- `_catalog_crop(question, crop)` — [advisory/chat.py:664](../../advisory/chat.py#L664) (through line 673).
  Prefer an explicitly named crop over the current dropdown setting.
  Return expression(s): `crop`; `'tomato'`; `'potato'`; `'maize'`.
  Static call hints: [advisory/chat.py:779](../../advisory/chat.py#L779).
- `_catalog_disease_list(crop, language)` — [advisory/chat.py:676](../../advisory/chat.py#L676) (through line 732).
  List ALL indexed disease classes for this crop, not merely RAG hits.
  Return expression(s): `headings.get(language, headings['en']) + '\n' + '\n'.join((f'{i}. {name}' for i, name in enumerate(names, 1)))`; `messages.get(language, messages['en'])`.
  Static call hints: [advisory/chat.py:781](../../advisory/chat.py#L781).
- `reply_to_question(user, case, question, language, history_messages, crop=None)` — [advisory/chat.py:735](../../advisory/chat.py#L735) (through line 848).
  Return (kind, content, sources) for a farmer question, or raise ChatUnavailable.
  Return expression(s): `('notice', with_facts(fallback_messages.get(language, fallback_messages['en']) + detail), [])`; `(kind, facts, [])`; `(display_answer(facts) + '\n\n' if facts else '') + content`; `('notice', navigation, [])`; `('notice', translated(language, 'Select tomato, potato or maize for an agricultural knowledge question.', 'Chagua nyanya, viazi au mahindi kwa swali la maarifa `.
  Storage/provider/transaction call names: `ExpertReferral.objects.filter(diagnosis__farmer=user, assigned_expert__isnull=False).values_list('assigned_expert__first_name', 'assigned_expert__last_name').distinct`, `ExpertReferral.objects.filter(diagnosis__farmer=user, assigned_expert__isnull=False).values_list`, `ExpertReferral.objects.filter`.
  Static call hints: [advisory/tests/test_global_chat.py:128](../../advisory/tests/test_global_chat.py#L128), [advisory/tests/test_language_detection.py:81](../../advisory/tests/test_language_detection.py#L81), [advisory/tests/test_prototype.py:400](../../advisory/tests/test_prototype.py#L400), [advisory/tests/test_prototype.py:411](../../advisory/tests/test_prototype.py#L411), [advisory/tests/test_prototype.py:425](../../advisory/tests/test_prototype.py#L425), [advisory/views.py:152](../../advisory/views.py#L152).

### [advisory/chat_context.py](../../advisory/chat_context.py)

Minimal read-only authorized chat facts, including active-consent expert replies and separate formal reviews. It removes precise coordinates/account fields from the displayed fact context.

Cross-app imports (including guarded/lazy imports): `expert_reviews`, `weather`.

- `location_label(value)` — [advisory/chat_context.py:13](../../advisory/chat_context.py#L13) (through line 17).
  Return expression(s): `text or None`; `None`.
  Static call hints: [advisory/chat_context.py:77](../../advisory/chat_context.py#L77), [advisory/chat_context.py:100](../../advisory/chat_context.py#L100), [advisory/chat_context.py:85](../../advisory/chat_context.py#L85), [advisory/chat_context.py:88](../../advisory/chat_context.py#L88).
- `build_chat_context(user, case, language)` — [advisory/chat_context.py:20](../../advisory/chat_context.py#L20) (through line 136).
  Return expression(s): `{'case_reference': case.reference, 'crop': case.crop, 'registered_crop': crop, 'case_location': location_label(base.get('case_location')), 'predicted_class': ca`.
  Storage/provider/transaction call names: `RecommendationAction.objects.filter(farmer=user, advisory_version__diagnosis=case).select_related('advisory_version').order_by`, `ExpertMessage.objects.filter(referral=referral, sender__role='expert', referral__diagnosis__farmer=user, referral__state__in=('assigned', 'reviewed'), referral__revoked_at__isnull=True).select_related('sender').order_by`, `RecommendationAction.objects.filter(farmer=user, advisory_version__diagnosis=case).select_related`, `ExpertMessage.objects.filter(referral=referral, sender__role='expert', referral__diagnosis__farmer=user, referral__state__in=('assigned', 'reviewed'), referral__revoked_at__isnull=True).select_related`, `RecommendationAction.objects.filter`, `ExpertMessage.objects.filter`.
  Static call hints: [advisory/chat.py:740](../../advisory/chat.py#L740), [advisory/tests/test_chat_reliability.py:113](../../advisory/tests/test_chat_reliability.py#L113), [advisory/tests/test_chat_reliability.py:119](../../advisory/tests/test_chat_reliability.py#L119), [advisory/tests/test_chat_reliability.py:197](../../advisory/tests/test_chat_reliability.py#L197), [advisory/tests/test_consultation_facts.py:109](../../advisory/tests/test_consultation_facts.py#L109), [advisory/views.py:104](../../advisory/views.py#L104).

### [advisory/chat_facts.py](../../advisory/chat_facts.py)

Offline multilingual intent recognition and deterministic answers about saved PostgreSQL case facts. It avoids asking Gemini to invent the farmer's own case history.

Cross-app imports (including guarded/lazy imports): `weather`.

- `translated(language, en, sw, am)` — [advisory/chat_facts.py:8](../../advisory/chat_facts.py#L8) (through line 9).
  Return expression(s): `{'en': en, 'sw': sw, 'am': am}.get(language, en)`.
  Static call hints: [advisory/chat.py:110](../../advisory/chat.py#L110), [advisory/chat.py:844](../../advisory/chat.py#L844), [advisory/chat.py:771](../../advisory/chat.py#L771), [advisory/chat_facts.py:51](../../advisory/chat_facts.py#L51), [advisory/chat_facts.py:194](../../advisory/chat_facts.py#L194).
- `recorded_time(value, language, zone=None)` — [advisory/chat_facts.py:12](../../advisory/chat_facts.py#L12) (through line 13).
  Return expression(s): `observation_label(value, zone or timezone.get_current_timezone_name(), language) or str(value or '')`.
  Static call hints: [advisory/chat_facts.py:120](../../advisory/chat_facts.py#L120), [advisory/chat_facts.py:137](../../advisory/chat_facts.py#L137), [advisory/chat_facts.py:148](../../advisory/chat_facts.py#L148).
- `fact_intents(question, expert_names=())` — [advisory/chat_facts.py:16](../../advisory/chat_facts.py#L16) (through line 37).
  Return expression(s): `intents`.
  Static call hints: [advisory/chat.py:745](../../advisory/chat.py#L745), [advisory/chat.py:754](../../advisory/chat.py#L754), [advisory/chat.py:757](../../advisory/chat.py#L757).
- `asks_for_knowledge(question, intents)` — [advisory/chat_facts.py:40](../../advisory/chat_facts.py#L40) (through line 47).
  Return expression(s): `bool(re.search('\\b(?:why|prevent|prevention|treat|treatment|research|manage|management|should i do|do next)\\b|kwa nini|kuzuia|kutibu|nifanye|ለምን|መከላከል|ማከም|ምን `; `True`.
  Static call hints: [advisory/chat.py:759](../../advisory/chat.py#L759).
- `saved_fact_answer(context, intents, language)` — [advisory/chat_facts.py:50](../../advisory/chat_facts.py#L50) (through line 172).
  Return expression(s): `'\n'.join(parts)`; `t('Select a diagnosis in Conversation so I can report its saved information.', 'Chagua uchunguzi kwenye Mazungumzo ili nikuonyeshe taarifa zake zilizohifadhiwa.`.
  Static call hints: [advisory/chat.py:758](../../advisory/chat.py#L758).
- `status_label(value, language)` — [advisory/chat_facts.py:175](../../advisory/chat_facts.py#L175) (through line 194).
  Return expression(s): `translated(language, *labels[value]) if value in labels else str(value)`.
  Static call hints: [advisory/chat_facts.py:85](../../advisory/chat_facts.py#L85), [advisory/chat_facts.py:98](../../advisory/chat_facts.py#L98), [advisory/chat_facts.py:137](../../advisory/chat_facts.py#L137), [advisory/chat_facts.py:120](../../advisory/chat_facts.py#L120).

### [advisory/context.py](../../advisory/context.py)

Owner-authorized case/history/follow-up/review/action/weather facts for advisory work. Coordinate matching suppresses wrong-location current weather while historical observations remain stored.

Cross-app imports (including guarded/lazy imports): `diagnoses`, `users`, `weather`.

- `_bounded(value, length=1000)` — [advisory/context.py:11](../../advisory/context.py#L11) (through line 12).
  Return expression(s): `(value or '').strip()[:length]`.
  Static call hints: [advisory/context.py:33](../../advisory/context.py#L33), [advisory/context.py:34](../../advisory/context.py#L34), [advisory/context.py:35](../../advisory/context.py#L35), [advisory/context.py:95](../../advisory/context.py#L95), [advisory/context.py:97](../../advisory/context.py#L97), [advisory/context.py:108](../../advisory/context.py#L108).
- `_follow_up_context(root, case)` — [advisory/context.py:15](../../advisory/context.py#L15) (through line 42).
  Return expression(s): `{'follow_ups': [{'observed_at': item.observed_at.isoformat(), 'crop_condition': item.condition, 'symptoms': _bounded(item.symptoms, 500), 'notes': _bounded(item`.
  Static call hints: [advisory/context.py:178](../../advisory/context.py#L178).
- `_snapshot_id(case, weather)` — [advisory/context.py:45](../../advisory/context.py#L45) (through line 52).
  Return expression(s): `str(snapshot.id) if snapshot else None`.
  Storage/provider/transaction call names: `WeatherSnapshot.objects.filter(diagnosis=case, observed_at=weather.observed_at, latitude=weather.latitude, longitude=weather.longitude).first`, `WeatherSnapshot.objects.filter`.
  Static call hints: [advisory/context.py:220](../../advisory/context.py#L220).
- `_weather_history(case, family_ids, current)` — [advisory/context.py:55](../../advisory/context.py#L55) (through line 77).
  Return expression(s): `[{'case_reference': str(item.diagnosis.reference), 'location': item.location_name, 'latitude': item.latitude, 'longitude': item.longitude, 'location_precision':`.
  Storage/provider/transaction call names: `WeatherSnapshot.objects.filter(diagnosis_id__in=family_ids).order_by`, `WeatherSnapshot.objects.filter`.
  Static call hints: [advisory/context.py:221](../../advisory/context.py#L221).
- `_tracking_context(user, case, root, family_ids)` — [advisory/context.py:80](../../advisory/context.py#L80) (through line 124).
  Return expression(s): `{'recommended_actions': [{'advisory_version': action.advisory_version.version, 'section': action.section_key, 'recommendation': _bounded(action.recommendation, `.
  Storage/provider/transaction call names: `DiagnosisCase.objects.filter(id__in=family_ids, status=DiagnosisCase.Status.COMPLETED).exclude(id=case.id).order_by`, `RecommendationAction.objects.filter(farmer=user, advisory_version__diagnosis_id__in=family_ids).select_related('advisory_version').order_by`, `AdvisoryVersion.objects.filter(diagnosis_id__in=family_ids, status=AdvisoryVersion.Status.SUCCEEDED).select_related('diagnosis').order_by`, `DiagnosisCase.objects.filter(id__in=family_ids, status=DiagnosisCase.Status.COMPLETED).exclude`, `RecommendationAction.objects.filter(farmer=user, advisory_version__diagnosis_id__in=family_ids).select_related`, `AdvisoryVersion.objects.filter(diagnosis_id__in=family_ids, status=AdvisoryVersion.Status.SUCCEEDED).select_related`, `DiagnosisCase.objects.filter`, `RecommendationAction.objects.filter`, `AdvisoryVersion.objects.filter`.
  Static call hints: [advisory/context.py:179](../../advisory/context.py#L179).
- `build_case_context(user, case)` — [advisory/context.py:127](../../advisory/context.py#L127) (through line 246).
  Return expression(s): `{**_follow_up_context(root, case), **_tracking_context(user, case, root, family_ids), 'crop': case.crop, 'image_reference': case.image.name if case.image else N`.
  Storage/provider/transaction call names: `DiagnosisCase.objects.filter(farmer=user, crop=case.crop, status=DiagnosisCase.Status.COMPLETED, parent_case__isnull=True).exclude(id__in=family_ids).order_by`, `DiagnosisCase.objects.filter(farmer=user, crop=case.crop, status=DiagnosisCase.Status.COMPLETED, parent_case__isnull=True).exclude`, `DiagnosisCase.objects.filter`.
  Static call hints: [advisory/chat_context.py:25](../../advisory/chat_context.py#L25), [advisory/tests/test_advisory_and_ingestion.py:210](../../advisory/tests/test_advisory_and_ingestion.py#L210), [advisory/tests/test_advisory_and_ingestion.py:227](../../advisory/tests/test_advisory_and_ingestion.py#L227), [advisory/tests/test_advisory_and_ingestion.py:313](../../advisory/tests/test_advisory_and_ingestion.py#L313), [advisory/tests/test_advisory_and_ingestion.py:331](../../advisory/tests/test_advisory_and_ingestion.py#L331), [advisory/tests/test_advisory_and_ingestion.py:327](../../advisory/tests/test_advisory_and_ingestion.py#L327).
- `retrieval_query_texts(case_context)` — [advisory/context.py:249](../../advisory/context.py#L249) (through line 264).
  Return expression(s): `parts`.
  Static call hints: [advisory/tests/test_advisory_and_ingestion.py:230](../../advisory/tests/test_advisory_and_ingestion.py#L230), [advisory/tests/test_advisory_and_ingestion.py:327](../../advisory/tests/test_advisory_and_ingestion.py#L327), [advisory/tests/test_advisory_and_ingestion.py:376](../../advisory/tests/test_advisory_and_ingestion.py#L376), [advisory/workflow.py:246](../../advisory/workflow.py#L246).

### [advisory/forms.py](../../advisory/forms.py)

Chat question/context and action-progress validation; forms receive selected authorized model choices from views.

Cross-app imports (including guarded/lazy imports): `diagnoses`.

- `class ChatQuestionForm(forms.Form)` — [advisory/forms.py:11](../../advisory/forms.py#L11) (through line 23).
  Static call hints: [advisory/views.py:320](../../advisory/views.py#L320), [advisory/views.py:318](../../advisory/views.py#L318).
- `class GlobalChatForm(ChatQuestionForm)` — [advisory/forms.py:26](../../advisory/forms.py#L26) (through line 29).
  Static call hints: [advisory/views.py:233](../../advisory/views.py#L233).
- `class RecommendationActionForm(forms.ModelForm)` — [advisory/forms.py:32](../../advisory/forms.py#L32) (through line 36).
  Static call hints: [advisory/views.py:57](../../advisory/views.py#L57).
- `class Meta()` — [advisory/forms.py:33](../../advisory/forms.py#L33) (through line 36).

### [advisory/generation_context.py](../../advisory/generation_context.py)

A copied, farmer-readable Gemini context with percentage confidence, explicit weather units and local observation labels, plus output-format consistency validation. Raw saved evidence is not mutated.

Cross-app imports (including guarded/lazy imports): `weather`.

- `confidence_label(value)` — [advisory/generation_context.py:10](../../advisory/generation_context.py#L10) (through line 13).
  Return expression(s): `f'{value * 100:.1f}%'`; `None`.
  Static call hints: [advisory/generation_context.py:27](../../advisory/generation_context.py#L27), [advisory/generation_context.py:27](../../advisory/generation_context.py#L27).
- `generation_context(context, language)` — [advisory/generation_context.py:16](../../advisory/generation_context.py#L16) (through line 42).
  Convert a copy for Gemini; raw probabilities and UTC remain in stored snapshots.
  Return expression(s): `result`; `node`; `[prepare(value, zone) for value in node]`.
  Static call hints: [advisory/services.py:207](../../advisory/services.py#L207), [advisory/tests/test_weather_consistency.py:75](../../advisory/tests/test_weather_consistency.py#L75).
- `weather_output_is_consistent(sections, context)` — [advisory/generation_context.py:45](../../advisory/generation_context.py#L45) (through line 64).
  Reject raw machine timestamps and wind numbers with contradictory unit labels.
  Return expression(s): `True`; `False`.
  Static call hints: [advisory/services.py:364](../../advisory/services.py#L364), [advisory/tests/test_weather_consistency.py:93](../../advisory/tests/test_weather_consistency.py#L93), [advisory/tests/test_weather_consistency.py:94](../../advisory/tests/test_weather_consistency.py#L94), [advisory/tests/test_weather_consistency.py:95](../../advisory/tests/test_weather_consistency.py#L95), [advisory/tests/test_weather_consistency.py:96](../../advisory/tests/test_weather_consistency.py#L96), [advisory/tests/test_weather_consistency.py:97](../../advisory/tests/test_weather_consistency.py#L97).

### [advisory/knowledge.py](../../advisory/knowledge.py)

Uploaded PDF/DOCX extraction and governed production indexing. Eligibility is rechecked against PostgreSQL; revocation removes/rejects stale Chroma chunks.

- `extract_uploaded_document(version)` — [advisory/knowledge.py:14](../../advisory/knowledge.py#L14) (through line 58).
  Return expression(s): `version`.
  Storage/provider/transaction call names: `version.save`.
  Static call hints: [advisory/admin.py:133](../../advisory/admin.py#L133), [advisory/tests/test_knowledge.py:75](../../advisory/tests/test_knowledge.py#L75), [advisory/tests/test_knowledge.py:98](../../advisory/tests/test_knowledge.py#L98).
- `eligible_versions()` — [advisory/knowledge.py:61](../../advisory/knowledge.py#L61) (through line 69).
  Return expression(s): `KnowledgeDocumentVersion.objects.filter(approval_scope=KnowledgeDocumentVersion.ApprovalScope.PRODUCTION, lifecycle_status=KnowledgeDocumentVersion.Lifecycle.AP`.
  Storage/provider/transaction call names: `KnowledgeDocumentVersion.objects.filter(approval_scope=KnowledgeDocumentVersion.ApprovalScope.PRODUCTION, lifecycle_status=KnowledgeDocumentVersion.Lifecycle.APPROVED, is_active=True, verification_status=KnowledgeDocumentVersion.Verification.VERIFIED, expert_review_status=KnowledgeDocumentVersion.ExpertReview.REVIEWED, extraction_status=KnowledgeDocumentVersion.Extraction.SUCCEEDED).select_related`, `KnowledgeDocumentVersion.objects.filter`.
  Static call hints: [advisory/library.py:56](../../advisory/library.py#L56), [advisory/management/commands/ingest_knowledge.py:37](../../advisory/management/commands/ingest_knowledge.py#L37), [advisory/services.py:74](../../advisory/services.py#L74), [advisory/tests/test_prototype.py:139](../../advisory/tests/test_prototype.py#L139).
- `remove_version_chunks(version)` — [advisory/knowledge.py:72](../../advisory/knowledge.py#L72) (through line 76).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `collection.get`, `collection.delete`.
  Static call hints: [advisory/admin.py:77](../../advisory/admin.py#L77), [advisory/admin.py:117](../../advisory/admin.py#L117), [advisory/admin.py:161](../../advisory/admin.py#L161), [advisory/admin.py:192](../../advisory/admin.py#L192), [advisory/knowledge.py:85](../../advisory/knowledge.py#L85).
- `index_document_version(version)` — [advisory/knowledge.py:79](../../advisory/knowledge.py#L79) (through line 145).
  Return expression(s): `index_prototype_version(version)`; `False`; `True`.
  Storage/provider/transaction call names: `version.save`, `collection.get`, `collection.add`, `collection.delete`.
  Static call hints: [advisory/admin.py:177](../../advisory/admin.py#L177), [advisory/admin.py:210](../../advisory/admin.py#L210), [advisory/management/commands/ingest_knowledge.py:38](../../advisory/management/commands/ingest_knowledge.py#L38), [advisory/tests/test_knowledge.py:161](../../advisory/tests/test_knowledge.py#L161), [advisory/tests/test_knowledge.py:168](../../advisory/tests/test_knowledge.py#L168), [advisory/tests/test_prototype.py:212](../../advisory/tests/test_prototype.py#L212).

### [advisory/language.py](../../advisory/language.py)

Offline question-language selection for English, Swahili and Amharic with conservative history/fallback handling. It is distinct from Django interface-language cookies.

- `detect_question_language(question, fallback='en')` — [advisory/language.py:49](../../advisory/language.py#L49) (through line 83).
  Return en/sw/am only when there is a clear signal; otherwise use fallback.
  Return expression(s): `language`; `fallback`.
  Static call hints: [advisory/chat.py:523](../../advisory/chat.py#L523), [advisory/language.py:102](../../advisory/language.py#L102), [advisory/tests/test_chat_reliability.py:37](../../advisory/tests/test_chat_reliability.py#L37), [advisory/tests/test_chat_reliability.py:38](../../advisory/tests/test_chat_reliability.py#L38), [advisory/tests/test_chat_reliability.py:35](../../advisory/tests/test_chat_reliability.py#L35), [advisory/tests/test_chat_reliability.py:36](../../advisory/tests/test_chat_reliability.py#L36).
- `conversation_language(question, fallback='en', history=())` — [advisory/language.py:86](../../advisory/language.py#L86) (through line 102).
  Use prior language for transliterated/elliptical input, not clear questions.
  Return expression(s): `detect_question_language(question, fallback)`; `{'english': 'en', 'amharic': 'am', 'swahili': 'sw', 'kiswahili': 'sw'}[explicit[1]]`; `language`.
  Static call hints: [advisory/chat.py:739](../../advisory/chat.py#L739), [advisory/tests/test_chat_reliability.py:29](../../advisory/tests/test_chat_reliability.py#L29), [advisory/tests/test_chat_reliability.py:31](../../advisory/tests/test_chat_reliability.py#L31), [advisory/views.py:141](../../advisory/views.py#L141), [advisory/views.py:280](../../advisory/views.py#L280).

### [advisory/library.py](../../advisory/library.py)

Read-only browsing of eligible agricultural documents and section formatting. It has no Gemini generation side effects; its section parser differs from the prototype evidence parser.

- `condition_label(crop, condition)` — [advisory/library.py:8](../../advisory/library.py#L8) (through line 11).
  Return expression(s): `label.replace('__', ' ').replace('_', ' ').strip()`.
  Static call hints: [advisory/library.py:42](../../advisory/library.py#L42), [advisory/library.py:69](../../advisory/library.py#L69).
- `parse_sections(body)` — [advisory/library.py:14](../../advisory/library.py#L14) (through line 24).
  Return expression(s): `[section for section in sections if section['paragraphs']]`.
  Static call hints: [advisory/library.py:59](../../advisory/library.py#L59).
- `_prototype_documents(language)` — [advisory/library.py:27](../../advisory/library.py#L27) (through line 49).
  Return expression(s): `documents`.
  Static call hints: [advisory/library.py:55](../../advisory/library.py#L55).
- `load_documents(language=None)` — [advisory/library.py:52](../../advisory/library.py#L52) (through line 75).
  Return expression(s): `sorted(documents, key=lambda d: (d['crop'] != 'all', d['crop'], d['label']))`.
  Static call hints: [advisory/chat.py:249](../../advisory/chat.py#L249), [advisory/chat.py:684](../../advisory/chat.py#L684), [advisory/tests/test_chat.py:526](../../advisory/tests/test_chat.py#L526), [advisory/tests/test_chat.py:539](../../advisory/tests/test_chat.py#L539), [advisory/tests/test_knowledge.py:212](../../advisory/tests/test_knowledge.py#L212), [advisory/tests/test_knowledge.py:204](../../advisory/tests/test_knowledge.py#L204).
- `filter_documents(documents, crop='', condition='', query='')` — [advisory/library.py:78](../../advisory/library.py#L78) (through line 94).
  Return expression(s): `results`.
  Static call hints: [advisory/tests/test_chat.py:544](../../advisory/tests/test_chat.py#L544), [advisory/tests/test_chat.py:546](../../advisory/tests/test_chat.py#L546), [advisory/tests/test_chat.py:548](../../advisory/tests/test_chat.py#L548), [advisory/tests/test_chat.py:541](../../advisory/tests/test_chat.py#L541), [advisory/tests/test_chat.py:542](../../advisory/tests/test_chat.py#L542), [advisory/tests/test_chat.py:543](../../advisory/tests/test_chat.py#L543).

### [advisory/management/commands/import_demo_guides.py](../../advisory/management/commands/import_demo_guides.py)

Explicit import of demonstration educational guides with provenance; separate from production approval.

- `class Command(BaseCommand)` — [advisory/management/commands/import_demo_guides.py:26](../../advisory/management/commands/import_demo_guides.py#L26) (through line 230).
- `add_arguments(self, parser)` — [advisory/management/commands/import_demo_guides.py:29](../../advisory/management/commands/import_demo_guides.py#L29) (through line 32).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [advisory/management/commands/import_demo_guides.py:34](../../advisory/management/commands/import_demo_guides.py#L34) (through line 230).
  Return expression(s): `None`.
  Storage/provider/transaction call names: `transaction.atomic`, `KnowledgeDocument.objects.select_for_update().get_or_create`, `KnowledgeDocumentVersion.objects.create`, `KnowledgeDocument.objects.select_for_update`, `old.save`.

### [advisory/management/commands/import_knowledge_archive.py](../../advisory/management/commands/import_knowledge_archive.py)

Validates/imports a reviewed educational-prototype knowledge archive, with explicit dry-run mode.

- `class Command(BaseCommand)` — [advisory/management/commands/import_knowledge_archive.py:10](../../advisory/management/commands/import_knowledge_archive.py#L10) (through line 48).
- `add_arguments(self, parser)` — [advisory/management/commands/import_knowledge_archive.py:17](../../advisory/management/commands/import_knowledge_archive.py#L17) (through line 23).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [advisory/management/commands/import_knowledge_archive.py:25](../../advisory/management/commands/import_knowledge_archive.py#L25) (through line 48).
  Return expression(s): `None`.

### [advisory/management/commands/import_legacy_knowledge.py](../../advisory/management/commands/import_legacy_knowledge.py)

Compatibility conversion of legacy knowledge documents into versioned governance records.

- `class Command(BaseCommand)` — [advisory/management/commands/import_legacy_knowledge.py:12](../../advisory/management/commands/import_legacy_knowledge.py#L12) (through line 60).
- `handle(self, *args, **options)` — [advisory/management/commands/import_legacy_knowledge.py:15](../../advisory/management/commands/import_legacy_knowledge.py#L15) (through line 60).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `transaction.atomic`, `KnowledgeDocument.objects.update_or_create`, `KnowledgeDocumentVersion.objects.filter(document=document, is_active=True).update`, `KnowledgeDocumentVersion.objects.create`, `KnowledgeDocumentVersion.objects.filter`.

### [advisory/management/commands/ingest_knowledge.py](../../advisory/management/commands/ingest_knowledge.py)

Shared chunk_text plus indexing command for eligible PostgreSQL document versions; Chroma computes embeddings through its configured/default embedding function.

- `parse_frontmatter(content)` — [advisory/management/commands/ingest_knowledge.py:3](../../advisory/management/commands/ingest_knowledge.py#L3) (through line 19).
  Return expression(s): `(metadata, body)`; `({}, content)`.
  Static call hints: [advisory/management/commands/import_legacy_knowledge.py:18](../../advisory/management/commands/import_legacy_knowledge.py#L18), [advisory/tests/test_advisory_and_ingestion.py:440](../../advisory/tests/test_advisory_and_ingestion.py#L440).
- `chunk_text(text, max_words=100, overlap=20)` — [advisory/management/commands/ingest_knowledge.py:21](../../advisory/management/commands/ingest_knowledge.py#L21) (through line 29).
  Return expression(s): `chunks`.
  Static call hints: [advisory/knowledge.py:94](../../advisory/knowledge.py#L94).
- `class Command(BaseCommand)` — [advisory/management/commands/ingest_knowledge.py:31](../../advisory/management/commands/ingest_knowledge.py#L31) (through line 44).
- `handle(self, *args, **options)` — [advisory/management/commands/ingest_knowledge.py:34](../../advisory/management/commands/ingest_knowledge.py#L34) (through line 44).
  No explicit return; inspect side effects/framework hook contract.

### [advisory/management/commands/run_advisory_worker.py](../../advisory/management/commands/run_advisory_worker.py)

Durable polling worker with --once/--job-id support; delegates claim/execution/failure fencing to advisory.workflow.

- `class Command(BaseCommand)` — [advisory/management/commands/run_advisory_worker.py:9](../../advisory/management/commands/run_advisory_worker.py#L9) (through line 35).
- `add_arguments(self, parser)` — [advisory/management/commands/run_advisory_worker.py:12](../../advisory/management/commands/run_advisory_worker.py#L12) (through line 15).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [advisory/management/commands/run_advisory_worker.py:17](../../advisory/management/commands/run_advisory_worker.py#L17) (through line 35).
  Return expression(s): `None`.

### [advisory/models.py](../../advisory/models.py)

Knowledge document/version governance, generated advisory versions and jobs, compatibility result mirror, action history and saved chat messages. Durable versions separate historical text from the latest display pointer.

Cross-app imports (including guarded/lazy imports): `diagnoses`.

- `knowledge_file_path(instance, filename)` — [advisory/models.py:10](../../advisory/models.py#L10) (through line 11).
  Return expression(s): `f'knowledge/{instance.document_id}/{instance.id}/{Path(filename).name}'`.
- `validate_knowledge_file(value)` — [advisory/models.py:14](../../advisory/models.py#L14) (through line 19).
  No explicit return; inspect side effects/framework hook contract.
- `class AdvisoryResult(models.Model)` — [advisory/models.py:21](../../advisory/models.py#L21) (through line 36).
- `__str__(self)` — [advisory/models.py:35](../../advisory/models.py#L35) (through line 36).
  Return expression(s): `f'Advisory for {self.diagnosis}'`.
- `class AdvisoryVersion(models.Model)` — [advisory/models.py:39](../../advisory/models.py#L39) (through line 69).
- `class Status(models.TextChoices)` — [advisory/models.py:40](../../advisory/models.py#L40) (through line 44).
- `class Meta()` — [advisory/models.py:63](../../advisory/models.py#L63) (through line 69).
- `class AdvisoryGenerationJob(models.Model)` — [advisory/models.py:72](../../advisory/models.py#L72) (through line 100).
- `class Status(models.TextChoices)` — [advisory/models.py:73](../../advisory/models.py#L73) (through line 77).
- `class Meta()` — [advisory/models.py:99](../../advisory/models.py#L99) (through line 100).
- `class RecommendationAction(models.Model)` — [advisory/models.py:103](../../advisory/models.py#L103) (through line 133).
- `class Status(models.TextChoices)` — [advisory/models.py:104](../../advisory/models.py#L104) (through line 108).
- `class Meta()` — [advisory/models.py:126](../../advisory/models.py#L126) (through line 133).
- `class KnowledgeDocument(models.Model)` — [advisory/models.py:136](../../advisory/models.py#L136) (through line 175).
  Static call hints: [scripts/testing/check_chat_integration.py:60](../../scripts/testing/check_chat_integration.py#L60), [scripts/testing/check_chat_integration.py:60](../../scripts/testing/check_chat_integration.py#L60), [scripts/testing/check_uncertain_advisory_integration.py:59](../../scripts/testing/check_uncertain_advisory_integration.py#L59), [scripts/testing/check_uncertain_advisory_integration.py:59](../../scripts/testing/check_uncertain_advisory_integration.py#L59).
- `class Meta()` — [advisory/models.py:159](../../advisory/models.py#L159) (through line 161).
- `__str__(self)` — [advisory/models.py:163](../../advisory/models.py#L163) (through line 164).
  Return expression(s): `self.title`.
- `clean(self)` — [advisory/models.py:166](../../advisory/models.py#L166) (through line 175).
  No explicit return; inspect side effects/framework hook contract.
- `class KnowledgeDocumentVersion(models.Model)` — [advisory/models.py:178](../../advisory/models.py#L178) (through line 317).
  Static call hints: [scripts/testing/check_chat_integration.py:61](../../scripts/testing/check_chat_integration.py#L61), [scripts/testing/check_chat_integration.py:61](../../scripts/testing/check_chat_integration.py#L61), [scripts/testing/check_uncertain_advisory_integration.py:60](../../scripts/testing/check_uncertain_advisory_integration.py#L60), [scripts/testing/check_uncertain_advisory_integration.py:60](../../scripts/testing/check_uncertain_advisory_integration.py#L60).
- `class Lifecycle(models.TextChoices)` — [advisory/models.py:179](../../advisory/models.py#L179) (through line 185).
- `class Verification(models.TextChoices)` — [advisory/models.py:187](../../advisory/models.py#L187) (through line 191).
- `class ExpertReview(models.TextChoices)` — [advisory/models.py:193](../../advisory/models.py#L193) (through line 196).
- `class Extraction(models.TextChoices)` — [advisory/models.py:198](../../advisory/models.py#L198) (through line 202).
- `class Indexing(models.TextChoices)` — [advisory/models.py:204](../../advisory/models.py#L204) (through line 208).
- `class ApprovalScope(models.TextChoices)` — [advisory/models.py:219](../../advisory/models.py#L219) (through line 221).
- `class Meta()` — [advisory/models.py:272](../../advisory/models.py#L272) (through line 293).
- `is_retrieval_eligible(self)` — [advisory/models.py:296](../../advisory/models.py#L296) (through line 305).
  Return expression(s): `self.approval_scope == self.ApprovalScope.PRODUCTION and self.lifecycle_status == self.Lifecycle.APPROVED and self.is_active and (self.verification_status == se`.
- `clean(self)` — [advisory/models.py:307](../../advisory/models.py#L307) (through line 314).
  No explicit return; inspect side effects/framework hook contract.
- `__str__(self)` — [advisory/models.py:316](../../advisory/models.py#L316) (through line 317).
  Return expression(s): `f'{self.document} v{self.version}'`.
- `class AIChatSession(models.Model)` — [advisory/models.py:320](../../advisory/models.py#L320) (through line 341).
- `class Meta()` — [advisory/models.py:332](../../advisory/models.py#L332) (through line 338).
- `__str__(self)` — [advisory/models.py:340](../../advisory/models.py#L340) (through line 341).
  Return expression(s): `f'AI chat for {self.case or self.farmer}'`.
- `class AIChatMessage(models.Model)` — [advisory/models.py:344](../../advisory/models.py#L344) (through line 377).
- `class Role(models.TextChoices)` — [advisory/models.py:345](../../advisory/models.py#L345) (through line 347).
- `class Kind(models.TextChoices)` — [advisory/models.py:349](../../advisory/models.py#L349) (through line 353).
- `class Meta()` — [advisory/models.py:366](../../advisory/models.py#L366) (through line 374).
- `__str__(self)` — [advisory/models.py:376](../../advisory/models.py#L376) (through line 377).
  Return expression(s): `f'{self.role} message in {self.session_id}'`.

### [advisory/presentation.py](../../advisory/presentation.py)

Cleans generated markup/citation remnants for readable advisory output without changing stored source evidence.

- `heading_text(line)` — [advisory/presentation.py:22](../../advisory/presentation.py#L22) (through line 23).
  Return expression(s): `re.sub('^#{1,6}\\s+', '', line.strip()).strip('* :：\t')`.
  Static call hints: [advisory/presentation.py:29](../../advisory/presentation.py#L29), [advisory/presentation.py:91](../../advisory/presentation.py#L91), [advisory/templatetags/advisory_display.py:37](../../advisory/templatetags/advisory_display.py#L37).
- `without_source_section(text)` — [advisory/presentation.py:26](../../advisory/presentation.py#L26) (through line 32).
  Return expression(s): `'\n'.join(lines)`.
  Static call hints: [advisory/presentation.py:37](../../advisory/presentation.py#L37).
- `clean_advisory_text(value, identifiers=())` — [advisory/presentation.py:35](../../advisory/presentation.py#L35) (through line 50).
  Remove citation syntax from a display copy, preserving agricultural numbers.
  Return expression(s): `text.strip()`.
  Static call hints: [advisory/chat.py:33](../../advisory/chat.py#L33), [advisory/services.py:175](../../advisory/services.py#L175), [advisory/services.py:387](../../advisory/services.py#L387), [advisory/templatetags/advisory_display.py:12](../../advisory/templatetags/advisory_display.py#L12), [advisory/tests/test_display.py:35](../../advisory/tests/test_display.py#L35).
- `advisory_identifiers(version)` — [advisory/presentation.py:53](../../advisory/presentation.py#L53) (through line 58).
  Return expression(s): `identifiers`.
  Static call hints: [advisory/templatetags/advisory_display.py:12](../../advisory/templatetags/advisory_display.py#L12).
- `text_blocks(text)` — [advisory/presentation.py:61](../../advisory/presentation.py#L61) (through line 97).
  Small, escaped-by-template Markdown subset: paragraphs, headings and lists.
  Return expression(s): `blocks`.
  Static call hints: [advisory/templatetags/advisory_display.py:22](../../advisory/templatetags/advisory_display.py#L22), [advisory/templatetags/advisory_display.py:45](../../advisory/templatetags/advisory_display.py#L45), [advisory/templatetags/advisory_display.py:40](../../advisory/templatetags/advisory_display.py#L40), [advisory/tests/test_display.py:42](../../advisory/tests/test_display.py#L42).

### [advisory/prototype.py](../../advisory/prototype.py)

Educational-prototype archive validation, import, separate Chroma collection and localized retrieval. The name describes the evidence tier; these are active guarded operations, not throwaway code.

Cross-app imports (including guarded/lazy imports): `diagnoses`.

- `class ArchiveError(Exception)` — [advisory/prototype.py:47](../../advisory/prototype.py#L47) (through line 50).
  Static call hints: [advisory/prototype.py:109](../../advisory/prototype.py#L109), [advisory/prototype.py:119](../../advisory/prototype.py#L119), [advisory/prototype.py:214](../../advisory/prototype.py#L214).
- `__init__(self, errors)` — [advisory/prototype.py:48](../../advisory/prototype.py#L48) (through line 50).
  No explicit return; inspect side effects/framework hook contract.
- `prototype_mode_enabled()` — [advisory/prototype.py:53](../../advisory/prototype.py#L53) (through line 54).
  Return expression(s): `bool(getattr(settings, 'RAG_EDUCATIONAL_PROTOTYPE_MODE', False))`.
  Static call hints: [advisory/library.py:55](../../advisory/library.py#L55), [advisory/services.py:22](../../advisory/services.py#L22).
- `prototype_versions()` — [advisory/prototype.py:57](../../advisory/prototype.py#L57) (through line 62).
  Return expression(s): `KnowledgeDocumentVersion.objects.filter(approval_scope=KnowledgeDocumentVersion.ApprovalScope.EDUCATIONAL_PROTOTYPE, prototype_approved=True, extraction_status=`.
  Storage/provider/transaction call names: `KnowledgeDocumentVersion.objects.filter(approval_scope=KnowledgeDocumentVersion.ApprovalScope.EDUCATIONAL_PROTOTYPE, prototype_approved=True, extraction_status=KnowledgeDocumentVersion.Extraction.SUCCEEDED).select_related`, `KnowledgeDocumentVersion.objects.filter`.
  Static call hints: [advisory/library.py:32](../../advisory/library.py#L32), [advisory/prototype.py:452](../../advisory/prototype.py#L452), [advisory/prototype.py:587](../../advisory/prototype.py#L587).
- `parse_markdown_document(text)` — [advisory/prototype.py:65](../../advisory/prototype.py#L65) (through line 79).
  Split YAML front matter (parsed with yaml.safe_load) from the Markdown body.
  Return expression(s): `(meta, text[end + 5:].strip())`.
  Static call hints: [advisory/management/commands/import_demo_guides.py:52](../../advisory/management/commands/import_demo_guides.py#L52), [advisory/prototype.py:190](../../advisory/prototype.py#L190).
- `parse_sections(body)` — [advisory/prototype.py:82](../../advisory/prototype.py#L82) (through line 94).
  Return expression(s): `[{'heading': s['heading'], 'key': s['key'], 'text': ' '.join(s['lines'])} for s in sections if s['lines']]`.
  Static call hints: [advisory/library.py:36](../../advisory/library.py#L36), [advisory/management/commands/import_demo_guides.py:95](../../advisory/management/commands/import_demo_guides.py#L95), [advisory/prototype.py:201](../../advisory/prototype.py#L201), [advisory/prototype.py:262](../../advisory/prototype.py#L262), [advisory/prototype.py:368](../../advisory/prototype.py#L368).
- `model_classes()` — [advisory/prototype.py:97](../../advisory/prototype.py#L97) (through line 103).
  Exact trained class names per crop, read from the saved label files.
  Return expression(s): `classes`.
  Static call hints: [advisory/management/commands/import_demo_guides.py:43](../../advisory/management/commands/import_demo_guides.py#L43), [advisory/prototype.py:151](../../advisory/prototype.py#L151), [advisory/tests/test_prototype.py:87](../../advisory/tests/test_prototype.py#L87).
- `read_archive_files(path)` — [advisory/prototype.py:106](../../advisory/prototype.py#L106) (through line 119).
  Return expression(s): `{item.name: item.read_bytes() for item in path.iterdir() if item.is_file()}`; `{Path(info.filename).name: archive.read(info) for info in archive.infolist() if not info.is_dir()}`.
  Static call hints: [advisory/prototype.py:353](../../advisory/prototype.py#L353), [advisory/tests/test_prototype.py:82](../../advisory/tests/test_prototype.py#L82), [advisory/tests/test_prototype.py:96](../../advisory/tests/test_prototype.py#L96), [advisory/tests/test_prototype.py:114](../../advisory/tests/test_prototype.py#L114), [advisory/tests/test_prototype.py:149](../../advisory/tests/test_prototype.py#L149).
- `_csv_rows(files, name, errors)` — [advisory/prototype.py:122](../../advisory/prototype.py#L122) (through line 126).
  Return expression(s): `list(csv.DictReader(io.StringIO(files[name].decode('utf-8-sig'))))`; `[]`.
  Static call hints: [advisory/prototype.py:139](../../advisory/prototype.py#L139), [advisory/prototype.py:140](../../advisory/prototype.py#L140), [advisory/prototype.py:141](../../advisory/prototype.py#L141).
- `_clean_row(row)` — [advisory/prototype.py:129](../../advisory/prototype.py#L129) (through line 130).
  Return expression(s): `{(key or '').lstrip('\ufeff'): value for key, value in row.items()}`.
  Static call hints: [advisory/prototype.py:139](../../advisory/prototype.py#L139), [advisory/prototype.py:140](../../advisory/prototype.py#L140), [advisory/prototype.py:141](../../advisory/prototype.py#L141).
- `validate_archive(files)` — [advisory/prototype.py:133](../../advisory/prototype.py#L133) (through line 220).
  Return (records, summary). Raises ArchiveError listing every problem found.
  Return expression(s): `(records, summary)`.
  Static call hints: [advisory/prototype.py:353](../../advisory/prototype.py#L353), [advisory/tests/test_prototype.py:82](../../advisory/tests/test_prototype.py#L82), [advisory/tests/test_prototype.py:112](../../advisory/tests/test_prototype.py#L112), [advisory/tests/test_prototype.py:108](../../advisory/tests/test_prototype.py#L108), [advisory/tests/test_prototype.py:150](../../advisory/tests/test_prototype.py#L150), [advisory/tests/test_prototype.py:153](../../advisory/tests/test_prototype.py#L153).
- `_validate_document(where, meta, body, row, language, classes, display)` — [advisory/prototype.py:223](../../advisory/prototype.py#L223) (through line 279).
  Return expression(s): `errors`; `[f'{where}: missing front matter keys {missing}']`; `errors + [f'{where}: references or evidence map has the wrong shape']`; `errors + [f'{where}: references_json or evidence_map_json is not valid JSON']`.
  Static call hints: [advisory/prototype.py:194](../../advisory/prototype.py#L194).
- `source_identity(topic_id, language)` — [advisory/prototype.py:282](../../advisory/prototype.py#L282) (through line 283).
  Return expression(s): `f'farmsra-rag:{topic_id}:{language}'`.
  Static call hints: [advisory/prototype.py:294](../../advisory/prototype.py#L294).
- `import_records(records)` — [advisory/prototype.py:286](../../advisory/prototype.py#L286) (through line 349).
  Idempotently store prototype documents. Returns counts of created/updated/unchanged.
  Return expression(s): `counts`.
  Storage/provider/transaction call names: `transaction.atomic`, `KnowledgeDocument.objects.get_or_create`, `document.versions.filter(approval_scope=Version.ApprovalScope.EDUCATIONAL_PROTOTYPE).update`, `Version.objects.create`.
  Static call hints: [advisory/prototype.py:356](../../advisory/prototype.py#L356), [advisory/tests/test_prototype.py:151](../../advisory/tests/test_prototype.py#L151), [advisory/tests/test_prototype.py:154](../../advisory/tests/test_prototype.py#L154).
- `import_archive(path, dry_run=False)` — [advisory/prototype.py:352](../../advisory/prototype.py#L352) (through line 356).
  Return expression(s): `(summary, import_records(records))`; `(summary, None)`.
  Static call hints: [advisory/management/commands/import_knowledge_archive.py:27](../../advisory/management/commands/import_knowledge_archive.py#L27), [advisory/tests/test_expanded_guides.py:51](../../advisory/tests/test_expanded_guides.py#L51), [advisory/tests/test_language_detection.py:167](../../advisory/tests/test_language_detection.py#L167), [advisory/tests/test_prototype.py:126](../../advisory/tests/test_prototype.py#L126), [advisory/tests/test_prototype.py:127](../../advisory/tests/test_prototype.py#L127), [advisory/tests/test_prototype.py:182](../../advisory/tests/test_prototype.py#L182).
- `get_prototype_collection()` — [advisory/prototype.py:359](../../advisory/prototype.py#L359) (through line 361).
  Return expression(s): `get_chroma_collection(COLLECTION_NAME)`.
  Static call hints: [advisory/prototype.py:400](../../advisory/prototype.py#L400), [advisory/prototype.py:415](../../advisory/prototype.py#L415), [advisory/prototype.py:564](../../advisory/prototype.py#L564).
- `_chunk_entries(version)` — [advisory/prototype.py:364](../../advisory/prototype.py#L364) (through line 396).
  Return expression(s): `entries`.
  Static call hints: [advisory/prototype.py:422](../../advisory/prototype.py#L422).
- `remove_prototype_chunks(version, collection=None)` — [advisory/prototype.py:399](../../advisory/prototype.py#L399) (through line 403).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `collection.get`, `collection.delete`.
  Static call hints: [advisory/management/commands/import_demo_guides.py:214](../../advisory/management/commands/import_demo_guides.py#L214), [advisory/prototype.py:417](../../advisory/prototype.py#L417).
- `index_prototype_version(version)` — [advisory/prototype.py:406](../../advisory/prototype.py#L406) (through line 447).
  Index (or re-index idempotently) one prototype version in the prototype collection.
  Return expression(s): `bool(eligible)`; `False`.
  Storage/provider/transaction call names: `version.save`, `collection.get`, `collection.add`, `collection.delete`.
  Static call hints: [advisory/knowledge.py:82](../../advisory/knowledge.py#L82), [advisory/management/commands/import_demo_guides.py:215](../../advisory/management/commands/import_demo_guides.py#L215), [advisory/prototype.py:453](../../advisory/prototype.py#L453).
- `index_all_prototype_versions()` — [advisory/prototype.py:450](../../advisory/prototype.py#L450) (through line 457).
  Return expression(s): `(indexed, failed)`.
  Static call hints: [advisory/management/commands/import_knowledge_archive.py:45](../../advisory/management/commands/import_knowledge_archive.py#L45), [advisory/tests/test_language_detection.py:173](../../advisory/tests/test_language_detection.py#L173), [advisory/tests/test_prototype.py:192](../../advisory/tests/test_prototype.py#L192), [advisory/tests/test_prototype.py:202](../../advisory/tests/test_prototype.py#L202), [advisory/tests/test_prototype.py:322](../../advisory/tests/test_prototype.py#L322).
- `_evidence_item(chunk_id, document, meta, text_en=None, language_fallback=False)` — [advisory/prototype.py:460](../../advisory/prototype.py#L460) (through line 481).
  Return expression(s): `{'chunk_id': chunk_id, 'source_id': meta.get('source_id', ''), 'text': document, 'text_en': text_en, 'url': meta.get('url', ''), 'title': meta.get('title', ''),`.
  Static call hints: [advisory/prototype.py:592](../../advisory/prototype.py#L592).
- `_ranked_english_chunks(collection, where, query, limit, language='en')` — [advisory/prototype.py:484](../../advisory/prototype.py#L484) (through line 534).
  Return expression(s): `ranked[:limit]`; `[]`; `{word.removeprefix('የ') if language == 'am' else word for word in tokens}`.
  Storage/provider/transaction call names: `collection.query`, `collection.get`.
  Static call hints: [advisory/prototype.py:574](../../advisory/prototype.py#L574), [advisory/prototype.py:581](../../advisory/prototype.py#L581), [advisory/prototype.py:580](../../advisory/prototype.py#L580), [advisory/tests/test_expanded_guides.py:22](../../advisory/tests/test_expanded_guides.py#L22), [advisory/tests/test_expanded_guides.py:30](../../advisory/tests/test_expanded_guides.py#L30).
- `_localized(collection, chunk, language)` — [advisory/prototype.py:537](../../advisory/prototype.py#L537) (through line 553).
  Return the chunk in the farmer's language, keeping the English twin for grounding.
  Return expression(s): `(chunk_id, text_en, meta, None, True)`; `(chunk_id, text_en, meta, None, False)`; `(twin['ids'][0], twin['documents'][0], twin['metadatas'][0], text_en, False)`.
  Storage/provider/transaction call names: `collection.get`.
  Static call hints: [advisory/prototype.py:584](../../advisory/prototype.py#L584).
- `retrieve_prototype_evidence(crop, condition, query, language='en', n_results=3, general_results=2)` — [advisory/prototype.py:556](../../advisory/prototype.py#L556) (through line 593).
  Exact crop/class guidance plus general guidance, ranked on English text.
  Return expression(s): `evidence`; `[]`.
  Static call hints: [advisory/services.py:28](../../advisory/services.py#L28), [advisory/tests/test_expanded_guides.py:82](../../advisory/tests/test_expanded_guides.py#L82), [advisory/tests/test_expanded_guides.py:75](../../advisory/tests/test_expanded_guides.py#L75).

### [advisory/selection.py](../../advisory/selection.py)

Selects the appropriate completed advisory version for display without pretending failed/pending versions are successful. Selection is separate from generation and historical storage.

- `advisory_state(case, language, *, enqueue=False)` — [advisory/selection.py:7](../../advisory/selection.py#L7) (through line 32).
  Return expression(s): `{'version': selected, 'historical': historical, 'job': job, 'status': status, 'stage': 'unavailable' if stale_execution else job.stage if job else 'preparing', `.
  Static call hints: [advisory/views.py:77](../../advisory/views.py#L77), [diagnoses/views.py:191](../../diagnoses/views.py#L191), [diagnoses/views.py:367](../../diagnoses/views.py#L367).

### [advisory/services.py](../../advisory/services.py)

Approved-evidence retrieval, Gemini structured generation and citation/chemical/presentation checks. Provider failure returns unavailable data rather than invented agricultural advice.

- `get_chroma_collection(name='agricultural_advisory')` — [advisory/services.py:13](../../advisory/services.py#L13) (through line 15).
  Return expression(s): `client.get_or_create_collection(name=name)`.
  Storage/provider/transaction call names: `client.get_or_create_collection`.
  Static call hints: [advisory/knowledge.py:73](../../advisory/knowledge.py#L73), [advisory/knowledge.py:102](../../advisory/knowledge.py#L102), [advisory/prototype.py:361](../../advisory/prototype.py#L361), [advisory/services.py:38](../../advisory/services.py#L38).
- `retrieve_evidence(crop, condition=None, query_texts=None, n_results=3, part_chars=60, language=None)` — [advisory/services.py:18](../../advisory/services.py#L18) (through line 33).
  Production-approved evidence, plus educational-prototype evidence only when enabled.
  Return expression(s): `(production or []) + prototype`; `production`; `None`.
  Static call hints: [advisory/chat.py:790](../../advisory/chat.py#L790), [advisory/tests/test_advisory_and_ingestion.py:236](../../advisory/tests/test_advisory_and_ingestion.py#L236), [advisory/tests/test_advisory_and_ingestion.py:344](../../advisory/tests/test_advisory_and_ingestion.py#L344), [advisory/tests/test_advisory_and_ingestion.py:373](../../advisory/tests/test_advisory_and_ingestion.py#L373), [advisory/tests/test_knowledge.py:189](../../advisory/tests/test_knowledge.py#L189), [advisory/tests/test_prototype.py:196](../../advisory/tests/test_prototype.py#L196).
- `retrieve_production_evidence(crop, condition=None, query_texts=None, n_results=3, part_chars=60)` — [advisory/services.py:36](../../advisory/services.py#L36) (through line 96).
  Return expression(s): `evidence`; `None`.
  Storage/provider/transaction call names: `collection.query`.
  Static call hints: [advisory/services.py:20](../../advisory/services.py#L20).
- `chemical_claims_are_safe(raw_generated_text, evidence_list)` — [advisory/services.py:98](../../advisory/services.py#L98) (through line 142).
  Return expression(s): `True`; `{token for token in re.findall('[a-z][a-z-]{2,}', text) if token not in stopwords}`; `False`.
  Static call hints: [advisory/chat.py:538](../../advisory/chat.py#L538), [advisory/chat.py:538](../../advisory/chat.py#L538), [advisory/services.py:371](../../advisory/services.py#L371).
- `format_advisory(sections, citations, language)` — [advisory/services.py:170](../../advisory/services.py#L170) (through line 177).
  Return expression(s): `'\n\n'.join(parts)`.
  Static call hints: [advisory/services.py:403](../../advisory/services.py#L403).
- `generate_advisory_payload(crop, condition, evidence_list, case_context=None, language='en', *, _nonchemical_retry=False, _uncertain_retry=False, _consistency_retry=False)` — [advisory/services.py:180](../../advisory/services.py#L180) (through line 406).
  Return expression(s): `(None, None, None)`; `(format_advisory(sections, citations, language), citations, sections)`; `generate_advisory_payload(crop, condition, evidence_list, case_context, language, _nonchemical_retry=_nonchemical_retry, _uncertain_retry=_uncertain_retry, _con`; `generate_advisory_payload(crop, condition, evidence_list, case_context, language, _nonchemical_retry=True, _uncertain_retry=_uncertain_retry, _consistency_retry`; `generate_advisory_payload(crop, condition, evidence_list, case_context, language, _nonchemical_retry=_nonchemical_retry, _uncertain_retry=True, _consistency_ret`.
  Storage/provider/transaction call names: `client.models.generate_content`.
  Static call hints: [advisory/services.py:366](../../advisory/services.py#L366), [advisory/services.py:376](../../advisory/services.py#L376), [advisory/services.py:398](../../advisory/services.py#L398), [advisory/services.py:410](../../advisory/services.py#L410), [advisory/tests/test_display.py:128](../../advisory/tests/test_display.py#L128), [advisory/tests/test_display.py:145](../../advisory/tests/test_display.py#L145).
- `generate_advisory(crop, condition, evidence_list, case_context=None, language='en')` — [advisory/services.py:409](../../advisory/services.py#L409) (through line 413).
  Return expression(s): `(content, citations)`.
  Static call hints: [advisory/tests/test_advisory_and_ingestion.py:253](../../advisory/tests/test_advisory_and_ingestion.py#L253), [advisory/tests/test_advisory_and_ingestion.py:269](../../advisory/tests/test_advisory_and_ingestion.py#L269), [advisory/tests/test_advisory_and_ingestion.py:295](../../advisory/tests/test_advisory_and_ingestion.py#L295).

### [advisory/templatetags/__init__.py](../../advisory/templatetags/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [advisory/templatetags/advisory_display.py](../../advisory/templatetags/advisory_display.py)

Template display filters for advisory sections, percentages and localized status labels; registered template hooks are active callers.

- `clean_advisory_text(value, version=None)` — [advisory/templatetags/advisory_display.py:11](../../advisory/templatetags/advisory_display.py#L11) (through line 12).
  Return expression(s): `clean_text(value, advisory_identifiers(version))`.
  Static call hints: [advisory/templatetags/advisory_display.py:36](../../advisory/templatetags/advisory_display.py#L36), [advisory/templatetags/advisory_display.py:22](../../advisory/templatetags/advisory_display.py#L22).
- `advisory_rows(version)` — [advisory/templatetags/advisory_display.py:15](../../advisory/templatetags/advisory_display.py#L15) (through line 46).
  Return expression(s): `rows`.
- `legacy_uncertain_advisory(version)` — [advisory/templatetags/advisory_display.py:50](../../advisory/templatetags/advisory_display.py#L50) (through line 51).
  Return expression(s): `legacy_uncertain(version)`.
- `unique_research_sources(sources)` — [advisory/templatetags/advisory_display.py:54](../../advisory/templatetags/advisory_display.py#L54) (through line 64).
  Return expression(s): `result`.

### [advisory/uncertainty.py](../../advisory/uncertainty.py)

Confidence-independent guidance policy, broad low-confidence query construction, placeholder/historical fallback recognition and uncertainty safety validation. It cannot prove unrestricted semantic entailment.

- `is_placeholder(value)` — [advisory/uncertainty.py:21](../../advisory/uncertainty.py#L21) (through line 22).
  Return expression(s): `str(value or '').strip().rstrip('.።').casefold() in PLACEHOLDERS`.
  Static call hints: [advisory/services.py:392](../../advisory/services.py#L392), [advisory/templatetags/advisory_display.py:25](../../advisory/templatetags/advisory_display.py#L25), [advisory/uncertainty.py:59](../../advisory/uncertainty.py#L59), [advisory/uncertainty.py:68](../../advisory/uncertainty.py#L68), [advisory/uncertainty.py:91](../../advisory/uncertainty.py#L91), [advisory/workflow.py:278](../../advisory/workflow.py#L278).
- `uncertain_context(context)` — [advisory/uncertainty.py:25](../../advisory/uncertainty.py#L25) (through line 39).
  Only the winning probability is stored; do not fabricate a distribution.
  Return expression(s): `result`.
  Storage/provider/transaction call names: `result.update`.
  Static call hints: [advisory/workflow.py:115](../../advisory/workflow.py#L115).
- `uncertain_queries(context)` — [advisory/uncertainty.py:42](../../advisory/uncertainty.py#L42) (through line 50).
  Return expression(s): `[context['crop'], 'Observed symptoms: ' + (context.get('symptoms') or 'not recorded')[:80], 'Unconfirmed image hypothesis: ' + (context.get('predicted_class') o`.
  Static call hints: [advisory/workflow.py:246](../../advisory/workflow.py#L246).
- `legacy_uncertain(version)` — [advisory/uncertainty.py:53](../../advisory/uncertainty.py#L53) (through line 60).
  Return expression(s): `bool(not getattr(version, 'is_generated', False) and context.get('is_uncertain') and isinstance(sections, dict) and any((is_placeholder(value) for value in sect`.
  Static call hints: [advisory/templatetags/advisory_display.py:20](../../advisory/templatetags/advisory_display.py#L20), [advisory/templatetags/advisory_display.py:51](../../advisory/templatetags/advisory_display.py#L51).
- `obsolete_fallback(version)` — [advisory/uncertainty.py:63](../../advisory/uncertainty.py#L63) (through line 78).
  Judge actual saved output, not the policy requested by its enqueuer.
  Return expression(s): `False`; `True`; `sections.get('diagnosis_summary') in {item['diagnosis_summary'] for locale in SAFE_SECTIONS.values() for item in locale.values()}`.
  Static call hints: [advisory/selection.py:9](../../advisory/selection.py#L9), [advisory/selection.py:16](../../advisory/selection.py#L16), [advisory/selection.py:10](../../advisory/selection.py#L10), [advisory/workflow.py:146](../../advisory/workflow.py#L146).
- `uncertain_sections_are_safe(sections, evidence)` — [advisory/uncertainty.py:81](../../advisory/uncertainty.py#L81) (through line 132).
  Reject placeholders, repeated filler, affirmative diagnoses and dosing.
  Return expression(s): `True`; `False`; `reject('missing_or_placeholder')`; `reject('repeated_section')`; `reject('operational_treatment')`.
  Static call hints: [advisory/services.py:394](../../advisory/services.py#L394).

### [advisory/urls.py](../../advisory/urls.py)

Named URL routing for this app; Django resolves these callbacks dynamically. Route names are compatibility contracts and were retained.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [advisory/views.py](../../advisory/views.py)

Authorized advisory generation/status, chat request/history endpoints, action-progress compatibility and knowledge-library pages. Job submission does not replace worker execution.

Cross-app imports (including guarded/lazy imports): `diagnoses`, `users`.

- `generate_case_advisory(request, case_id)` — [advisory/views.py:23](../../advisory/views.py#L23) (through line 49).
  Return expression(s): `redirect('case-detail', case_id=case.id)`; `JsonResponse({'status': job.status, 'error': job.error_message, 'detail_url': request.build_absolute_uri(redirect('case-detail', case_id=case.id).url)})`.
- `update_action(request, action_id)` — [advisory/views.py:54](../../advisory/views.py#L54) (through line 68).
  Return expression(s): `redirect(reverse('case-detail', args=[action.advisory_version.diagnosis_id]) + '#follow-ups')`.
  Storage/provider/transaction call names: `form.save`, `action.save`.
- `advisory_status(request, case_id)` — [advisory/views.py:73](../../advisory/views.py#L73) (through line 87).
  Return expression(s): `JsonResponse({'status': state['status'], 'stage': state['stage'], 'error': state['error'], 'retry_available': state['status'] == 'failed', 'version_id': str(ver`.
- `_chat_page(request, case, form, error=None, status=200)` — [advisory/views.py:90](../../advisory/views.py#L90) (through line 110).
  Return expression(s): `render(request, 'advisory/chat.html', {'case': case, 'form': form, 'chat_messages': chat_messages, 'error': error, 'chat_weather': build_chat_context(request.us`.
  Storage/provider/transaction call names: `AIChatSession.objects.filter(case=case, farmer=request.user).first`, `AIChatSession.objects.filter`.
  Static call hints: [advisory/views.py:318](../../advisory/views.py#L318), [advisory/views.py:322](../../advisory/views.py#L322), [advisory/views.py:328](../../advisory/views.py#L328).
- `_send_question(request, case, question, token, language)` — [advisory/views.py:113](../../advisory/views.py#L113) (through line 171).
  Save the question and reply; return an error message or None.
  Return expression(s): `None`; `_('This conversation has reached its question limit.')`; `_('Too many questions in the last hour. Please try again later.')`; `str(exc)`; `_('The assistant is unavailable. Retry your question.')`.
  Storage/provider/transaction call names: `transaction.atomic`, `AIChatSession.objects.get_or_create`, `AIChatSession.objects.select_for_update().get`, `AIChatMessage.objects.filter(session__farmer=request.user, role=AIChatMessage.Role.FARMER, created_at__gte=timezone.now() - timedelta(hours=1)).count`, `AIChatMessage.objects.create`, `AIChatMessage.objects.filter(session=session, client_token=token).delete`, `session.save`, `AIChatSession.objects.select_for_update`, `AIChatMessage.objects.filter`.
  Static call hints: [advisory/views.py:324](../../advisory/views.py#L324).
- `_message_data(message)` — [advisory/views.py:174](../../advisory/views.py#L174) (through line 179).
  Return expression(s): `{'id': message.id, 'role': message.role, 'kind': message.kind, 'content': chat.display_answer(message.content, message.sources) if message.role == 'assistant' e`.
  Static call hints: [advisory/views.py:186](../../advisory/views.py#L186).
- `_session_data(session)` — [advisory/views.py:182](../../advisory/views.py#L182) (through line 187).
  Return expression(s): `{'id': str(session.id), 'case_id': str(session.case_id) if session.case_id else None, 'messages': [_message_data(item) for item in session.messages.all()]}`.
  Static call hints: [advisory/views.py:214](../../advisory/views.py#L214), [advisory/views.py:307](../../advisory/views.py#L307), [advisory/views.py:269](../../advisory/views.py#L269).
- `global_chat_state(request)` — [advisory/views.py:192](../../advisory/views.py#L192) (through line 225).
  Return expression(s): `JsonResponse({'general_session': str(general.id), 'sessions': [_session_data(item) for item in sessions], 'cases': [{'id': str(case.id), 'reference': case.refer`.
  Storage/provider/transaction call names: `AIChatSession.objects.get_or_create`, `AIChatSession.objects.filter(farmer=request.user).filter(Q(case__isnull=True) | Q(case__farmer=request.user)).select_related`, `AIChatSession.objects.filter(farmer=request.user).filter`, `AIChatSession.objects.filter`.
- `global_chat_send(request)` — [advisory/views.py:230](../../advisory/views.py#L230) (through line 307).
  Return expression(s): `JsonResponse({'session': _session_data(session), 'request_id': chat._correlation.get()})`; `JsonResponse({'error': _('Check the question and selected crop or case.')}, status=400)`; `JsonResponse({'duplicate': True, 'session': _session_data(session)})`; `JsonResponse({'error': _('This conversation has reached its question limit.')}, status=429)`; `JsonResponse({'error': _('Too many questions in the last hour. Please try again later.')}, status=429)`.
  Storage/provider/transaction call names: `transaction.atomic`, `AIChatSession.objects.get_or_create`, `AIChatSession.objects.select_for_update().get`, `AIChatMessage.objects.filter(session__farmer=request.user, role=AIChatMessage.Role.FARMER, created_at__gte=timezone.now() - timedelta(hours=1)).count`, `AIChatMessage.objects.create`, `session.save`, `session.messages.filter(client_token=token).delete`, `AIChatSession.objects.select_for_update`, `AIChatMessage.objects.filter`.
- `case_chat(request, case_id)` — [advisory/views.py:312](../../advisory/views.py#L312) (through line 329).
  Return expression(s): `redirect('case-chat', case_id=case.id)`; `redirect('case-detail', case_id=case.id)`; `_chat_page(request, case, ChatQuestionForm())`; `_chat_page(request, case, form, status=400)`; `_chat_page(request, case, form, error=error)`.
- `guidance_library(request)` — [advisory/views.py:333](../../advisory/views.py#L333) (through line 354).
  Return expression(s): `render(request, 'advisory/library.html', {'documents': library.filter_documents(documents, crop, condition, query), 'total_documents': len(documents), 'all_docu`.

### [advisory/workflow.py](../../advisory/workflow.py)

Durable version creation, idempotency, stale-job claims, ownership-fenced completion/failure and result mirroring. Legacy fallback constants remain solely for historical recognition and action compatibility.

Cross-app imports (including guarded/lazy imports): `users`, `weather`.

- `_context_key(case, language, context)` — [advisory/workflow.py:91](../../advisory/workflow.py#L91) (through line 99).
  Return expression(s): `hashlib.sha256(payload.encode('utf-8')).hexdigest()`.
  Static call hints: [advisory/workflow.py:127](../../advisory/workflow.py#L127).
- `enqueue_for_case(case, farmer, language=None)` — [advisory/workflow.py:102](../../advisory/workflow.py#L102) (through line 173).
  Return expression(s): `job`.
  Storage/provider/transaction call names: `transaction.atomic`, `type(case).objects.select_for_update().get`, `AdvisoryResult.objects.filter(diagnosis=case).first`, `AdvisoryGenerationJob.objects.select_for_update().filter(idempotency_key=key).first`, `AdvisoryVersion.objects.create`, `AdvisoryVersion.objects.filter(pk=historical.pk).update`, `AdvisoryGenerationJob.objects.create`, `job.save`, `version.save`, `type(case).objects.select_for_update`.
  Static call hints: [advisory/selection.py:22](../../advisory/selection.py#L22), [advisory/tests/test_claim_ownership.py:24](../../advisory/tests/test_claim_ownership.py#L24), [advisory/tests/test_persistent_output.py:79](../../advisory/tests/test_persistent_output.py#L79), [advisory/tests/test_persistent_output.py:139](../../advisory/tests/test_persistent_output.py#L139), [advisory/tests/test_persistent_output.py:150](../../advisory/tests/test_persistent_output.py#L150), [advisory/tests/test_persistent_output.py:151](../../advisory/tests/test_persistent_output.py#L151).
- `claim_next_job(job_id=None)` — [advisory/workflow.py:176](../../advisory/workflow.py#L176) (through line 198).
  Return expression(s): `job`; `None`.
  Storage/provider/transaction call names: `transaction.atomic`, `AdvisoryGenerationJob.objects.select_for_update(skip_locked=True).filter(**{'pk': job_id} if job_id else {}).filter(status__in=[AdvisoryGenerationJob.Status.PENDING, AdvisoryGenerationJob.Status.RUNNING]).filter(models.Q(status=AdvisoryGenerationJob.Status.PENDING) | models.Q(claimed_at__lte=stale)).order_by('created_at').first`, `job.save`, `AdvisoryVersion.objects.filter(pk=job.advisory_version_id).update`, `AdvisoryGenerationJob.objects.select_for_update(skip_locked=True).filter(**{'pk': job_id} if job_id else {}).filter(status__in=[AdvisoryGenerationJob.Status.PENDING, AdvisoryGenerationJob.Status.RUNNING]).filter(models.Q(status=AdvisoryGenerationJob.Status.PENDING) | models.Q(claimed_at__lte=stale)).order_by`, `AdvisoryVersion.objects.filter`, `AdvisoryGenerationJob.objects.select_for_update(skip_locked=True).filter(**{'pk': job_id} if job_id else {}).filter(status__in=[AdvisoryGenerationJob.Status.PENDING, AdvisoryGenerationJob.Status.RUNNING]).filter`, `AdvisoryGenerationJob.objects.select_for_update(skip_locked=True).filter(**{'pk': job_id} if job_id else {}).filter`, `AdvisoryGenerationJob.objects.select_for_update(skip_locked=True).filter`, `AdvisoryGenerationJob.objects.select_for_update`.
  Static call hints: [advisory/management/commands/run_advisory_worker.py:20](../../advisory/management/commands/run_advisory_worker.py#L20), [advisory/management/commands/run_advisory_worker.py:20](../../advisory/management/commands/run_advisory_worker.py#L20), [advisory/tests/test_advisory_and_ingestion.py:101](../../advisory/tests/test_advisory_and_ingestion.py#L101), [advisory/tests/test_advisory_and_ingestion.py:111](../../advisory/tests/test_advisory_and_ingestion.py#L111), [advisory/tests/test_advisory_and_ingestion.py:143](../../advisory/tests/test_advisory_and_ingestion.py#L143), [advisory/tests/test_advisory_and_ingestion.py:165](../../advisory/tests/test_advisory_and_ingestion.py#L165).
- `fail_claimed_job(job_id, claim_time)` — [advisory/workflow.py:201](../../advisory/workflow.py#L201) (through line 220).
  Fail only the execution that raised; a reclaimed job belongs to its new worker.
  Return expression(s): `False`; `True`.
  Storage/provider/transaction call names: `transaction.atomic`, `AdvisoryGenerationJob.objects.select_for_update().filter(pk=job_id, status=AdvisoryGenerationJob.Status.RUNNING, claimed_at=claim_time).first`, `AdvisoryGenerationJob.objects.filter(pk=job.pk, claimed_at=claim_time, status='running').update`, `AdvisoryVersion.objects.filter(pk=job.advisory_version_id, status='running').update`, `AdvisoryGenerationJob.objects.select_for_update().filter`, `AdvisoryGenerationJob.objects.filter`, `AdvisoryVersion.objects.filter`, `AdvisoryGenerationJob.objects.select_for_update`.
  Static call hints: [advisory/management/commands/run_advisory_worker.py:31](../../advisory/management/commands/run_advisory_worker.py#L31), [advisory/tests/test_claim_ownership.py:100](../../advisory/tests/test_claim_ownership.py#L100), [advisory/tests/test_claim_ownership.py:107](../../advisory/tests/test_claim_ownership.py#L107), [advisory/tests/test_claim_ownership.py:111](../../advisory/tests/test_claim_ownership.py#L111), [advisory/tests/test_claim_ownership.py:122](../../advisory/tests/test_claim_ownership.py#L122).
- `execute_job(job, retrieve_func=None, generate_func=None)` — [advisory/workflow.py:223](../../advisory/workflow.py#L223) (through line 325).
  Return expression(s): `job`.
  Storage/provider/transaction call names: `transaction.atomic`, `AdvisoryGenerationJob.objects.select_for_update().get`, `AdvisoryVersion.objects.select_for_update().get`, `job.save`, `AdvisoryGenerationJob.objects.filter(pk=job.pk, status=job.Status.RUNNING, claimed_at=claim_time).update`, `version.save`, `AdvisoryResult.objects.update_or_create`, `AdvisoryGenerationJob.objects.select_for_update`, `AdvisoryVersion.objects.select_for_update`, `AdvisoryGenerationJob.objects.filter`.
  Static call hints: [advisory/management/commands/run_advisory_worker.py:25](../../advisory/management/commands/run_advisory_worker.py#L25), [advisory/tests/test_advisory_and_ingestion.py:101](../../advisory/tests/test_advisory_and_ingestion.py#L101), [advisory/tests/test_advisory_and_ingestion.py:111](../../advisory/tests/test_advisory_and_ingestion.py#L111), [advisory/tests/test_advisory_and_ingestion.py:143](../../advisory/tests/test_advisory_and_ingestion.py#L143), [advisory/tests/test_advisory_and_ingestion.py:165](../../advisory/tests/test_advisory_and_ingestion.py#L165), [advisory/tests/test_advisory_and_ingestion.py:403](../../advisory/tests/test_advisory_and_ingestion.py#L403).
- `generate_for_case(case, farmer, language=None, retrieve_func=None, generate_func=None)` — [advisory/workflow.py:328](../../advisory/workflow.py#L328) (through line 339).
  Compatibility helper for synchronous tests and administrative callers.
  Return expression(s): `job`; `execute_job(job, retrieve_func, generate_func)`.
  Storage/provider/transaction call names: `AdvisoryGenerationJob.objects.filter(pk=job.pk).update`, `AdvisoryGenerationJob.objects.filter`.
  Static call hints: [advisory/tests/test_advisory_and_ingestion.py:73](../../advisory/tests/test_advisory_and_ingestion.py#L73), [advisory/tests/test_advisory_and_ingestion.py:86](../../advisory/tests/test_advisory_and_ingestion.py#L86), [advisory/tests/test_persistent_output.py:105](../../advisory/tests/test_persistent_output.py#L105), [advisory/tests/test_persistent_output.py:116](../../advisory/tests/test_persistent_output.py#L116), [advisory/tests/test_persistent_output.py:131](../../advisory/tests/test_persistent_output.py#L131), [advisory/tests/test_uncertain_advisories.py:120](../../advisory/tests/test_uncertain_advisories.py#L120).

## weather

### [weather/__init__.py](../../weather/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [weather/admin.py](../../weather/admin.py)

Django administrator registrations for geographic and weather records.

- `class WeatherContextAdmin(admin.ModelAdmin)` — [weather/admin.py:7](../../weather/admin.py#L7) (through line 9).

### [weather/admin_forms.py](../../weather/admin_forms.py)

Dropdown-only administrative registration mixin. Saves at the most specific valid available level and does not require precise coordinates or a map.

- `class AdministrativeLocationMixin()` — [weather/admin_forms.py:10](../../weather/admin_forms.py#L10) (through line 59).
- `__init__(self, *args, **kwargs)` — [weather/admin_forms.py:11](../../weather/admin_forms.py#L11) (through line 20).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(active=True, level__gt=0).filter`, `AdministrativeArea.objects.filter`.
- `location_config(self)` — [weather/admin_forms.py:23](../../weather/admin_forms.py#L23) (through line 27).
  Return expression(s): `{'country': self['country'].value(), 'chain': [p.pk for p in node.ancestors() if p.level] if node else [], 'hierarchies': getattr(settings, 'FARM_ADMIN_HIERARCH`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(pk=area_id).first`, `AdministrativeArea.objects.filter`.
- `clean(self)` — [weather/admin_forms.py:29](../../weather/admin_forms.py#L29) (through line 39).
  Return expression(s): `values`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(country_code=country, level=0, active=True).first`, `AdministrativeArea.objects.filter`.
- `save(self, commit=True)` — [weather/admin_forms.py:41](../../weather/admin_forms.py#L41) (through line 59).
  Return expression(s): `instance`.
  Storage/provider/transaction call names: `super().save`, `instance.save`.

### [weather/apps.py](../../weather/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class WeatherConfig(AppConfig)` — [weather/apps.py:4](../../weather/apps.py#L4) (through line 6).

### [weather/case_state.py](../../weather/case_state.py)

Case-page weather presentation state and per-case/location attempt keys/statuses. This composes current/history/unavailable information without inventing observations.

- `resolved_case(case)` — [weather/case_state.py:11](../../weather/case_state.py#L11) (through line 12).
  Return expression(s): `registered_weather_location(case.farmer, case.registered_crop, case, resolve_missing=False)`.
  Static call hints: [weather/case_state.py:16](../../weather/case_state.py#L16), [weather/case_state.py:27](../../weather/case_state.py#L27), [weather/case_state.py:39](../../weather/case_state.py#L39).
- `attempt_key(case)` — [weather/case_state.py:15](../../weather/case_state.py#L15) (through line 19).
  Return expression(s): `f'case-weather-attempt:{case.pk}:{digest}'`.
  Static call hints: [weather/case_state.py:23](../../weather/case_state.py#L23), [weather/case_state.py:53](../../weather/case_state.py#L53), [weather/case_state.py:52](../../weather/case_state.py#L52), [weather/current.py:50](../../weather/current.py#L50), [weather/views.py:245](../../weather/views.py#L245).
- `record_attempt(case, status)` — [weather/case_state.py:22](../../weather/case_state.py#L22) (through line 23).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `cache.set`.
  Static call hints: [weather/current.py:53](../../weather/current.py#L53), [weather/current.py:80](../../weather/current.py#L80), [weather/current.py:66](../../weather/current.py#L66), [weather/current.py:72](../../weather/current.py#L72), [weather/current.py:58](../../weather/current.py#L58), [weather/current.py:62](../../weather/current.py#L62).
- `provider_failure_status(case)` — [weather/case_state.py:26](../../weather/case_state.py#L26) (through line 31).
  Return expression(s): `cache.get(key + '_failure_reason') or 'provider_failure'`; `'coordinates_unavailable'`.
  Storage/provider/transaction call names: `cache.get`.
  Static call hints: [weather/current.py:65](../../weather/current.py#L65), [weather/services.py:596](../../weather/services.py#L596), [weather/views.py:253](../../weather/views.py#L253).
- `case_weather_state(case, *, refresh=False)` — [weather/case_state.py:34](../../weather/case_state.py#L34) (through line 66).
  Return expression(s): `dict(visible=selected, location=name or (point or {}).get('name'), point=point, weather=weather, status=status, source=source, cached=bool(lookup and lookup.get`.
  Storage/provider/transaction call names: `cache.get`.
  Static call hints: [diagnoses/views.py:233](../../diagnoses/views.py#L233), [diagnoses/views.py:373](../../diagnoses/views.py#L373), [weather/tests/test_diagnosis_weather.py:110](../../weather/tests/test_diagnosis_weather.py#L110), [weather/tests/test_diagnosis_weather.py:116](../../weather/tests/test_diagnosis_weather.py#L116), [weather/tests/test_diagnosis_weather.py:122](../../weather/tests/test_diagnosis_weather.py#L122), [weather/tests/test_diagnosis_weather.py:129](../../weather/tests/test_diagnosis_weather.py#L129).

### [weather/coordinates.py](../../weather/coordinates.py)

Validated saved geographic coordinates and their provenance/address binding; avoids reusing a point after its associated address changes.

- `class RegisteredCoordinates(models.Model)` — [weather/coordinates.py:6](../../weather/coordinates.py#L6) (through line 22).
- `class Meta()` — [weather/coordinates.py:15](../../weather/coordinates.py#L15) (through line 22).
- `address_for(instance)` — [weather/coordinates.py:25](../../weather/coordinates.py#L25) (through line 26).
  Return expression(s): `instance.location if hasattr(instance, 'location') else instance.farm_location`.
  Static call hints: [weather/coordinates.py:33](../../weather/coordinates.py#L33), [weather/coordinates.py:35](../../weather/coordinates.py#L35), [weather/coordinates.py:46](../../weather/coordinates.py#L46), [weather/location_forms.py:30](../../weather/location_forms.py#L30), [weather/location_forms.py:110](../../weather/location_forms.py#L110), [weather/views.py:173](../../weather/views.py#L173).
- `saved_coordinates(instance)` — [weather/coordinates.py:29](../../weather/coordinates.py#L29) (through line 37).
  Return expression(s): `None`; `{'name': address_for(instance), 'lat': instance.latitude, 'lon': instance.longitude, 'precision': instance.coordinate_precision, 'coordinate_source': instance.c`.
  Static call hints: [diagnoses/locations.py:22](../../diagnoses/locations.py#L22), [weather/location_forms.py:28](../../weather/location_forms.py#L28), [weather/services.py:389](../../weather/services.py#L389), [weather/services.py:517](../../weather/services.py#L517), [weather/services.py:519](../../weather/services.py#L519), [weather/services.py:525](../../weather/services.py#L525).
- `save_coordinates(instance, lat, lon, source, precision, expected_address=None)` — [weather/coordinates.py:40](../../weather/coordinates.py#L40) (through line 65).
  Do not overwrite concurrent address edits or a farmer-confirmed map pin.
  Return expression(s): `True`; `False`.
  Storage/provider/transaction call names: `instance._meta.model.objects.filter`, `query.update`.
  Static call hints: [advisory/tests/test_advisory_and_ingestion.py:216](../../advisory/tests/test_advisory_and_ingestion.py#L216), [advisory/tests/test_advisory_and_ingestion.py:317](../../advisory/tests/test_advisory_and_ingestion.py#L317), [advisory/tests/test_chat.py:307](../../advisory/tests/test_chat.py#L307), [advisory/tests/test_chat_reliability.py:54](../../advisory/tests/test_chat_reliability.py#L54), [advisory/tests/test_uncertain_advisories.py:96](../../advisory/tests/test_uncertain_advisories.py#L96), [crops/tests/test_crops.py:14](../../crops/tests/test_crops.py#L14).

### [weather/current.py](../../weather/current.py)

Current-observation freshness, request locking and atomic current-pointer replacement while preserving earlier observations. It refuses stale responses; it is not the historical completion-time capture workflow.

- `observation_is_current(weather)` — [weather/current.py:14](../../weather/current.py#L14) (through line 16).
  Return expression(s): `bool(weather and weather.observed_at and (abs(timezone.now() - weather.observed_at) <= timedelta(minutes=settings.WEATHER_STALE_AFTER_MINUTES)))`.
  Static call hints: [weather/current.py:71](../../weather/current.py#L71).
- `save_current_observation(case, values)` — [weather/current.py:19](../../weather/current.py#L19) (through line 34).
  Serialize the current pointer; never overwrite or duplicate a historical row.
  Return expression(s): `(current, True)`; `(existing, False)`.
  Storage/provider/transaction call names: `transaction.atomic`, `type(case).objects.select_for_update().get`, `WeatherContext.objects.filter(diagnosis=case).first`, `WeatherSnapshot.objects.get_or_create`, `type(case).objects.select_for_update`, `WeatherContext.objects.filter`.
  Static call hints: [weather/current.py:75](../../weather/current.py#L75).
- `current_case_weather(case, *, force_refresh=False)` — [weather/current.py:37](../../weather/current.py#L37) (through line 85).
  Provider cache, not the historical database observation, controls freshness.
  Return expression(s): `dict(status='coordinates_unavailable', weather=None, point_unavailable=True)`; `dict(status='pending', weather=None)`; `dict(status='available', weather=weather, updated=updated, cached=bool(data.get('cached')), refresh_limited=bool(data.get('refresh_limited')))`; `dict(status='missing_location', weather=None, point_unavailable=True)`; `dict(status=status, weather=None)`.
  Storage/provider/transaction call names: `cache.add`, `case._state.fields_cache.pop`, `cache.delete`.
  Static call hints: [weather/case_state.py:38](../../weather/case_state.py#L38), [weather/services.py:460](../../weather/services.py#L460), [weather/tests/test_current_weather.py:56](../../weather/tests/test_current_weather.py#L56), [weather/tests/test_current_weather.py:86](../../weather/tests/test_current_weather.py#L86), [weather/tests/test_current_weather.py:92](../../weather/tests/test_current_weather.py#L92), [weather/tests/test_current_weather.py:98](../../weather/tests/test_current_weather.py#L98).

### [weather/geocoding.py](../../weather/geocoding.py)

Address normalization, duplicate/farm-label removal, spelling alternatives and country/region-validated provider candidates. It is not the local administrative dropdown database.

- `class GeocodeResults(list)` — [weather/geocoding.py:20](../../weather/geocoding.py#L20) (through line 23).
  Static call hints: [weather/geocoding.py:66](../../weather/geocoding.py#L66), [weather/geocoding.py:65](../../weather/geocoding.py#L65), [weather/geocoding.py:116](../../weather/geocoding.py#L116), [weather/geocoding.py:121](../../weather/geocoding.py#L121), [weather/services.py:94](../../weather/services.py#L94), [weather/tests/test_farm_registration.py:286](../../weather/tests/test_farm_registration.py#L286).
- `__init__(self, values=(), unavailable=False)` — [weather/geocoding.py:21](../../weather/geocoding.py#L21) (through line 23).
  No explicit return; inspect side effects/framework hook contract.
- `class LocationError(str)` — [weather/geocoding.py:26](../../weather/geocoding.py#L26) (through line 30).
  Static call hints: [weather/geocoding.py:141](../../weather/geocoding.py#L141), [weather/geocoding.py:140](../../weather/geocoding.py#L140), [weather/services.py:305](../../weather/services.py#L305), [weather/services.py:523](../../weather/services.py#L523), [weather/services.py:490](../../weather/services.py#L490), [weather/services.py:493](../../weather/services.py#L493).
- `__new__(cls, message, code='geocoding_failed')` — [weather/geocoding.py:27](../../weather/geocoding.py#L27) (through line 30).
  Return expression(s): `obj`.
- `canonical(value)` — [weather/geocoding.py:33](../../weather/geocoding.py#L33) (through line 40).
  Return expression(s): `value`; `'mekelle'`; `'adihaki'`.
  Static call hints: [weather/geocoding.py:48](../../weather/geocoding.py#L48), [weather/geocoding.py:57](../../weather/geocoding.py#L57), [weather/geocoding.py:112](../../weather/geocoding.py#L112), [weather/geocoding.py:113](../../weather/geocoding.py#L113), [weather/geocoding.py:108](../../weather/geocoding.py#L108), [weather/geocoding.py:108](../../weather/geocoding.py#L108).
- `geographic_parts(location)` — [weather/geocoding.py:43](../../weather/geocoding.py#L43) (through line 52).
  Remove labels and repeated administrative levels; keep the stored address intact.
  Return expression(s): `result`.
  Static call hints: [weather/geocoding.py:112](../../weather/geocoding.py#L112), [weather/geocoding.py:128](../../weather/geocoding.py#L128), [weather/geocoding.py:158](../../weather/geocoding.py#L158), [weather/geography_views.py:35](../../weather/geography_views.py#L35), [weather/geography_views.py:116](../../weather/geography_views.py#L116), [weather/services.py:264](../../weather/services.py#L264).
- `town_options(town, country, region)` — [weather/geocoding.py:55](../../weather/geocoding.py#L55) (through line 66).
  Return expression(s): `GeocodeResults(unavailable=unavailable)`; `result`; `GeocodeResults(unavailable=True)`.
  Static call hints: [weather/geocoding.py:137](../../weather/geocoding.py#L137), [weather/geography_views.py:39](../../weather/geography_views.py#L39), [weather/services.py:302](../../weather/services.py#L302).
- `distance_km(a, b)` — [weather/geocoding.py:69](../../weather/geocoding.py#L69) (through line 74).
  Return expression(s): `6371 * 2 * math.asin(min(1, math.sqrt(value)))`.
  Static call hints: [weather/geocoding.py:102](../../weather/geocoding.py#L102).
- `photon_candidates(query, anchor, country, region)` — [weather/geocoding.py:77](../../weather/geocoding.py#L77) (through line 123).
  OSM address search. Never accept a POI as an exact farm address.
  Return expression(s): `result`; `cached`.
  Storage/provider/transaction call names: `cache.get`, `cache.set`, `urllib.request.urlopen`.
  Static call hints: [weather/geocoding.py:162](../../weather/geocoding.py#L162), [weather/tests/test_location_resolution.py:210](../../weather/tests/test_location_resolution.py#L210), [weather/tests/test_location_resolution.py:213](../../weather/tests/test_location_resolution.py#L213), [weather/tests/test_location_resolution.py:225](../../weather/tests/test_location_resolution.py#L225), [weather/tests/test_location_resolution.py:230](../../weather/tests/test_location_resolution.py#L230).
- `resolve_hierarchical_address(location, country_code=None, region=None, town_hint=None)` — [weather/geocoding.py:126](../../weather/geocoding.py#L126) (through line 167).
  Return expression(s): `({**anchor, 'precision': 'town', 'provider': 'Open-Meteo geocoding'}, None)`; `(None, LocationError(_('The address could not be resolved precisely. Select your farm on the map.')))`; `(None, _('The address could not be resolved precisely. Select your farm on the map.'))`; `(None, LocationError(_('Geocoding service is temporarily unavailable. Your registered location has been kept. Select your farm on the map or try again later.'),`; `(candidates[0], None)`.
  Static call hints: [weather/services.py:266](../../weather/services.py#L266).

### [weather/geography.py](../../weather/geography.py)

Read-only administrative data transformations, geometry containment/representative points and import source loading. An administrative representative point is never claimed as an exact farm pin.

- `rings(geometry)` — [weather/geography.py:10](../../weather/geography.py#L10) (through line 17).
  Return expression(s): `[]`; `[geometry['coordinates']]`; `geometry['coordinates']`.
  Static call hints: [weather/geography.py:33](../../weather/geography.py#L33), [weather/geography.py:37](../../weather/geography.py#L37), [weather/geography.py:44](../../weather/geography.py#L44), [weather/geography.py:74](../../weather/geography.py#L74).
- `in_ring(x, y, ring)` — [weather/geography.py:20](../../weather/geography.py#L20) (through line 28).
  Return expression(s): `inside`; `True`.
  Static call hints: [weather/geography.py:32](../../weather/geography.py#L32), [weather/geography.py:32](../../weather/geography.py#L32).
- `contains(geometry, lat, lon)` — [weather/geography.py:31](../../weather/geography.py#L31) (through line 33).
  Return expression(s): `any((in_ring(lon, lat, polygon[0]) and (not any((in_ring(lon, lat, hole) for hole in polygon[1:]))) for polygon in rings(geometry) if polygon))`.
  Static call hints: [weather/geography.py:56](../../weather/geography.py#L56), [weather/geography.py:68](../../weather/geography.py#L68), [weather/geography.py:76](../../weather/geography.py#L76), [weather/geography_views.py:46](../../weather/geography_views.py#L46), [weather/geography_views.py:138](../../weather/geography_views.py#L138), [weather/location_forms.py:87](../../weather/location_forms.py#L87).
- `bounds(geometry)` — [weather/geography.py:36](../../weather/geography.py#L36) (through line 38).
  Return expression(s): `(min((p[0] for p in points)), min((p[1] for p in points)), max((p[0] for p in points)), max((p[1] for p in points))) if points else None`.
  Static call hints: [weather/geography.py:67](../../weather/geography.py#L67).
- `representative_point(geometry)` — [weather/geography.py:41](../../weather/geography.py#L41) (through line 58).
  Interior scanline point, used only for administrative parent linkage/map center.
  Return expression(s): `[best[1], best[2]] if best else None`.
  Static call hints: [weather/geography.py:62](../../weather/geography.py#L62), [weather/geography_views.py:103](../../weather/geography_views.py#L103), [weather/geography_views.py:100](../../weather/geography_views.py#L100), [weather/services.py:409](../../weather/services.py#L409).
- `consistent_parent(geometry, parents, level)` — [weather/geography.py:61](../../weather/geography.py#L61) (through line 78).
  Return expression(s): `parent`; `None`.
  Static call hints: [weather/management/commands/import_geography.py:52](../../weather/management/commands/import_geography.py#L52), [weather/management/commands/import_ocha_geography.py:84](../../weather/management/commands/import_ocha_geography.py#L84), [weather/management/commands/validate_geography.py:23](../../weather/management/commands/validate_geography.py#L23).
- `fetch_json(url)` — [weather/geography.py:81](../../weather/geography.py#L81) (through line 84).
  Return expression(s): `json.load(response)`.
  Storage/provider/transaction call names: `urllib.request.urlopen`.
  Static call hints: [weather/management/commands/import_geography.py:37](../../weather/management/commands/import_geography.py#L37), [weather/management/commands/import_geography.py:38](../../weather/management/commands/import_geography.py#L38), [weather/management/commands/import_ocha_geography.py:79](../../weather/management/commands/import_ocha_geography.py#L79), [weather/management/commands/import_ocha_geography.py:35](../../weather/management/commands/import_ocha_geography.py#L35), [weather/management/commands/import_ocha_geography.py:80](../../weather/management/commands/import_ocha_geography.py#L80).
- `country_choices()` — [weather/geography.py:87](../../weather/geography.py#L87) (through line 89).
  Return expression(s): `choices or [('ET', 'Ethiopia'), ('KE', 'Kenya')]`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(level=0, active=True).values_list`, `AdministrativeArea.objects.filter`.
  Static call hints: [diagnoses/forms.py:71](../../diagnoses/forms.py#L71), [weather/admin_forms.py:16](../../weather/admin_forms.py#L16), [weather/location_forms.py:13](../../weather/location_forms.py#L13).
- `structured_values(area, country)` — [weather/geography.py:92](../../weather/geography.py#L92) (through line 106).
  Return expression(s): `values`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(country_code=country, level=0, active=True).first`, `AdministrativeArea.objects.filter`.
  Static call hints: [diagnoses/locations.py:34](../../diagnoses/locations.py#L34), [weather/admin_forms.py:44](../../weather/admin_forms.py#L44), [weather/location_forms.py:89](../../weather/location_forms.py#L89), [weather/location_forms.py:98](../../weather/location_forms.py#L98).
- `formatted_address(values)` — [weather/geography.py:109](../../weather/geography.py#L109) (through line 111).
  Return expression(s): `', '.join(dict.fromkeys((v for v in [values.get('locality'), values.get('ward'), values.get('subcounty'), values.get('region'), values.get('country_name')] if v`.
  Static call hints: [diagnoses/locations.py:35](../../diagnoses/locations.py#L35), [weather/admin_forms.py:48](../../weather/admin_forms.py#L48), [weather/location_forms.py:104](../../weather/location_forms.py#L104).

### [weather/geography_views.py](../../weather/geography_views.py)

Paginated/searchable administrative child options and geographically checked locality suggestions. Labels localize; original geographic names remain unchanged.

- `division_label(name)` — [weather/geography_views.py:21](../../weather/geography_views.py#L21) (through line 30).
  Return expression(s): `{'Region': _('Region'), 'County': _('County'), 'Zone': _('Zone'), 'Woreda': _('Woreda'), 'Kebele': _('Kebele'), 'Ward': _('Ward'), 'Subcounty': _('Subcounty'), `.
  Static call hints: [weather/geography_views.py:97](../../weather/geography_views.py#L97), [weather/geography_views.py:98](../../weather/geography_views.py#L98).
- `city_fallback(query, country, area)` — [weather/geography_views.py:33](../../weather/geography_views.py#L33) (through line 58).
  Search only names the farmer supplied, never a default/selected city.
  Return expression(s): `([], unavailable)`; `(accepted, unavailable)`.
  Static call hints: [weather/geography_views.py:152](../../weather/geography_views.py#L152).
- `areas(request)` — [weather/geography_views.py:63](../../weather/geography_views.py#L63) (through line 104).
  Return expression(s): `JsonResponse({'options': [{'id': row.pk, 'name': row.name, 'country': row.country_code, 'level': row.level, 'division': row.division_name, 'hierarchy': row.hier`; `JsonResponse({'error': str(_('Invalid administrative parent.'))}, status=400)`; `JsonResponse({'error': str(_('Invalid page.'))}, status=400)`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.defer('geometry').filter(active=True, selectable=True).filter`, `AdministrativeArea.objects.defer('geometry').filter(pk=parent_id, active=True).first`, `AdministrativeArea.objects.filter(pk=selected, active=True, selectable=True).filter(Q(selection_parent=parent) | Q(selection_parent__isnull=True, parent=parent)).first`, `AdministrativeArea.objects.defer('geometry').filter`, `AdministrativeArea.objects.filter(pk=selected, active=True, selectable=True).filter`, `AdministrativeArea.objects.defer`, `AdministrativeArea.objects.filter`.
  Static call hints: [scripts/maintenance/verify_nationwide_geography.py:40](../../scripts/maintenance/verify_nationwide_geography.py#L40).
- `suggestions(request)` — [weather/geography_views.py:108](../../weather/geography_views.py#L108) (through line 157).
  Return expression(s): `JsonResponse(result)`; `JsonResponse({'options': [], 'message': str(_('Select country and enter at least three search characters.'))}, status=400)`; `JsonResponse(cached)`; `JsonResponse({'options': [], 'message': str(_('Geocoding service is temporarily unavailable. Use the map or enter coordinates.'))}, status=503)`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(level=0, country_code=country, active=True).first`, `cache.get`, `cache.set`, `AdministrativeArea.objects.filter(pk=area_id, active=True, country_code=country).first`, `AdministrativeArea.objects.filter`, `urllib.request.urlopen`.

### [weather/location_forms.py](../../weather/location_forms.py)

Structured profile/crop correction and optional confirmed-pin mixin, preserving legacy address correction. Its pin contract is deliberately different from dropdown-only FarmForm.

- `class StructuredLocationMixin()` — [weather/location_forms.py:8](../../weather/location_forms.py#L8) (through line 116).
  New browser forms use IDs + confirmed pin; old records remain a guided legacy path.
- `__init__(self, *args, **kwargs)` — [weather/location_forms.py:10](../../weather/location_forms.py#L10) (through line 34).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `self.initial.update`, `AdministrativeArea.objects.filter`.
- `legacy_location(self)` — [weather/location_forms.py:37](../../weather/location_forms.py#L37) (through line 39).
  Return expression(s): `not self.instance._state.adding and bool(retired or not self._pin or self._pin['precision'] != 'farm')`.
- `location_config(self)` — [weather/location_forms.py:42](../../weather/location_forms.py#L42) (through line 59).
  Return expression(s): `{**map_options(), 'hierarchies': getattr(settings, 'FARM_ADMIN_HIERARCHIES', {}), 'country': self.data.get('country', '') if self.is_bound else self.initial.get`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(pk=area_id).first`, `AdministrativeArea.objects.filter`.
- `clean(self)` — [weather/location_forms.py:61](../../weather/location_forms.py#L61) (through line 91).
  Return expression(s): `values`.
  Storage/provider/transaction call names: `values.update`, `AdministrativeArea.objects.filter(level=0, country_code=country, active=True).exists`, `AdministrativeArea.objects.filter(country_code=country, level=0).first`, `AdministrativeArea.objects.filter`.
- `save(self, commit=True)` — [weather/location_forms.py:93](../../weather/location_forms.py#L93) (through line 116).
  Return expression(s): `instance`.
  Storage/provider/transaction call names: `super().save`, `instance.save`, `self.save_m2m`.

### [weather/management/__init__.py](../../weather/management/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [weather/management/commands/__init__.py](../../weather/management/commands/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [weather/management/commands/import_geography.py](../../weather/management/commands/import_geography.py)

Imports a sourced geographic feature collection with parent identifiers/provenance.

- `class Command(BaseCommand)` — [weather/management/commands/import_geography.py:8](../../weather/management/commands/import_geography.py#L8) (through line 68).
- `add_arguments(self, parser)` — [weather/management/commands/import_geography.py:11](../../weather/management/commands/import_geography.py#L11) (through line 13).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [weather/management/commands/import_geography.py:15](../../weather/management/commands/import_geography.py#L15) (through line 68).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `urllib.request.urlopen`, `AdministrativeArea.objects.update_or_create`, `AdministrativeArea.objects.filter(country_code=country.upper(), active=True, source__startswith='https://data.humdata.org/').exists`, `AdministrativeArea.objects.get`, `AdministrativeArea.objects.filter(level=0).count`, `AdministrativeArea.objects.filter`, `root.save`, `transaction.atomic`, `AdministrativeArea.objects.filter(country_code=country, level=level, pk__startswith='gb:' + country + ':').exclude(pk__in=[area.pk for area in imported]).update`, `AdministrativeArea.objects.filter(country_code=country, level=level, pk__startswith='gb:' + country + ':').exclude`.

### [weather/management/commands/import_nationwide_geography.py](../../weather/management/commands/import_nationwide_geography.py)

Validates and applies an explicit reviewed national supplement manifest using nationwide.integrate.

- `class Command(BaseCommand)` — [weather/management/commands/import_nationwide_geography.py:10](../../weather/management/commands/import_nationwide_geography.py#L10) (through line 42).
- `add_arguments(self, parser)` — [weather/management/commands/import_nationwide_geography.py:13](../../weather/management/commands/import_nationwide_geography.py#L13) (through line 15).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [weather/management/commands/import_nationwide_geography.py:17](../../weather/management/commands/import_nationwide_geography.py#L17) (through line 42).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `transaction.atomic`, `AdministrativeArea.objects.filter(country_code='KE', pk__startswith='gb:KE:', division_name='Ward', active=True).exclude`, `transaction.set_rollback`, `area.save`, `AdministrativeArea.objects.filter`.

### [weather/management/commands/import_ocha_geography.py](../../weather/management/commands/import_ocha_geography.py)

Imports authoritative OCHA administrative feature sources with recorded metadata.

- `class Command(BaseCommand)` — [weather/management/commands/import_ocha_geography.py:15](../../weather/management/commands/import_ocha_geography.py#L15) (through line 94).
- `add_arguments(self, parser)` — [weather/management/commands/import_ocha_geography.py:18](../../weather/management/commands/import_ocha_geography.py#L18) (through line 21).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [weather/management/commands/import_ocha_geography.py:23](../../weather/management/commands/import_ocha_geography.py#L23) (through line 94).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `transaction.atomic`, `AdministrativeArea.objects.get`, `root.save`, `AdministrativeArea.objects.filter(country_code=country, level__gt=0).filter(Q(pk__startswith='hdx:' + country + ':') | Q(source='')).exclude(source_metadata__has_key='verified_parent').exclude(pk__in=imported).update`, `AdministrativeArea.objects.filter(country_code='KE', division_name='Ward', source_metadata__verified_source__startswith='https://www.iebc.or.ke/').exists`, `urllib.request.urlopen`, `AdministrativeArea.objects.filter`, `AdministrativeArea.objects.update_or_create`, `AdministrativeArea.objects.filter(country_code=country, level__gt=0).filter(Q(pk__startswith='hdx:' + country + ':') | Q(source='')).exclude(source_metadata__has_key='verified_parent').exclude`, `AdministrativeArea.objects.filter(country_code=country, level__gt=0).filter(Q(pk__startswith='hdx:' + country + ':') | Q(source='')).exclude`.

### [weather/management/commands/validate_geography.py](../../weather/management/commands/validate_geography.py)

Reports geographic coverage/integrity and missing source levels; does not fabricate missing locations.

- `class Command(BaseCommand)` — [weather/management/commands/validate_geography.py:6](../../weather/management/commands/validate_geography.py#L6) (through line 30).
- `add_arguments(self, parser)` — [weather/management/commands/validate_geography.py:8](../../weather/management/commands/validate_geography.py#L8) (through line 9).
  No explicit return; inspect side effects/framework hook contract.
- `handle(self, *args, **options)` — [weather/management/commands/validate_geography.py:10](../../weather/management/commands/validate_geography.py#L10) (through line 30).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter`, `AdministrativeArea.objects.filter(country_code=country, level=level, active=True).iterator`, `AdministrativeArea.objects.filter(pk=area.parent_id, active=True, country_code=country).exists`, `AdministrativeArea.objects.filter(pk=area.pk).update`.

### [weather/maps.py](../../weather/maps.py)

Small explicit public tile/attribution/max-zoom configuration returned to active optional map-picking pages. Keeping it separate prevents leaking private provider settings into browser configuration.

- `map_options()` — [weather/maps.py:4](../../weather/maps.py#L4) (through line 7).
  Public browser key belongs in the configured URL; never expose server credentials.
  Return expression(s): `{'tiles': settings.FARM_MAP_TILE_URL, 'attribution': settings.FARM_MAP_ATTRIBUTION, 'maxZoom': settings.FARM_MAP_MAX_ZOOM}`.
  Static call hints: [weather/location_forms.py:56](../../weather/location_forms.py#L56), [weather/views.py:174](../../weather/views.py#L174).

### [weather/models.py](../../weather/models.py)

Sourced AdministrativeArea hierarchy, compatibility current WeatherContext and append-only WeatherSnapshot history. Selection-parent corrections preserve original source parent provenance.

- `class AdministrativeArea(models.Model)` — [weather/models.py:5](../../weather/models.py#L5) (through line 42).
  Static call hints: [weather/nationwide.py:59](../../weather/nationwide.py#L59), [weather/tests/test_nationwide_geography.py:54](../../weather/tests/test_nationwide_geography.py#L54), [weather/tests/test_nationwide_geography.py:66](../../weather/tests/test_nationwide_geography.py#L66).
- `class Meta()` — [weather/models.py:27](../../weather/models.py#L27) (through line 29).
- `__str__(self)` — [weather/models.py:31](../../weather/models.py#L31) (through line 32).
  Return expression(s): `self.name`.
- `ancestors(self, selection=True)` — [weather/models.py:34](../../weather/models.py#L34) (through line 42).
  Return expression(s): `list(reversed(result))`.
- `class WeatherContext(models.Model)` — [weather/models.py:45](../../weather/models.py#L45) (through line 77).
- `class LocationSource(models.TextChoices)` — [weather/models.py:48](../../weather/models.py#L48) (through line 54).
- `__str__(self)` — [weather/models.py:76](../../weather/models.py#L76) (through line 77).
  Return expression(s): `f'Weather for {self.diagnosis} at {self.location_name}'`.
- `class WeatherSnapshot(models.Model)` — [weather/models.py:80](../../weather/models.py#L80) (through line 116).
  Append-only weather observation linked to a case; WeatherContext keeps the latest one.
- `class Meta()` — [weather/models.py:106](../../weather/models.py#L106) (through line 113).
- `__str__(self)` — [weather/models.py:115](../../weather/models.py#L115) (through line 116).
  Return expression(s): `f'Weather for {self.diagnosis} at {self.observed_at}'`.

### [weather/nationwide.py](../../weather/nationwide.py)

Transactional additive integration of reviewed nationwide source rows with official IDs/aliases/selection-parent provenance. It does not fabricate unavailable kebeles or assume electoral/administrative boundaries coincide.

- `normalized(value)` — [weather/nationwide.py:9](../../weather/nationwide.py#L9) (through line 10).
  Return expression(s): `re.sub('[^\\w]+', '', value.casefold(), flags=re.UNICODE)`.
  Static call hints: [weather/nationwide.py:47](../../weather/nationwide.py#L47), [weather/nationwide.py:30](../../weather/nationwide.py#L30).
- `integrate(records)` — [weather/nationwide.py:14](../../weather/nationwide.py#L14) (through line 93).
  Records are explicit reviewed source rows, ordered parent before child.
  Return expression(s): `dict(counts)`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.defer('geometry').all`, `metadata.update`, `area.save`, `AdministrativeArea.objects.defer`.
  Static call hints: [scripts/maintenance/verify_nationwide_geography.py:87](../../scripts/maintenance/verify_nationwide_geography.py#L87), [scripts/maintenance/verify_nationwide_geography.py:87](../../scripts/maintenance/verify_nationwide_geography.py#L87), [weather/management/commands/import_nationwide_geography.py:30](../../weather/management/commands/import_nationwide_geography.py#L30), [weather/tests/test_nationwide_geography.py:32](../../weather/tests/test_nationwide_geography.py#L32), [weather/tests/test_nationwide_geography.py:32](../../weather/tests/test_nationwide_geography.py#L32), [weather/tests/test_nationwide_geography.py:44](../../weather/tests/test_nationwide_geography.py#L44).

### [weather/presentation.py](../../weather/presentation.py)

Canonical units, provider wind conversion and language-aware local observation formatting. Central conversion avoids contradictory km/h and m/s labels.

- `case_timezone(case)` — [weather/presentation.py:15](../../weather/presentation.py#L15) (through line 21).
  Return expression(s): `COUNTRY_TIMEZONES.get(country, 'UTC')`.
  Static call hints: [advisory/chat_context.py:81](../../advisory/chat_context.py#L81), [advisory/tests/test_weather_consistency.py:86](../../advisory/tests/test_weather_consistency.py#L86), [advisory/tests/test_weather_consistency.py:88](../../advisory/tests/test_weather_consistency.py#L88), [advisory/workflow.py:119](../../advisory/workflow.py#L119), [advisory/workflow.py:122](../../advisory/workflow.py#L122), [weather/templatetags/weather_display.py:10](../../weather/templatetags/weather_display.py#L10).
- `observation_label(value, zone='UTC', language='en')` — [weather/presentation.py:24](../../weather/presentation.py#L24) (through line 33).
  Return expression(s): `None`; `date_format(local, 'd M Y, H:i T')`.
  Static call hints: [advisory/chat_facts.py:13](../../advisory/chat_facts.py#L13), [advisory/generation_context.py:29](../../advisory/generation_context.py#L29), [advisory/generation_context.py:29](../../advisory/generation_context.py#L29), [advisory/tests/test_chat_reliability.py:210](../../advisory/tests/test_chat_reliability.py#L210), [advisory/tests/test_weather_consistency.py:85](../../advisory/tests/test_weather_consistency.py#L85), [advisory/tests/test_weather_consistency.py:89](../../advisory/tests/test_weather_consistency.py#L89).
- `wind_in_kmh(value, unit='km/h')` — [weather/presentation.py:36](../../weather/presentation.py#L36) (through line 42).
  Normalize the provider's declared units, never relabel an unconverted value.
  Return expression(s): `value * factor if factor is not None else None`; `None`.
  Static call hints: [advisory/tests/test_weather_consistency.py:68](../../advisory/tests/test_weather_consistency.py#L68), [advisory/tests/test_weather_consistency.py:69](../../advisory/tests/test_weather_consistency.py#L69), [advisory/tests/test_weather_consistency.py:70](../../advisory/tests/test_weather_consistency.py#L70), [weather/services.py:232](../../weather/services.py#L232).

### [weather/services.py](../../weather/services.py)

Shared coordinate/location selection, Open-Meteo requests, normalized weather payloads, coordinate/parameter/time-window cache keys and snapshot persistence helpers. It is broad but cohesive around registered-location weather.

- `normalize_region(value)` — [weather/services.py:39](../../weather/services.py#L39) (through line 41).
  Return expression(s): `' '.join((word for word in words if word not in {'county', 'region', 'state'}))`.
  Static call hints: [weather/geocoding.py:153](../../weather/geocoding.py#L153), [weather/geocoding.py:153](../../weather/geocoding.py#L153), [weather/services.py:85](../../weather/services.py#L85), [weather/services.py:88](../../weather/services.py#L88).
- `geocode_town(town, country_code=None, region=None)` — [weather/services.py:43](../../weather/services.py#L43) (through line 50).
  Return expression(s): `result`; `cached`.
  Storage/provider/transaction call names: `cache.get`, `cache.set`.
  Static call hints: [weather/geocoding.py:60](../../weather/geocoding.py#L60), [weather/tests/test_dashboard.py:277](../../weather/tests/test_dashboard.py#L277), [weather/tests/test_dashboard.py:278](../../weather/tests/test_dashboard.py#L278), [weather/tests/test_dashboard.py:283](../../weather/tests/test_dashboard.py#L283), [weather/tests/test_dashboard.py:284](../../weather/tests/test_dashboard.py#L284).
- `_geocode_town(town, country_code=None, region=None)` — [weather/services.py:53](../../weather/services.py#L53) (through line 94).
  Return expression(s): `[]`; `options`; `region_matches`; `GeocodeResults(unavailable=True)`.
  Storage/provider/transaction call names: `urllib.request.urlopen`.
  Static call hints: [weather/services.py:48](../../weather/services.py#L48).
- `weather_fetched_at(data)` — [weather/services.py:96](../../weather/services.py#L96) (through line 97).
  Return expression(s): `parse_datetime((data or {}).get('fetched_at') or '')`.
  Static call hints: [weather/services.py:106](../../weather/services.py#L106), [weather/services.py:141](../../weather/services.py#L141), [weather/services.py:145](../../weather/services.py#L145), [weather/views.py:103](../../weather/views.py#L103).
- `weather_is_stale(data)` — [weather/services.py:100](../../weather/services.py#L100) (through line 110).
  True when the data is a retained earlier observation or older than the stale limit.
  Return expression(s): `timezone.now() - fetched_at > limit`; `False`; `True`.
- `weather_request_parameters(lat, lon)` — [weather/services.py:113](../../weather/services.py#L113) (through line 118).
  Return expression(s): `{'latitude': float(lat), 'longitude': float(lon), 'current': 'temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code', 'daily': 'weather_`.
  Static call hints: [weather/services.py:122](../../weather/services.py#L122), [weather/services.py:162](../../weather/services.py#L162).
- `weather_cache_keys(lat, lon, now=None)` — [weather/services.py:121](../../weather/services.py#L121) (through line 125).
  Return expression(s): `(f'weather:v5:{signature}:{window}', f'weather:last:v5:{signature}')`.
  Static call hints: [weather/case_state.py:30](../../weather/case_state.py#L30), [weather/services.py:137](../../weather/services.py#L137), [weather/tests/test_current_weather.py:164](../../weather/tests/test_current_weather.py#L164), [weather/tests/test_dashboard.py:258](../../weather/tests/test_dashboard.py#L258), [weather/tests/test_farm_registration.py:230](../../weather/tests/test_farm_registration.py#L230), [weather/tests/test_farm_registration.py:231](../../weather/tests/test_farm_registration.py#L231).
- `get_weather_by_coords(lat, lon, name, force_refresh=False, allow_stale=False)` — [weather/services.py:128](../../weather/services.py#L128) (through line 247).
  Fetch current weather using the configured short cache and refresh interval.
  Return expression(s): `None`; `{**last, 'stale': True, 'town': name} if last else None`; `{**data, 'cached': False, 'refresh_limited': False}`; `{**cached, 'town': name, 'cached': True, 'refresh_limited': bool(force_refresh and recently_fetched)}`; `failed()`.
  Storage/provider/transaction call names: `cache.get`, `cache.set`, `urllib.request.urlopen`.
  Static call hints: [advisory/tests/test_weather_consistency.py:50](../../advisory/tests/test_weather_consistency.py#L50), [advisory/tests/test_weather_consistency.py:60](../../advisory/tests/test_weather_consistency.py#L60), [weather/current.py:56](../../weather/current.py#L56), [weather/services.py:576](../../weather/services.py#L576), [weather/tests/test_current_weather.py:161](../../weather/tests/test_current_weather.py#L161), [weather/tests/test_current_weather.py:162](../../weather/tests/test_current_weather.py#L162).
- `valid_coordinates(latitude, longitude)` — [weather/services.py:250](../../weather/services.py#L250) (through line 256).
  Return expression(s): `math.isfinite(latitude) and math.isfinite(longitude) and (-90 <= latitude <= 90) and (-180 <= longitude <= 180)`.
  Static call hints: [weather/coordinates.py:34](../../weather/coordinates.py#L34), [weather/coordinates.py:44](../../weather/coordinates.py#L44), [weather/geocoding.py:102](../../weather/geocoding.py#L102), [weather/geocoding.py:146](../../weather/geocoding.py#L146), [weather/geography_views.py:46](../../weather/geography_views.py#L46), [weather/geography_views.py:138](../../weather/geography_views.py#L138).
- `resolve_location(location, country_code=None, region=None, search_name=None)` — [weather/services.py:259](../../weather/services.py#L259) (through line 320).
  Return expression(s): `(option, None)`; `(None, _('Location is unavailable. Enter the case location and try again.'))`; `resolve_hierarchical_address(location, country_code, region, search_name)`; `(None, _('Location could not be found. Check the case location and try again.'))`; `(None, _('Location is ambiguous. Enter a more specific town, region, and country.'))`.
  Static call hints: [weather/services.py:542](../../weather/services.py#L542), [weather/tests/test_location_resolution.py:81](../../weather/tests/test_location_resolution.py#L81), [weather/tests/test_weather_service.py:92](../../weather/tests/test_weather_service.py#L92), [weather/tests/test_weather_service.py:101](../../weather/tests/test_weather_service.py#L101), [weather/tests/test_weather_service.py:112](../../weather/tests/test_weather_service.py#L112), [weather/tests/test_weather_service.py:123](../../weather/tests/test_weather_service.py#L123).
- `weather_observed_at(weather_data)` — [weather/services.py:323](../../weather/services.py#L323) (through line 337).
  Return expression(s): `observed_at`; `None`.
  Static call hints: [weather/current.py:64](../../weather/current.py#L64), [weather/services.py:147](../../weather/services.py#L147), [weather/services.py:225](../../weather/services.py#L225), [weather/services.py:349](../../weather/services.py#L349), [weather/services.py:577](../../weather/services.py#L577), [weather/tests/test_weather_service.py:128](../../weather/tests/test_weather_service.py#L128).
- `case_weather_values(data, resolved, source)` — [weather/services.py:340](../../weather/services.py#L340) (through line 357).
  Return expression(s): `{'location_precision': resolved.get('precision', ''), 'coordinate_source': resolved.get('coordinate_source', 'geocoded'), 'location_name': resolved['name'], 'lo`.
  Static call hints: [advisory/tests/test_weather_consistency.py:62](../../advisory/tests/test_weather_consistency.py#L62), [weather/current.py:68](../../weather/current.py#L68), [weather/services.py:579](../../weather/services.py#L579), [weather/views.py:256](../../weather/views.py#L256).
- `persist_weather_snapshot(case, values, replace=False)` — [weather/services.py:360](../../weather/services.py#L360) (through line 383).
  Save the latest observation in WeatherContext and append it to the case history.
  Return expression(s): `(context, created)`.
  Storage/provider/transaction call names: `case._state.fields_cache.pop`, `transaction.atomic`, `WeatherContext.objects.select_for_update().filter(diagnosis=case).first`, `WeatherContext.objects.get_or_create`, `WeatherSnapshot.objects.get_or_create`, `context.save`, `WeatherContext.objects.select_for_update().filter`, `WeatherContext.objects.select_for_update`.
  Static call hints: [advisory/tests/test_weather_consistency.py:34](../../advisory/tests/test_weather_consistency.py#L34), [advisory/tests/test_weather_consistency.py:63](../../advisory/tests/test_weather_consistency.py#L63), [diagnoses/tests/test_followups.py:270](../../diagnoses/tests/test_followups.py#L270), [diagnoses/tests/test_optional_upload.py:178](../../diagnoses/tests/test_optional_upload.py#L178), [expert_reviews/tests/test_validation_context.py:41](../../expert_reviews/tests/test_validation_context.py#L41), [weather/current.py:33](../../weather/current.py#L33).
- `administrative_farm_point(farm)` — [weather/services.py:386](../../weather/services.py#L386) (through line 395).
  A reference point within a selected boundary, never an exact farm coordinate.
  Return expression(s): `administrative_weather_point(area, farm.location)`; `stored`; `None`.
  Static call hints: [weather/services.py:505](../../weather/services.py#L505), [weather/tests/test_simple_farms.py:50](../../weather/tests/test_simple_farms.py#L50), [weather/tests/test_simple_farms.py:84](../../weather/tests/test_simple_farms.py#L84), [weather/tests/test_simple_farms.py:111](../../weather/tests/test_simple_farms.py#L111).
- `administrative_area_point(area, name)` — [weather/services.py:398](../../weather/services.py#L398) (through line 415).
  A sourced area's reference point, explicitly approximate and never a farm pin.
  Return expression(s): `{'lat': point[0], 'lon': point[1], 'name': name, 'precision': 'administrative', 'coordinate_source': 'administrative_area', 'admin_area_id': area.pk}`; `None`.
  Storage/provider/transaction call names: `cache.get`, `cache.set`.
  Static call hints: [weather/services.py:426](../../weather/services.py#L426).
- `administrative_weather_point(area, name)` — [weather/services.py:418](../../weather/services.py#L418) (through line 430).
  Use the selected boundary or its nearest verified parent, never another locality.
  Return expression(s): `None`; `{**point, 'selected_admin_area_id': area.pk, 'reference_area_name': node.name, 'parent_approximation': node.pk != area.pk}`.
  Static call hints: [diagnoses/locations.py:24](../../diagnoses/locations.py#L24), [diagnoses/locations.py:36](../../diagnoses/locations.py#L36), [weather/services.py:395](../../weather/services.py#L395), [weather/services.py:486](../../weather/services.py#L486).
- `weather_point_is_usable(point)` — [weather/services.py:433](../../weather/services.py#L433) (through line 435).
  Return expression(s): `bool(point and (point.get('precision') == 'farm' or (point.get('precision') == 'administrative' and point.get('coordinate_source') == 'administrative_area')))`.
  Static call hints: [diagnoses/locations.py:23](../../diagnoses/locations.py#L23), [diagnoses/locations.py:27](../../diagnoses/locations.py#L27), [weather/current.py:48](../../weather/current.py#L48), [weather/services.py:443](../../weather/services.py#L443), [weather/services.py:481](../../weather/services.py#L481), [weather/services.py:574](../../weather/services.py#L574).
- `current_case_coordinates(case)` — [weather/services.py:438](../../weather/services.py#L438) (through line 443).
  Registered point only; no session, geocoding or network during context reads.
  Return expression(s): `point if not error and weather_point_is_usable(point) else None`.
  Static call hints: [advisory/context.py:151](../../advisory/context.py#L151), [advisory/tests/test_uncertain_advisories.py:112](../../advisory/tests/test_uncertain_advisories.py#L112), [diagnoses/models.py:87](../../diagnoses/models.py#L87), [diagnoses/tests/test_optional_upload.py:96](../../diagnoses/tests/test_optional_upload.py#L96), [diagnoses/tests/test_optional_upload.py:109](../../diagnoses/tests/test_optional_upload.py#L109), [diagnoses/tests/test_optional_upload.py:154](../../diagnoses/tests/test_optional_upload.py#L154).
- `weather_matches_point(weather, point)` — [weather/services.py:446](../../weather/services.py#L446) (through line 451).
  A saved observation needs a usable current point, including its precision.
  Return expression(s): `bool(weather and point and (abs(weather.latitude - point['lat']) <= 1e-07) and (abs(weather.longitude - point['lon']) <= 1e-07) and (not weather.location_precis`.
  Static call hints: [advisory/context.py:153](../../advisory/context.py#L153), [advisory/tests/test_uncertain_advisories.py:112](../../advisory/tests/test_uncertain_advisories.py#L112), [weather/case_state.py:48](../../weather/case_state.py#L48).
- `ensure_case_weather_location(case)` — [weather/services.py:454](../../weather/services.py#L454) (through line 462).
  Explicit advisory requests capture a corrected pin; old observations remain history.
  Return expression(s): `result`; `None`.
  Storage/provider/transaction call names: `case._state.fields_cache.pop`.
  Static call hints: [advisory/workflow.py:107](../../advisory/workflow.py#L107).
- `registered_weather_location(farmer, crop=None, case=None, farm=None, *, resolve_missing=True)` — [weather/services.py:465](../../weather/services.py#L465) (through line 566).
  Crop first, then the explicitly labeled registered-farm fallback.
  Return expression(s): `(None, None, error)`; `(None, source, LocationError(_('Weather is unavailable because this diagnosis has no usable growing location.'), code))`; `(None, None, LocationError(_('Select one of your registered crops.'), 'invalid_owner'))`; `(None, None, LocationError(_('Select one of your registered crops.'), 'missing_registration'))`; `(None, WeatherContext.LocationSource.REGISTERED_FARM, LocationError(_('Weather coordinates are unavailable for this administrative selection. Choose a valid loc`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(pk=snapshot['admin_area_id'], country_code=snapshot['country'], active=True).first`, `AdministrativeArea.objects.filter`.
  Static call hints: [crops/tests/test_management.py:48](../../crops/tests/test_management.py#L48), [diagnoses/locations.py:18](../../diagnoses/locations.py#L18), [weather/case_state.py:12](../../weather/case_state.py#L12), [weather/current.py:39](../../weather/current.py#L39), [weather/services.py:440](../../weather/services.py#L440), [weather/services.py:513](../../weather/services.py#L513).
- `fetch_case_weather(case, force_refresh=False)` — [weather/services.py:569](../../weather/services.py#L569) (through line 579).
  Return expression(s): `case_weather_values(data, resolved, source)`; `None`.
  Static call hints: [weather/services.py:589](../../weather/services.py#L589), [weather/services.py:612](../../weather/services.py#L612), [weather/tests/test_context_location_consistency.py:86](../../weather/tests/test_context_location_consistency.py#L86), [weather/tests/test_context_location_consistency.py:98](../../weather/tests/test_context_location_consistency.py#L98), [weather/tests/test_context_location_consistency.py:115](../../weather/tests/test_context_location_consistency.py#L115), [weather/tests/test_simple_farms.py:118](../../weather/tests/test_simple_farms.py#L118).
- `capture_automatic_case_weather(case)` — [weather/services.py:582](../../weather/services.py#L582) (through line 600).
  Best-effort first snapshot; never raises and never replaces an existing one.
  Return expression(s): `None`.
  Storage/provider/transaction call names: `WeatherContext.objects.filter(diagnosis=case).exists`, `WeatherContext.objects.filter`.
  Static call hints: [diagnoses/tests/test_optional_upload.py:110](../../diagnoses/tests/test_optional_upload.py#L110), [diagnoses/tests/test_optional_upload.py:140](../../diagnoses/tests/test_optional_upload.py#L140), [diagnoses/tests/test_optional_upload.py:157](../../diagnoses/tests/test_optional_upload.py#L157), [diagnoses/tests/test_optional_upload.py:153](../../diagnoses/tests/test_optional_upload.py#L153), [diagnoses/views.py:159](../../diagnoses/views.py#L159), [weather/tests/test_dashboard.py:44](../../weather/tests/test_dashboard.py#L44).
- `refresh_case_weather(case)` — [weather/services.py:603](../../weather/services.py#L603) (through line 623).
  Best-effort new observation for a reassessment.
  Return expression(s): `not known`; `False`.
  Storage/provider/transaction call names: `WeatherSnapshot.objects.filter(diagnosis=case, observed_at=values['observed_at'], latitude=values['latitude'], longitude=values['longitude']).exists`, `WeatherSnapshot.objects.filter`.
  Static call hints: [diagnoses/followups.py:79](../../diagnoses/followups.py#L79), [weather/tests/test_history.py:78](../../weather/tests/test_history.py#L78), [weather/tests/test_history.py:79](../../weather/tests/test_history.py#L79), [weather/tests/test_history.py:96](../../weather/tests/test_history.py#L96), [weather/tests/test_history.py:104](../../weather/tests/test_history.py#L104).

### [weather/templatetags/__init__.py](../../weather/templatetags/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [weather/templatetags/weather_display.py](../../weather/templatetags/weather_display.py)

Registered template filter delegating observation formatting to weather.presentation.

- `weather_time(value, case)` — [weather/templatetags/weather_display.py:9](../../weather/templatetags/weather_display.py#L9) (through line 10).
  Return expression(s): `observation_label(value, case_timezone(case), get_language()) or '—'`.

### [weather/urls.py](../../weather/urls.py)

Named URL routing for this app; Django resolves these callbacks dynamically. Route names are compatibility contracts and were retained.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [weather/views.py](../../weather/views.py)

Dashboard selected-location widget, authorized optional pin correction, current refresh and historical capture routes. The two capture/refresh endpoints have different contracts and both are active.

Cross-app imports (including guarded/lazy imports): `crops`, `diagnoses`, `users`.

Direct render/load references: `weather/location_picker.html`, `weather/widget.html`.

- `weather_widget(request)` — [weather/views.py:32](../../weather/views.py#L32) (through line 107).
  Return expression(s): `response`; `HttpResponseForbidden(_('Only farmers can access weather.'))`; `HttpResponseNotAllowed(['GET', 'POST'])`; `HttpResponseBadRequest(_('Select one of your registered farms.'))`; `HttpResponseBadRequest(_('Invalid location selection.'))`.
- `class MapLocationForm(forms.Form)` — [weather/views.py:110](../../weather/views.py#L110) (through line 120).
  Static call hints: [weather/views.py:139](../../weather/views.py#L139).
- `clean(self)` — [weather/views.py:115](../../weather/views.py#L115) (through line 120).
  Return expression(s): `values`.
- `location_picker(request, crop_id=None, farm_id=None)` — [weather/views.py:124](../../weather/views.py#L124) (through line 178).
  Only explicitly confirmed saved farm pins drive weather; map centers never do.
  Return expression(s): `response`; `HttpResponseForbidden(_('Only farmers can access weather.'))`; `HttpResponseNotAllowed(['GET', 'POST'])`; `redirect('weather:registered-farm-location', farm_id=target.farm_id)`; `redirect('dashboard')`.
  Storage/provider/transaction call names: `AdministrativeArea.objects.filter(level=0, country_code=country).first`, `AdministrativeArea.objects.filter`.
- `automatic_capture_allowed(case)` — [weather/views.py:181](../../weather/views.py#L181) (through line 188).
  Return expression(s): `case.status == DiagnosisCase.Status.COMPLETED and case_age is not None and (timedelta(0) <= case_age <= timedelta(minutes=settings.CASE_WEATHER_AUTO_CAPTURE_MAX`.
  Static call hints: [weather/views.py:231](../../weather/views.py#L231).
- `refresh_case_weather(request, case_id)` — [weather/views.py:193](../../weather/views.py#L193) (through line 213).
  Return expression(s): `redirect('case-detail', case_id=case.pk)`; `HttpResponseForbidden()`.
- `capture_case_weather(request, case_id)` — [weather/views.py:218](../../weather/views.py#L218) (through line 272).
  Return expression(s): `redirect('case-detail', case_id=case.id)`; `HttpResponseForbidden(_('Only the case owner can capture weather.'))`; `redirect('weather:crop-location', crop_id=case.registered_crop_id) if case.registered_crop_id else redirect('weather:farm-location')`.
  Storage/provider/transaction call names: `DiagnosisCase.objects.select_related`, `cache.add`, `cache.delete`.

## expert_reviews

### [expert_reviews/__init__.py](../../expert_reviews/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [expert_reviews/admin.py](../../expert_reviews/admin.py)

Administrator assignment/verification/review controls, including notification side effects on real assignment changes.

Cross-app imports (including guarded/lazy imports): `users`.

- `class ExpertReferralAdminForm(forms.ModelForm)` — [expert_reviews/admin.py:8](../../expert_reviews/admin.py#L8) (through line 50).
- `class Meta()` — [expert_reviews/admin.py:9](../../expert_reviews/admin.py#L9) (through line 11).
- `__init__(self, *args, **kwargs)` — [expert_reviews/admin.py:13](../../expert_reviews/admin.py#L13) (through line 16).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `User.objects.filter`.
- `clean(self)` — [expert_reviews/admin.py:18](../../expert_reviews/admin.py#L18) (through line 50).
  Return expression(s): `cleaned_data`.
  Storage/provider/transaction call names: `ExpertReferral.objects.select_for_update().get`, `ExpertReferral.objects.select_for_update`.
- `class ExpertReferralAdmin(admin.ModelAdmin)` — [expert_reviews/admin.py:53](../../expert_reviews/admin.py#L53) (through line 89).
- `has_add_permission(self, request)` — [expert_reviews/admin.py:60](../../expert_reviews/admin.py#L60) (through line 61).
  Return expression(s): `False`.
- `has_delete_permission(self, request, obj=None)` — [expert_reviews/admin.py:63](../../expert_reviews/admin.py#L63) (through line 64).
  Return expression(s): `False`.
- `save_model(self, request, obj, form, change)` — [expert_reviews/admin.py:66](../../expert_reviews/admin.py#L66) (through line 84).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `super().save_model`, `ExpertReferral.objects.get`.
- `get_readonly_fields(self, request, obj=None)` — [expert_reviews/admin.py:86](../../expert_reviews/admin.py#L86) (through line 89).
  Return expression(s): `self.readonly_fields`; `self.readonly_fields + ('state', 'assigned_expert')`.
- `class ExpertReviewAdmin(admin.ModelAdmin)` — [expert_reviews/admin.py:92](../../expert_reviews/admin.py#L92) (through line 105).
- `has_add_permission(self, request)` — [expert_reviews/admin.py:98](../../expert_reviews/admin.py#L98) (through line 99).
  Return expression(s): `False`.
- `has_change_permission(self, request, obj=None)` — [expert_reviews/admin.py:101](../../expert_reviews/admin.py#L101) (through line 102).
  Return expression(s): `False`.
- `has_delete_permission(self, request, obj=None)` — [expert_reviews/admin.py:104](../../expert_reviews/admin.py#L104) (through line 105).
  Return expression(s): `False`.
- `class ExpertProfileAdmin(admin.ModelAdmin)` — [expert_reviews/admin.py:109](../../expert_reviews/admin.py#L109) (through line 118).
- `formfield_for_foreignkey(self, db_field, request, **kwargs)` — [expert_reviews/admin.py:115](../../expert_reviews/admin.py#L115) (through line 118).
  Return expression(s): `super().formfield_for_foreignkey(db_field, request, **kwargs)`.
  Storage/provider/transaction call names: `User.objects.filter`.
- `class ExpertMessageAdmin(admin.ModelAdmin)` — [expert_reviews/admin.py:122](../../expert_reviews/admin.py#L122) (through line 133).
- `has_add_permission(self, request)` — [expert_reviews/admin.py:126](../../expert_reviews/admin.py#L126) (through line 127).
  Return expression(s): `False`.
- `has_change_permission(self, request, obj=None)` — [expert_reviews/admin.py:129](../../expert_reviews/admin.py#L129) (through line 130).
  Return expression(s): `False`.
- `has_delete_permission(self, request, obj=None)` — [expert_reviews/admin.py:132](../../expert_reviews/admin.py#L132) (through line 133).
  Return expression(s): `False`.

### [expert_reviews/apps.py](../../expert_reviews/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class ExpertReviewsConfig(AppConfig)` — [expert_reviews/apps.py:4](../../expert_reviews/apps.py#L4) (through line 6).

### [expert_reviews/content.py](../../expert_reviews/content.py)

Explicit local-demo display translations checked against source hashes. Canonical farmer/expert text is preserved; it is not a general translation or privacy bypass.

- `_catalogue(path, modified, size)` — [expert_reviews/content.py:17](../../expert_reviews/content.py#L17) (through line 19).
  Return expression(s): `json.load(source)`.
  Static call hints: [expert_reviews/content.py:36](../../expert_reviews/content.py#L36).
- `_configured_catalogue()` — [expert_reviews/content.py:22](../../expert_reviews/content.py#L22) (through line 38).
  Return expression(s): `{}`; `_catalogue(str(path), stat.st_mtime_ns, stat.st_size)`.
  Static call hints: [expert_reviews/content.py:44](../../expert_reviews/content.py#L44), [expert_reviews/content.py:63](../../expert_reviews/content.py#L63).
- `message_display(message, language=None)` — [expert_reviews/content.py:41](../../expert_reviews/content.py#L41) (through line 55).
  Return expression(s): `{'text': text, 'translated': text != message.body, 'original_language': 'en'}`; `original`.
  Static call hints: [advisory/chat_context.py:59](../../advisory/chat_context.py#L59), [expert_reviews/templatetags/consultation_content.py:9](../../expert_reviews/templatetags/consultation_content.py#L9), [scripts/browser/check_demo_profiles.py:217](../../scripts/browser/check_demo_profiles.py#L217), [scripts/browser/check_demo_profiles.py:164](../../scripts/browser/check_demo_profiles.py#L164), [users/tests/test_demo_message_translations.py:38](../../users/tests/test_demo_message_translations.py#L38), [users/tests/test_demo_message_translations.py:39](../../users/tests/test_demo_message_translations.py#L39).
- `record_display(record, field, language=None)` — [expert_reviews/content.py:58](../../expert_reviews/content.py#L58) (through line 74).
  Return expression(s): `{'text': text, 'translated': text != value, 'original_language': 'en'}`; `original`.
  Static call hints: [advisory/chat_context.py:26](../../advisory/chat_context.py#L26), [advisory/chat_context.py:36](../../advisory/chat_context.py#L36), [advisory/chat_context.py:126](../../advisory/chat_context.py#L126), [advisory/chat_context.py:124](../../advisory/chat_context.py#L124), [advisory/chat_context.py:125](../../advisory/chat_context.py#L125), [expert_reviews/templatetags/consultation_content.py:14](../../expert_reviews/templatetags/consultation_content.py#L14).

### [expert_reviews/forms.py](../../expert_reviews/forms.py)

Explicit recipient/consent, message and expert-profile validation. Only real eligible expert profiles populate recipient choices.

Cross-app imports (including guarded/lazy imports): `users`.

- `class RequestReviewForm(forms.Form)` — [expert_reviews/forms.py:8](../../expert_reviews/forms.py#L8) (through line 35).
  Static call hints: [diagnoses/views.py:237](../../diagnoses/views.py#L237), [expert_reviews/views.py:49](../../expert_reviews/views.py#L49).
- `__init__(self, *args, **kwargs)` — [expert_reviews/forms.py:15](../../expert_reviews/forms.py#L15) (through line 23).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `User.objects.filter(role=User.Role.EXPERT, is_active=True, expert_profile__availability=ExpertProfile.Availability.AVAILABLE).order_by`, `User.objects.filter`.
- `clean_recipient(self)` — [expert_reviews/forms.py:25](../../expert_reviews/forms.py#L25) (through line 35).
  Return expression(s): `None`; `User.objects.get(pk=value, role=User.Role.EXPERT, is_active=True, expert_profile__availability=ExpertProfile.Availability.AVAILABLE)`.
  Storage/provider/transaction call names: `User.objects.get`.
- `class ExpertMessageForm(forms.ModelForm)` — [expert_reviews/forms.py:38](../../expert_reviews/forms.py#L38) (through line 48).
  Static call hints: [diagnoses/views.py:240](../../diagnoses/views.py#L240), [expert_reviews/views.py:190](../../expert_reviews/views.py#L190), [expert_reviews/views.py:237](../../expert_reviews/views.py#L237).
- `class Meta()` — [expert_reviews/forms.py:39](../../expert_reviews/forms.py#L39) (through line 42).
- `clean_body(self)` — [expert_reviews/forms.py:44](../../expert_reviews/forms.py#L44) (through line 48).
  Return expression(s): `body`.
- `class ExpertProfileForm(forms.ModelForm)` — [expert_reviews/forms.py:51](../../expert_reviews/forms.py#L51) (through line 77).
  Static call hints: [expert_reviews/views.py:358](../../expert_reviews/views.py#L358).
- `class Meta()` — [expert_reviews/forms.py:52](../../expert_reviews/forms.py#L52) (through line 70).
- `__init__(self, *args, **kwargs)` — [expert_reviews/forms.py:72](../../expert_reviews/forms.py#L72) (through line 74).
  No explicit return; inspect side effects/framework hook contract.
- `clean_availability(self)` — [expert_reviews/forms.py:76](../../expert_reviews/forms.py#L76) (through line 77).
  Return expression(s): `self.cleaned_data.get('availability') or self.instance.availability`.

### [expert_reviews/models.py](../../expert_reviews/models.py)

Expert profiles/verification, referral consent and assignment state, messages and formal reviews. A message is not a formal review; revocation restricts future access without deleting history.

- `class ExpertProfile(models.Model)` — [expert_reviews/models.py:9](../../expert_reviews/models.py#L9) (through line 64).
- `class Availability(models.TextChoices)` — [expert_reviews/models.py:10](../../expert_reviews/models.py#L10) (through line 12).
- `class Verification(models.TextChoices)` — [expert_reviews/models.py:14](../../expert_reviews/models.py#L14) (through line 16).
- `supported_languages(self)` — [expert_reviews/models.py:35](../../expert_reviews/models.py#L35) (through line 40).
  Return expression(s): `[name for enabled, name in ((self.speaks_english, _('English')), (self.speaks_swahili, _('Swahili')), (self.speaks_amharic, _('Amharic'))) if enabled]`.
- `is_complete(self)` — [expert_reviews/models.py:43](../../expert_reviews/models.py#L43) (through line 44).
  Return expression(s): `bool(self.specialization and self.supported_languages)`.
- `get_verification_status_display(self)` — [expert_reviews/models.py:46](../../expert_reviews/models.py#L46) (through line 55).
  Return expression(s): `self._get_FIELD_display(self._meta.get_field('verification_status'))`; `_('Verified (simulated for local demonstration)')`; `_('Verified')`.
- `verification_scope(self)` — [expert_reviews/models.py:58](../../expert_reviews/models.py#L58) (through line 61).
  Return expression(s): `_('Administrator-managed verification')`; `_('Local demonstration only; not independent professional credential verification.')`.
- `__str__(self)` — [expert_reviews/models.py:63](../../expert_reviews/models.py#L63) (through line 64).
  Return expression(s): `f'Profile for {self.user}'`.
- `class ExpertReferral(models.Model)` — [expert_reviews/models.py:67](../../expert_reviews/models.py#L67) (through line 115).
- `class RecipientChoice(models.TextChoices)` — [expert_reviews/models.py:68](../../expert_reviews/models.py#L68) (through line 70).
- `class State(models.TextChoices)` — [expert_reviews/models.py:71](../../expert_reviews/models.py#L71) (through line 75).
- `class Meta()` — [expert_reviews/models.py:104](../../expert_reviews/models.py#L104) (through line 112).
- `__str__(self)` — [expert_reviews/models.py:114](../../expert_reviews/models.py#L114) (through line 115).
  Return expression(s): `f'Referral for {self.diagnosis}'`.
- `class ExpertMessage(models.Model)` — [expert_reviews/models.py:118](../../expert_reviews/models.py#L118) (through line 132).
- `class Meta()` — [expert_reviews/models.py:128](../../expert_reviews/models.py#L128) (through line 129).
- `__str__(self)` — [expert_reviews/models.py:131](../../expert_reviews/models.py#L131) (through line 132).
  Return expression(s): `f'Message on {self.referral_id} by {self.sender_id}'`.
- `class ExpertReview(models.Model)` — [expert_reviews/models.py:135](../../expert_reviews/models.py#L135) (through line 163).
- `class Outcome(models.TextChoices)` — [expert_reviews/models.py:136](../../expert_reviews/models.py#L136) (through line 140).
- `class Meta()` — [expert_reviews/models.py:159](../../expert_reviews/models.py#L159) (through line 160).
- `__str__(self)` — [expert_reviews/models.py:162](../../expert_reviews/models.py#L162) (through line 163).
  Return expression(s): `f'Review by {self.expert} on {self.referral.diagnosis}'`.

### [expert_reviews/services.py](../../expert_reviews/services.py)

Idempotent persisted notifications plus on-commit localized email dispatch for assignment/coordinator workflows. Failure to send email does not invent or duplicate consultation messages.

Cross-app imports (including guarded/lazy imports): `notifications`, `users`.

- `notify(recipient, event_type, event_key, metadata, subject=None, message=None, path=None)` — [expert_reviews/services.py:15](../../expert_reviews/services.py#L15) (through line 42).
  Return expression(s): `notification`.
  Storage/provider/transaction call names: `Notification.objects.get_or_create`, `transaction.on_commit`, `send_mail`.
  Static call hints: [expert_reviews/services.py:47](../../expert_reviews/services.py#L47), [expert_reviews/services.py:52](../../expert_reviews/services.py#L52), [expert_reviews/services.py:62](../../expert_reviews/services.py#L62), [expert_reviews/views.py:261](../../expert_reviews/views.py#L261), [expert_reviews/views.py:295](../../expert_reviews/views.py#L295).
- `notify_assignment(referral, assignment_key)` — [expert_reviews/services.py:45](../../expert_reviews/services.py#L45) (through line 57).
  No explicit return; inspect side effects/framework hook contract.
  Static call hints: [expert_reviews/admin.py:84](../../expert_reviews/admin.py#L84), [expert_reviews/views.py:71](../../expert_reviews/views.py#L71).
- `notify_coordinators(referral)` — [expert_reviews/services.py:60](../../expert_reviews/services.py#L60) (through line 69).
  No explicit return; inspect side effects/framework hook contract.
  Storage/provider/transaction call names: `User.objects.filter`.
  Static call hints: [expert_reviews/views.py:73](../../expert_reviews/views.py#L73).

### [expert_reviews/templatetags/__init__.py](../../expert_reviews/templatetags/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [expert_reviews/templatetags/consultation_content.py](../../expert_reviews/templatetags/consultation_content.py)

Template registration for authorized display helpers; the content service preserves canonical text.

- `consultation_message(message)` — [expert_reviews/templatetags/consultation_content.py:8](../../expert_reviews/templatetags/consultation_content.py#L8) (through line 9).
  Return expression(s): `message_display(message)`.
- `consultation_text(record, field)` — [expert_reviews/templatetags/consultation_content.py:13](../../expert_reviews/templatetags/consultation_content.py#L13) (through line 14).
  Return expression(s): `record_display(record, field)`.

### [expert_reviews/urls.py](../../expert_reviews/urls.py)

Named URL routing for this app; Django resolves these callbacks dynamically. Route names are compatibility contracts and were retained.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [expert_reviews/views.py](../../expert_reviews/views.py)

Farmer requests/revocation and expert-assigned case views/messages/reviews/settings. Shared renderers preserve full authorized context on invalid submissions; locks recheck consent/assignment before writes.

Cross-app imports (including guarded/lazy imports): `advisory`, `diagnoses`, `notifications`, `users`, `weather`.

Direct render/load references: `expert_reviews/case_detail.html`, `expert_reviews/history.html`, `expert_reviews/settings_account.html`, `users/settings_notifications.html`.

- `farmer_required(view_func)` — [expert_reviews/views.py:23](../../expert_reviews/views.py#L23) (through line 29).
  Return expression(s): `wrapped`; `view_func(request, *args, **kwargs)`.
- `expert_required(view_func)` — [expert_reviews/views.py:32](../../expert_reviews/views.py#L32) (through line 38).
  Return expression(s): `wrapped`; `view_func(request, *args, **kwargs)`.
- `request_review(request, case_id)` — [expert_reviews/views.py:45](../../expert_reviews/views.py#L45) (through line 77).
  Return expression(s): `redirect('case-detail', case_id=case.id)`; `HttpResponseBadRequest(form.errors.as_text())`.
  Storage/provider/transaction call names: `transaction.atomic`, `ExpertReferral.objects.create`.
- `revoke_review(request, case_id)` — [expert_reviews/views.py:82](../../expert_reviews/views.py#L82) (through line 102).
  Return expression(s): `redirect('case-detail', case_id=case.id)`.
  Storage/provider/transaction call names: `transaction.atomic`, `active_referral.save`, `Notification.objects.get_or_create`.
- `dashboard(request)` — [expert_reviews/views.py:108](../../expert_reviews/views.py#L108) (through line 125).
  Return expression(s): `render(request, 'expert_reviews/dashboard.html', {'referrals': pending_referrals, 'active_referrals': active_referrals, 'pending_count': pending_referrals.count`.
- `assigned_cases(request)` — [expert_reviews/views.py:129](../../expert_reviews/views.py#L129) (through line 151).
  Return expression(s): `render(request, 'expert_reviews/assigned_cases.html', {'referrals': filtered, 'filter_state': filter_state, 'total_count': referrals.count(), 'pending_count': r`.
- `history(request)` — [expert_reviews/views.py:155](../../expert_reviews/views.py#L155) (through line 157).
  Return expression(s): `render(request, 'expert_reviews/history.html', {'reviews': reviews})`.
- `case_detail(request, referral_id)` — [expert_reviews/views.py:161](../../expert_reviews/views.py#L161) (through line 162).
  Return expression(s): `render_expert_case_detail(request, referral_id)`.
- `render_expert_case_detail(request, referral_id, *, message_form=None, review_form=None, status=200)` — [expert_reviews/views.py:165](../../expert_reviews/views.py#L165) (through line 204).
  Use the full case context only after checking current assignment and consent.
  Return expression(s): `render(request, 'expert_reviews/case_detail.html', {'referral': referral, 'case': case, 'language_switch_url': reverse('expert-case-detail', args=[referral.pk])`.
  Storage/provider/transaction call names: `referral.messages.exclude(sender=request.user).filter(read_at__isnull=True).update`, `AdvisoryVersion.objects.filter(diagnosis_id__in=family_ids, status='succeeded').select_related('diagnosis').order_by`, `RecommendationAction.objects.filter(farmer=case.farmer, advisory_version__diagnosis_id__in=family_ids).select_related('advisory_version', 'advisory_version__diagnosis').order_by`, `WeatherSnapshot.objects.filter(diagnosis_id__in=family_ids).select_related('diagnosis').order_by`, `AdvisoryVersion.objects.filter(diagnosis_id__in=family_ids, status='succeeded').select_related`, `RecommendationAction.objects.filter(farmer=case.farmer, advisory_version__diagnosis_id__in=family_ids).select_related`, `WeatherSnapshot.objects.filter(diagnosis_id__in=family_ids).select_related`, `AdvisoryVersion.objects.filter`, `RecommendationAction.objects.filter`, `WeatherSnapshot.objects.filter`.
  Static call hints: [expert_reviews/views.py:162](../../expert_reviews/views.py#L162), [expert_reviews/views.py:248](../../expert_reviews/views.py#L248), [expert_reviews/views.py:287](../../expert_reviews/views.py#L287).
- `follow_up_image(request, referral_id, follow_up_id)` — [expert_reviews/views.py:208](../../expert_reviews/views.py#L208) (through line 221).
  Return expression(s): `response`.
- `_message_referral_for(request, referral_id)` — [expert_reviews/views.py:224](../../expert_reviews/views.py#L224) (through line 230).
  Return expression(s): `(referral, is_farmer)`.
  Storage/provider/transaction call names: `ExpertReferral.objects.select_related`.
  Static call hints: [expert_reviews/views.py:236](../../expert_reviews/views.py#L236), [expert_reviews/views.py:242](../../expert_reviews/views.py#L242).
- `send_message(request, referral_id)` — [expert_reviews/views.py:235](../../expert_reviews/views.py#L235) (through line 264).
  Return expression(s): `redirect('case-detail', case_id=referral.diagnosis_id) if is_farmer else redirect('expert-case-detail', referral_id=referral.id)`; `render_expert_case_detail(request, referral_id, message_form=form, status=400)`; `render_case_detail(request, owned_case(request, referral.diagnosis_id), message_form=form, status=400)`.
  Storage/provider/transaction call names: `transaction.atomic`, `ExpertReferral.objects.select_for_update().get`, `form.save`, `message.save`, `ExpertReferral.objects.select_for_update`.
- `class SubmitReviewForm(forms.ModelForm)` — [expert_reviews/views.py:267](../../expert_reviews/views.py#L267) (through line 270).
  Static call hints: [expert_reviews/views.py:191](../../expert_reviews/views.py#L191), [expert_reviews/views.py:285](../../expert_reviews/views.py#L285).
- `class Meta()` — [expert_reviews/views.py:268](../../expert_reviews/views.py#L268) (through line 270).
- `submit_review(request, referral_id)` — [expert_reviews/views.py:274](../../expert_reviews/views.py#L274) (through line 307).
  Return expression(s): `redirect('expert-dashboard')`; `render_expert_case_detail(request, referral.id, review_form=form, status=400)`.
  Storage/provider/transaction call names: `transaction.atomic`, `referral.save`, `ExpertReferral.objects.select_for_update`, `form.save`, `review.save`.
- `case_image(request, referral_id)` — [expert_reviews/views.py:311](../../expert_reviews/views.py#L311) (through line 347).
  Return expression(s): `response`.
- `settings_account(request)` — [expert_reviews/views.py:350](../../expert_reviews/views.py#L350) (through line 372).
  Return expression(s): `render(request, 'expert_reviews/settings_account.html', {'form': form, 'profile_form': profile_form, 'profile': profile})`; `redirect('expert-settings')`.
  Storage/provider/transaction call names: `ExpertProfile.objects.get_or_create`, `transaction.atomic`, `form.save`, `profile_form.save`, `saved_profile.save`.
- `settings_preferences(request)` — [expert_reviews/views.py:376](../../expert_reviews/views.py#L376) (through line 378).
  Return expression(s): `preferences_page(request, 'expert-settings-preferences')`.
- `settings_notifications(request)` — [expert_reviews/views.py:382](../../expert_reviews/views.py#L382) (through line 383).
  Return expression(s): `render(request, 'users/settings_notifications.html')`.

## notifications

### [notifications/__init__.py](../../notifications/__init__.py)

Python/Django package marker. An empty marker is legitimate discovery infrastructure, not redundant business logic.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [notifications/admin.py](../../notifications/admin.py)

Standard admin scaffold; small or empty framework discovery modules are legitimate.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [notifications/apps.py](../../notifications/apps.py)

Django AppConfig identity and framework app discovery. This standard framework boundary should remain in the app.

- `class NotificationsConfig(AppConfig)` — [notifications/apps.py:4](../../notifications/apps.py#L4) (through line 6).

### [notifications/context_processors.py](../../notifications/context_processors.py)

Django template hook for current-recipient unread count. A four-line file is justified by the framework import/discovery contract.

- `unread_notifications(request)` — [notifications/context_processors.py:1](../../notifications/context_processors.py#L1) (through line 4).
  Return expression(s): `{'unread_notifications_count': 0}`; `{'unread_notifications_count': request.user.notifications.filter(read_at__isnull=True).count()}`.

### [notifications/models.py](../../notifications/models.py)

Recipient-owned persisted notification events, event-key deduplication, unread/read state and translated display labels.

Cross-app imports (including guarded/lazy imports): `users`.

- `class Notification(models.Model)` — [notifications/models.py:6](../../notifications/models.py#L6) (through line 33).
- `class EventType(models.TextChoices)` — [notifications/models.py:7](../../notifications/models.py#L7) (through line 13).
- `class Meta()` — [notifications/models.py:23](../../notifications/models.py#L23) (through line 27).
- `__str__(self)` — [notifications/models.py:29](../../notifications/models.py#L29) (through line 30).
  Return expression(s): `f'{self.recipient.email} - {self.event_type}'`.
- `is_read(self)` — [notifications/models.py:32](../../notifications/models.py#L32) (through line 33).
  Return expression(s): `self.read_at is not None`.

### [notifications/urls.py](../../notifications/urls.py)

Named URL routing for this app; Django resolves these callbacks dynamically. Route names are compatibility contracts and were retained.

No locally defined public function/class; active through imports, configuration or framework discovery.


### [notifications/views.py](../../notifications/views.py)

Own inbox rendering, consent-aware action links and POST-only own-recipient read actions. Referral batching exists; diagnosis dereferencing in message entries remains an N+1 opportunity.

Cross-app imports (including guarded/lazy imports): `expert_reviews`, `users`.

Direct render/load references: `notifications/inbox.html`.

- `inbox(request)` — [notifications/views.py:10](../../notifications/views.py#L10) (through line 54).
  Return expression(s): `render(request, 'notifications/inbox.html', {'notifications': notifications, 'base_template': base_template})`.
  Storage/provider/transaction call names: `ExpertReferral.objects.filter`.
- `mark_read(request, notification_id)` — [notifications/views.py:58](../../notifications/views.py#L58) (through line 63).
  Return expression(s): `redirect('notifications:inbox')`.
  Storage/provider/transaction call names: `notification.save`.
- `mark_all_read(request)` — [notifications/views.py:67](../../notifications/views.py#L67) (through line 69).
  Return expression(s): `redirect('notifications:inbox')`.
  Storage/provider/transaction call names: `request.user.notifications.filter(read_at__isnull=True).update`.

## Frontend, assets, tests, scripts and documentation

| Folder/file | Responsibility and separation |
|---|---|
| `templates/base.html` | Shared navigation, language menu, messages and base assets; app templates extend it. |
| App `templates/` | Feature-specific pages and reusable weather/administrative fields; compiled through Django loaders. |
| `static/js/farmer-registration.js` | Accessible show/hide password controls and repeated-submit presentation guard; server validation remains authoritative. |
| `static/js/registration.js` | Unreferenced legacy multi-step registration script. Candidate for later removal; not loaded by the current farmer template. |
| `static/js/upload.js` | Required image preview/drop/replace/remove interactions, optional crop/location state and submission UX. |
| `static/js/location-selectors.js` | Dependent administrative option fetching, pagination/search and synchronized hidden geographic ID. |
| `static/js/search-combobox.js` | Searchable select interaction; shared presentation rather than geographic authority. |
| `static/js/farm-location-picker.js` | Still-active optional correction map/pin behavior; not required by dropdown-only farm creation. |
| `static/js/crop-follow-up.js` | Optional follow-up photo preview and submission interaction. |
| `static/js/settings.js`, `workspace-navigation.js` | Settings interaction and responsive workspace navigation. |
| `static/css/app.css`, `static/img/` | Existing shared design, responsive/Ethiopic typography and public UI illustrations. Do not confuse these with private uploaded leaf images. |
| `locale/sw`, `locale/am` | Source PO and compiled MO interface catalogs; English comes from source messages. |
| App `tests/` | Behavior-specific regression coverage, including concurrency, image rollback, privacy and localization; no consolidation or deletions. |
| `diagnoses/tests/fixtures.py` | Shared in-memory upload fixtures; not farmer media. |
| App `migrations/` | Ordered durable schema/data history; preserve dependency graph and historical import compatibility. |
| `scripts/testing/run_regression.py` | Full/targeted Django discovery with a separate test PostgreSQL database, temp media, test IDs and log summaries. |
| `scripts/testing/check_*_integration.py` | Explicit bounded provider probes; not secretly run by unit discovery. |
| `scripts/browser/check_*.py` | Scenario browser harnesses; inspect individual isolation/cleanup before running older scripts. The localization harness uses disposable PG/media and mocked provider weather. |
| `scripts/maintenance/` | Explicit audits, asset/geographic preparation and guarded maintenance. Movement/import tools are not safe to execute merely because they live here. |
| `compile_po.py` | Explicit catalog compilation writes MO files; not executed during this read/compare verification. |
| `knowledge_assets/` | Educational reference documents, source/claim ledgers and coverage manifests. Production-approved evidence has separate governance. |
| `model_artifacts/` | Six tracked class-label/metadata JSON files for three crops; excluded Keras weights must be supplied separately. |
| `docs/reference`, `docs/reports` | Setup/design/integration references versus historical technical reports. Old reports are evidence of their date, not authority over current code. |
| `README.md`, `.env.example`, `requirements.txt`, `compose.yaml` | Current setup, nonsecret configuration example, dependencies and local PostgreSQL service definition. |
| `.gitignore` | Excludes secrets, uploads, Chroma runtime, weights, caches and private QA output; does not delete them locally. |

## Full source-path overview

This snapshot lists tracked and nonignored source paths from Git, including the new review documents. Generated caches, private `.artifacts`, uploads, runtime Chroma, virtual environments and Git internals are excluded. An ignored path is not automatically obsolete; local weights and runtime databases are required external state.

```text
.env.example
.gitignore
README.md
advisory/__init__.py
advisory/actions.py
advisory/admin.py
advisory/apps.py
advisory/chat.py
advisory/chat_context.py
advisory/chat_facts.py
advisory/context.py
advisory/forms.py
advisory/generation_context.py
advisory/knowledge.py
advisory/language.py
advisory/library.py
advisory/management/commands/import_demo_guides.py
advisory/management/commands/import_knowledge_archive.py
advisory/management/commands/import_legacy_knowledge.py
advisory/management/commands/ingest_knowledge.py
advisory/management/commands/run_advisory_worker.py
advisory/migrations/0001_initial.py
advisory/migrations/0002_ai_chat.py
advisory/migrations/0003_advisoryversion_advisorygenerationjob_and_more.py
advisory/migrations/0004_knowledgedocument_knowledgedocumentversion_and_more.py
advisory/migrations/0005_advisorygenerationjob_execution_fields.py
advisory/migrations/0006_global_chat_sessions.py
advisory/migrations/0007_recommendation_actions.py
advisory/migrations/0008_knowledge_prototype_scope.py
advisory/migrations/0009_make_legacy_reason_optional.py
advisory/migrations/0010_make_legacy_advisory_columns_optional.py
advisory/migrations/__init__.py
advisory/models.py
advisory/presentation.py
advisory/prototype.py
advisory/selection.py
advisory/services.py
advisory/sources/maize_common_rust.md
advisory/sources/maize_gray_leaf_spot.md
advisory/sources/maize_nclb.md
advisory/sources/potato_early_blight.md
advisory/sources/potato_late_blight.md
advisory/sources/tomato_bacterial_spot.md
advisory/sources/tomato_early_blight.md
advisory/sources/tomato_late_blight.md
advisory/sources/tomato_leaf_mold.md
advisory/sources/tomato_mosaic_virus.md
advisory/sources/tomato_septoria_leaf_spot.md
advisory/sources/tomato_target_spot.md
advisory/sources/tomato_yellow_leaf_curl_virus.md
advisory/templates/advisory/_advisory_sections.html
advisory/templates/advisory/_floating_chat.html
advisory/templates/advisory/_generation_progress.html
advisory/templates/advisory/_uncertain_advisory_notice.html
advisory/templates/advisory/chat.html
advisory/templates/advisory/library.html
advisory/templatetags/__init__.py
advisory/templatetags/advisory_display.py
advisory/tests/__init__.py
advisory/tests/test_advisory_and_ingestion.py
advisory/tests/test_chat.py
advisory/tests/test_chat_reliability.py
advisory/tests/test_claim_ownership.py
advisory/tests/test_confidence_threshold.py
advisory/tests/test_consultation_facts.py
advisory/tests/test_display.py
advisory/tests/test_expanded_guides.py
advisory/tests/test_global_chat.py
advisory/tests/test_knowledge.py
advisory/tests/test_language_detection.py
advisory/tests/test_persistent_output.py
advisory/tests/test_prototype.py
advisory/tests/test_uncertain_advisories.py
advisory/tests/test_weather_consistency.py
advisory/tests/test_workflow.py
advisory/uncertainty.py
advisory/urls.py
advisory/views.py
advisory/workflow.py
compile_po.py
compose.yaml
config/__init__.py
config/asgi.py
config/settings.py
config/urls.py
config/wsgi.py
crops/__init__.py
crops/admin.py
crops/apps.py
crops/farms.py
crops/forms.py
crops/management/__init__.py
crops/management/commands/__init__.py
crops/management/commands/audit_crop_registrations.py
crops/management/commands/bootstrap_farms.py
crops/migrations/0001_initial.py
crops/migrations/0002_crop_coordinate_address_crop_coordinate_precision_and_more.py
crops/migrations/0003_crop_admin_area_crop_country_crop_country_name_and_more.py
crops/migrations/0004_crop_legacy_location_text_farm_legacy_location_text.py
crops/migrations/0005_crop_archived_at_farm_archived_at.py
crops/migrations/0006_preserve_legacy_growing_sites.py
crops/migrations/__init__.py
crops/models.py
crops/templates/crops/archive_confirm.html
crops/templates/crops/crop_detail.html
crops/templates/crops/crop_form.html
crops/templates/crops/crop_list.html
crops/templates/crops/crop_restore_confirm.html
crops/templates/crops/farm_delete_confirm.html
crops/templates/crops/farm_form.html
crops/templates/crops/farm_list.html
crops/tests/__init__.py
crops/tests/test_crops.py
crops/tests/test_management.py
crops/tests/test_registration_flow.py
crops/urls.py
crops/views.py
diagnoses/__init__.py
diagnoses/admin.py
diagnoses/apps.py
diagnoses/followups.py
diagnoses/forms.py
diagnoses/inference.py
diagnoses/labels.py
diagnoses/locations.py
diagnoses/migrations/0001_initial.py
diagnoses/migrations/0002_initial.py
diagnoses/migrations/0003_diagnosiscase_registered_crop.py
diagnoses/migrations/0004_diagnosiscase_completed_at_and_more.py
diagnoses/migrations/0005_case_followups_and_reassessments.py
diagnoses/migrations/0006_diagnosiscase_inference_image_sha256.py
diagnoses/migrations/0007_casefollowup_condition.py
diagnoses/migrations/0008_growing_location_snapshot.py
diagnoses/migrations/__init__.py
diagnoses/models.py
diagnoses/processing.py
diagnoses/templates/diagnoses/_follow_up_form.html
diagnoses/templates/diagnoses/_follow_up_observation.html
diagnoses/templates/diagnoses/analyzing.html
diagnoses/templates/diagnoses/case_detail.html
diagnoses/templates/diagnoses/dashboard.html
diagnoses/templates/diagnoses/experts.html
diagnoses/templates/diagnoses/guidance.html
diagnoses/templates/diagnoses/history.html
diagnoses/templates/diagnoses/select_crop.html
diagnoses/templates/diagnoses/upload.html
diagnoses/tests/__init__.py
diagnoses/tests/fixtures.py
diagnoses/tests/test_consultation_ui.py
diagnoses/tests/test_crops_integration.py
diagnoses/tests/test_dashboard_integration.py
diagnoses/tests/test_followup_interface.py
diagnoses/tests/test_followup_submission.py
diagnoses/tests/test_followups.py
diagnoses/tests/test_forms.py
diagnoses/tests/test_image_isolation.py
diagnoses/tests/test_inference.py
diagnoses/tests/test_interface_quality.py
diagnoses/tests/test_optional_upload.py
diagnoses/tests/test_processing.py
diagnoses/tests/test_reassessment_storage.py
diagnoses/tests/test_upload_integration.py
diagnoses/tests/test_views.py
diagnoses/urls.py
diagnoses/views.py
docs/DEMONSTRATION_SETUP.md
docs/REPOSITORY_FILE_MOVES.md
docs/REPOSITORY_ORGANIZATION.md
docs/reference/CODEBASE_STUDY_GUIDE.md
docs/reference/DESIGN_SCREEN_INDEX.md
docs/reference/MODEL_INTEGRATION.md
docs/reference/PHASE1_KNOWLEDGE_INTEGRATION.md
docs/reference/PHASE2_CHAT_LANGUAGE.md
docs/reference/PRODUCTION_CODE_REFERENCE.md
docs/reports/CHATBOT_CONTEXT_RELIABILITY.md
docs/reports/CROP_REGISTRATION_WORKFLOW.md
docs/reports/EXPERTS_FOLLOWUP_UI_REFINEMENT.md
docs/reports/FARM_FORM_SIMPLIFICATION.md
docs/reports/FARM_REGISTRATION_CLEANUP.md
docs/reports/FOLLOW_UP_SIMPLIFICATION.md
docs/reports/HIDASE_LOCATION_RESOLUTION.md
docs/reports/INTERFACE_LOCALIZATION.md
docs/reports/LOCATION_DROPDOWN_FIX.md
docs/reports/LOCATION_REGISTRATION_VERIFICATION.md
docs/reports/MAINTAINABILITY_REVIEW.md
docs/reports/NATIONWIDE_GEOGRAPHY_COVERAGE.md
docs/reports/OPTIONAL_DIAGNOSIS_UPLOAD.md
docs/reports/SETTINGS_UI_REDESIGN.md
docs/reports/UNCERTAIN_ADVISORY_GUIDANCE.md
docs/reports/WEATHER_INTEGRATION.md
docs/reports/WEATHER_UI_CLEANUP.md
expert_reviews/__init__.py
expert_reviews/admin.py
expert_reviews/apps.py
expert_reviews/content.py
expert_reviews/forms.py
expert_reviews/migrations/0001_initial.py
expert_reviews/migrations/0002_expertreferral_recipient_choice_and_more.py
expert_reviews/migrations/0003_expertprofile_service_areas.py
expert_reviews/migrations/__init__.py
expert_reviews/models.py
expert_reviews/services.py
expert_reviews/templates/expert_reviews/assigned_cases.html
expert_reviews/templates/expert_reviews/case_detail.html
expert_reviews/templates/expert_reviews/dashboard.html
expert_reviews/templates/expert_reviews/history.html
expert_reviews/templates/expert_reviews/settings_account.html
expert_reviews/templatetags/__init__.py
expert_reviews/templatetags/consultation_content.py
expert_reviews/tests/__init__.py
expert_reviews/tests/test_consultation_communication.py
expert_reviews/tests/test_reviews.py
expert_reviews/tests/test_validation_context.py
expert_reviews/urls.py
expert_reviews/views.py
knowledge_assets/expanded_guides/CLAIM_SOURCE_LEDGER.csv
knowledge_assets/expanded_guides/SYMPTOM_DIFFERENTIAL_INDEX.csv
knowledge_assets/expanded_guides/SYMPTOM_SECTION_SOURCE_LEDGER.csv
knowledge_assets/expanded_guides/TEST_QUESTIONS.md
knowledge_assets/expanded_guides/guides/maize_common_rust.md
knowledge_assets/expanded_guides/guides/maize_common_rust_am.md
knowledge_assets/expanded_guides/guides/maize_common_rust_sw.md
knowledge_assets/expanded_guides/guides/maize_gray_leaf_spot.md
knowledge_assets/expanded_guides/guides/maize_gray_leaf_spot_am.md
knowledge_assets/expanded_guides/guides/maize_gray_leaf_spot_sw.md
knowledge_assets/expanded_guides/guides/maize_northern_leaf_blight.md
knowledge_assets/expanded_guides/guides/maize_northern_leaf_blight_am.md
knowledge_assets/expanded_guides/guides/maize_northern_leaf_blight_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_brown_leaf_edges.md
knowledge_assets/expanded_guides/guides/maize_symptom_brown_leaf_edges_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_brown_leaf_edges_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_cigar_lesions.md
knowledge_assets/expanded_guides/guides/maize_symptom_cigar_lesions_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_cigar_lesions_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_rectangular_gray.md
knowledge_assets/expanded_guides/guides/maize_symptom_rectangular_gray_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_rectangular_gray_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_rust_pustules.md
knowledge_assets/expanded_guides/guides/maize_symptom_rust_pustules_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_rust_pustules_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_stripe_mosaic.md
knowledge_assets/expanded_guides/guides/maize_symptom_stripe_mosaic_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_stripe_mosaic_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_stunted_purple.md
knowledge_assets/expanded_guides/guides/maize_symptom_stunted_purple_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_stunted_purple_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_tiny_brown_spots.md
knowledge_assets/expanded_guides/guides/maize_symptom_tiny_brown_spots_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_tiny_brown_spots_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_wilting_lodging.md
knowledge_assets/expanded_guides/guides/maize_symptom_wilting_lodging_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_wilting_lodging_sw.md
knowledge_assets/expanded_guides/guides/maize_symptom_yellow_v_tips.md
knowledge_assets/expanded_guides/guides/maize_symptom_yellow_v_tips_am.md
knowledge_assets/expanded_guides/guides/maize_symptom_yellow_v_tips_sw.md
knowledge_assets/expanded_guides/guides/potato_early_blight.md
knowledge_assets/expanded_guides/guides/potato_early_blight_am.md
knowledge_assets/expanded_guides/guides/potato_early_blight_sw.md
knowledge_assets/expanded_guides/guides/potato_late_blight.md
knowledge_assets/expanded_guides/guides/potato_late_blight_am.md
knowledge_assets/expanded_guides/guides/potato_late_blight_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_black_stem_base.md
knowledge_assets/expanded_guides/guides/potato_symptom_black_stem_base_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_black_stem_base_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_curl_mosaic.md
knowledge_assets/expanded_guides/guides/potato_symptom_curl_mosaic_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_curl_mosaic_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_dark_ringed_spots.md
knowledge_assets/expanded_guides/guides/potato_symptom_dark_ringed_spots_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_dark_ringed_spots_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_rough_scab.md
knowledge_assets/expanded_guides/guides/potato_symptom_rough_scab_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_rough_scab_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_soft_rotten_tuber.md
knowledge_assets/expanded_guides/guides/potato_symptom_soft_rotten_tuber_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_soft_rotten_tuber_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_tuber_sunken_spots.md
knowledge_assets/expanded_guides/guides/potato_symptom_tuber_sunken_spots_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_tuber_sunken_spots_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_water_soaked_blots.md
knowledge_assets/expanded_guides/guides/potato_symptom_water_soaked_blots_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_water_soaked_blots_sw.md
knowledge_assets/expanded_guides/guides/potato_symptom_yellow_wilt.md
knowledge_assets/expanded_guides/guides/potato_symptom_yellow_wilt_am.md
knowledge_assets/expanded_guides/guides/potato_symptom_yellow_wilt_sw.md
knowledge_assets/expanded_guides/guides/tomato_bacterial_spot.md
knowledge_assets/expanded_guides/guides/tomato_bacterial_spot_am.md
knowledge_assets/expanded_guides/guides/tomato_bacterial_spot_sw.md
knowledge_assets/expanded_guides/guides/tomato_early_blight.md
knowledge_assets/expanded_guides/guides/tomato_early_blight_am.md
knowledge_assets/expanded_guides/guides/tomato_early_blight_sw.md
knowledge_assets/expanded_guides/guides/tomato_late_blight.md
knowledge_assets/expanded_guides/guides/tomato_late_blight_am.md
knowledge_assets/expanded_guides/guides/tomato_late_blight_sw.md
knowledge_assets/expanded_guides/guides/tomato_leaf_mold.md
knowledge_assets/expanded_guides/guides/tomato_leaf_mold_am.md
knowledge_assets/expanded_guides/guides/tomato_leaf_mold_sw.md
knowledge_assets/expanded_guides/guides/tomato_mosaic_virus.md
knowledge_assets/expanded_guides/guides/tomato_mosaic_virus_am.md
knowledge_assets/expanded_guides/guides/tomato_mosaic_virus_sw.md
knowledge_assets/expanded_guides/guides/tomato_septoria_leaf_spot.md
knowledge_assets/expanded_guides/guides/tomato_septoria_leaf_spot_am.md
knowledge_assets/expanded_guides/guides/tomato_septoria_leaf_spot_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_black_dots_leaves.md
knowledge_assets/expanded_guides/guides/tomato_symptom_black_dots_leaves_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_black_dots_leaves_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_black_fruit_spots.md
knowledge_assets/expanded_guides/guides/tomato_symptom_black_fruit_spots_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_black_fruit_spots_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_dark_stem_lesions.md
knowledge_assets/expanded_guides/guides/tomato_symptom_dark_stem_lesions_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_dark_stem_lesions_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_fruit_black_bottom.md
knowledge_assets/expanded_guides/guides/tomato_symptom_fruit_black_bottom_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_fruit_black_bottom_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_general_yellowing.md
knowledge_assets/expanded_guides/guides/tomato_symptom_general_yellowing_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_general_yellowing_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_holes_in_leaves.md
knowledge_assets/expanded_guides/guides/tomato_symptom_holes_in_leaves_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_holes_in_leaves_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_mosaic_mottling.md
knowledge_assets/expanded_guides/guides/tomato_symptom_mosaic_mottling_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_mosaic_mottling_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_seedling_collapse.md
knowledge_assets/expanded_guides/guides/tomato_symptom_seedling_collapse_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_seedling_collapse_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_stippling_webbing.md
knowledge_assets/expanded_guides/guides/tomato_symptom_stippling_webbing_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_stippling_webbing_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_stunted_poor_fruit.md
knowledge_assets/expanded_guides/guides/tomato_symptom_stunted_poor_fruit_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_stunted_poor_fruit_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_target_rings.md
knowledge_assets/expanded_guides/guides/tomato_symptom_target_rings_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_target_rings_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_tiny_gray_spots.md
knowledge_assets/expanded_guides/guides/tomato_symptom_tiny_gray_spots_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_tiny_gray_spots_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_wet_dark_blotches.md
knowledge_assets/expanded_guides/guides/tomato_symptom_wet_dark_blotches_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_wet_dark_blotches_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_wilt_yellow_one_side.md
knowledge_assets/expanded_guides/guides/tomato_symptom_wilt_yellow_one_side_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_wilt_yellow_one_side_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_yellow_curl.md
knowledge_assets/expanded_guides/guides/tomato_symptom_yellow_curl_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_yellow_curl_sw.md
knowledge_assets/expanded_guides/guides/tomato_symptom_yellow_patches_fuzzy_undersides.md
knowledge_assets/expanded_guides/guides/tomato_symptom_yellow_patches_fuzzy_undersides_am.md
knowledge_assets/expanded_guides/guides/tomato_symptom_yellow_patches_fuzzy_undersides_sw.md
knowledge_assets/expanded_guides/guides/tomato_target_spot.md
knowledge_assets/expanded_guides/guides/tomato_target_spot_am.md
knowledge_assets/expanded_guides/guides/tomato_target_spot_sw.md
knowledge_assets/expanded_guides/guides/tomato_yellow_leaf_curl_virus.md
knowledge_assets/expanded_guides/guides/tomato_yellow_leaf_curl_virus_am.md
knowledge_assets/expanded_guides/guides/tomato_yellow_leaf_curl_virus_sw.md
knowledge_assets/expanded_guides/manifest.json
knowledge_assets/expanded_guides/multilingual_manifest.json
knowledge_assets/farmsra_rag_v6/ACADEMIC_RAG_EVALUATION_TEST_CASES.csv
knowledge_assets/farmsra_rag_v6/ACCURACY_REVIEW_SUMMARY.txt
knowledge_assets/farmsra_rag_v6/ENGLISH_SOURCE_AND_CLAIM_LEDGER.csv
knowledge_assets/farmsra_rag_v6/FARMER_ADVISORY_UI_SPECIFICATION.txt
knowledge_assets/farmsra_rag_v6/FARMER_DISPLAY_CONTENT_BY_MODEL_CLASS.json
knowledge_assets/farmsra_rag_v6/MODEL_CLASS_AND_UI_COVERAGE.csv
knowledge_assets/farmsra_rag_v6/QA_CHECKS.csv
knowledge_assets/farmsra_rag_v6/README_AND_INTEGRATION.txt
knowledge_assets/farmsra_rag_v6/general_app_scope_and_low_confidence.md
knowledge_assets/farmsra_rag_v6/general_app_scope_and_low_confidence_am.md
knowledge_assets/farmsra_rag_v6/general_app_scope_and_low_confidence_sw.md
knowledge_assets/farmsra_rag_v6/general_how_to_take_a_good_leaf_photo.md
knowledge_assets/farmsra_rag_v6/general_how_to_take_a_good_leaf_photo_am.md
knowledge_assets/farmsra_rag_v6/general_how_to_take_a_good_leaf_photo_sw.md
knowledge_assets/farmsra_rag_v6/general_integrated_pest_management.md
knowledge_assets/farmsra_rag_v6/general_integrated_pest_management_am.md
knowledge_assets/farmsra_rag_v6/general_integrated_pest_management_sw.md
knowledge_assets/farmsra_rag_v6/general_safe_pesticide_use.md
knowledge_assets/farmsra_rag_v6/general_safe_pesticide_use_am.md
knowledge_assets/farmsra_rag_v6/general_safe_pesticide_use_sw.md
knowledge_assets/farmsra_rag_v6/general_weather_and_disease_risk.md
knowledge_assets/farmsra_rag_v6/general_weather_and_disease_risk_am.md
knowledge_assets/farmsra_rag_v6/general_weather_and_disease_risk_sw.md
knowledge_assets/farmsra_rag_v6/general_when_to_consult_an_expert.md
knowledge_assets/farmsra_rag_v6/general_when_to_consult_an_expert_am.md
knowledge_assets/farmsra_rag_v6/general_when_to_consult_an_expert_sw.md
knowledge_assets/farmsra_rag_v6/maize_common_rust.md
knowledge_assets/farmsra_rag_v6/maize_common_rust_am.md
knowledge_assets/farmsra_rag_v6/maize_common_rust_sw.md
knowledge_assets/farmsra_rag_v6/maize_gray_leaf_spot.md
knowledge_assets/farmsra_rag_v6/maize_gray_leaf_spot_am.md
knowledge_assets/farmsra_rag_v6/maize_gray_leaf_spot_sw.md
knowledge_assets/farmsra_rag_v6/maize_healthy.md
knowledge_assets/farmsra_rag_v6/maize_healthy_am.md
knowledge_assets/farmsra_rag_v6/maize_healthy_sw.md
knowledge_assets/farmsra_rag_v6/maize_northern_leaf_blight.md
knowledge_assets/farmsra_rag_v6/maize_northern_leaf_blight_am.md
knowledge_assets/farmsra_rag_v6/maize_northern_leaf_blight_sw.md
knowledge_assets/farmsra_rag_v6/potato_early_blight.md
knowledge_assets/farmsra_rag_v6/potato_early_blight_am.md
knowledge_assets/farmsra_rag_v6/potato_early_blight_sw.md
knowledge_assets/farmsra_rag_v6/potato_healthy.md
knowledge_assets/farmsra_rag_v6/potato_healthy_am.md
knowledge_assets/farmsra_rag_v6/potato_healthy_sw.md
knowledge_assets/farmsra_rag_v6/potato_late_blight.md
knowledge_assets/farmsra_rag_v6/potato_late_blight_am.md
knowledge_assets/farmsra_rag_v6/potato_late_blight_sw.md
knowledge_assets/farmsra_rag_v6/tomato_bacterial_spot.md
knowledge_assets/farmsra_rag_v6/tomato_bacterial_spot_am.md
knowledge_assets/farmsra_rag_v6/tomato_bacterial_spot_sw.md
knowledge_assets/farmsra_rag_v6/tomato_early_blight.md
knowledge_assets/farmsra_rag_v6/tomato_early_blight_am.md
knowledge_assets/farmsra_rag_v6/tomato_early_blight_sw.md
knowledge_assets/farmsra_rag_v6/tomato_healthy.md
knowledge_assets/farmsra_rag_v6/tomato_healthy_am.md
knowledge_assets/farmsra_rag_v6/tomato_healthy_sw.md
knowledge_assets/farmsra_rag_v6/tomato_late_blight.md
knowledge_assets/farmsra_rag_v6/tomato_late_blight_am.md
knowledge_assets/farmsra_rag_v6/tomato_late_blight_sw.md
knowledge_assets/farmsra_rag_v6/tomato_leaf_mold.md
knowledge_assets/farmsra_rag_v6/tomato_leaf_mold_am.md
knowledge_assets/farmsra_rag_v6/tomato_leaf_mold_sw.md
knowledge_assets/farmsra_rag_v6/tomato_mosaic_virus.md
knowledge_assets/farmsra_rag_v6/tomato_mosaic_virus_am.md
knowledge_assets/farmsra_rag_v6/tomato_mosaic_virus_sw.md
knowledge_assets/farmsra_rag_v6/tomato_septoria_leaf_spot.md
knowledge_assets/farmsra_rag_v6/tomato_septoria_leaf_spot_am.md
knowledge_assets/farmsra_rag_v6/tomato_septoria_leaf_spot_sw.md
knowledge_assets/farmsra_rag_v6/tomato_spider_mites.md
knowledge_assets/farmsra_rag_v6/tomato_spider_mites_am.md
knowledge_assets/farmsra_rag_v6/tomato_spider_mites_sw.md
knowledge_assets/farmsra_rag_v6/tomato_target_spot.md
knowledge_assets/farmsra_rag_v6/tomato_target_spot_am.md
knowledge_assets/farmsra_rag_v6/tomato_target_spot_sw.md
knowledge_assets/farmsra_rag_v6/tomato_yellow_leaf_curl_virus.md
knowledge_assets/farmsra_rag_v6/tomato_yellow_leaf_curl_virus_am.md
knowledge_assets/farmsra_rag_v6/tomato_yellow_leaf_curl_virus_sw.md
locale/am/LC_MESSAGES/django.mo
locale/am/LC_MESSAGES/django.po
locale/sw/LC_MESSAGES/django.mo
locale/sw/LC_MESSAGES/django.po
manage.py
model_artifacts/maize/maize_classes.json
model_artifacts/maize/maize_model_metadata.json
model_artifacts/potato/potato_classes.json
model_artifacts/potato/potato_model_metadata.json
model_artifacts/tomato/tomato_classes.json
model_artifacts/tomato/tomato_model_metadata.json
notifications/__init__.py
notifications/admin.py
notifications/apps.py
notifications/context_processors.py
notifications/migrations/0001_initial.py
notifications/migrations/0002_notification_event_key_and_more.py
notifications/migrations/0003_alter_notification_event_type.py
notifications/migrations/__init__.py
notifications/models.py
notifications/templates/notifications/inbox.html
notifications/tests/__init__.py
notifications/tests/test_notifications.py
notifications/urls.py
notifications/views.py
requirements.txt
scripts/browser/README.md
scripts/browser/check_chat_reliability.py
scripts/browser/check_crop_workflow.py
scripts/browser/check_demo_profiles.py
scripts/browser/check_demo_setup.py
scripts/browser/check_experts_followup_ui.py
scripts/browser/check_farm_registration_ui.py
scripts/browser/check_farmer_registration_ui.py
scripts/browser/check_localization_ui.py
scripts/browser/check_optional_upload_ui.py
scripts/browser/check_settings_ui.py
scripts/maintenance/README.md
scripts/maintenance/audit_interface_messages.py
scripts/maintenance/audit_repository.py
scripts/maintenance/audit_saved_predictions.py
scripts/maintenance/move_reviewed_files.py
scripts/maintenance/prepare_nationwide_geography.py
scripts/maintenance/verify_nationwide_geography.py
scripts/maintenance/verify_repository.py
scripts/testing/README.md
scripts/testing/check_chat_integration.py
scripts/testing/check_uncertain_advisory_integration.py
scripts/testing/run_regression.py
static/css/app.css
static/img/crop_maize.jpg
static/img/crop_potato.jpg
static/img/crop_tomato.jpg
static/img/dashboard_botanical.png
static/img/farmer_portrait.jpg
static/img/hero_welcome.jpg
static/js/crop-follow-up.js
static/js/farm-location-picker.js
static/js/farmer-registration.js
static/js/location-selectors.js
static/js/registration.js
static/js/search-combobox.js
static/js/settings.js
static/js/upload.js
static/js/workspace-navigation.js
templates/base.html
users/__init__.py
users/admin.py
users/apps.py
users/backends.py
users/demo.py
users/forms.py
users/management/__init__.py
users/management/commands/__init__.py
users/management/commands/seed_demo.py
users/managers.py
users/migrations/0001_initial.py
users/migrations/0002_user_preferred_language.py
users/migrations/0003_user_coordinate_address_user_coordinate_precision_and_more.py
users/migrations/0004_user_admin_area_user_country_name_user_farm_name_and_more.py
users/migrations/0005_user_legacy_location_text.py
users/migrations/__init__.py
users/models.py
users/templates/users/_settings_field.html
users/templates/users/_settings_icon.html
users/templates/users/login.html
users/templates/users/register.html
users/templates/users/settings_account.html
users/templates/users/settings_base.html
users/templates/users/settings_location.html
users/templates/users/settings_notifications.html
users/templates/users/settings_preferences.html
users/templates/users/welcome.html
users/templates/users/workspace_unavailable.html
users/tests/__init__.py
users/tests/test_admin.py
users/tests/test_auth.py
users/tests/test_demo.py
users/tests/test_demo_corrections.py
users/tests/test_demo_message_translations.py
users/tests/test_demo_polish.py
users/tests/test_demo_profiles.py
users/tests/test_localization.py
users/tests/test_models.py
users/tests/test_registration_ui.py
users/tests/test_settings.py
users/tests/test_settings_ui.py
users/views.py
weather/__init__.py
weather/admin.py
weather/admin_forms.py
weather/apps.py
weather/case_state.py
weather/coordinates.py
weather/current.py
weather/geocoding.py
weather/geography.py
weather/geography_views.py
weather/location_forms.py
weather/management/__init__.py
weather/management/commands/__init__.py
weather/management/commands/import_geography.py
weather/management/commands/import_nationwide_geography.py
weather/management/commands/import_ocha_geography.py
weather/management/commands/validate_geography.py
weather/maps.py
weather/migrations/0001_initial.py
weather/migrations/0002_weathercontext_forecast.py
weather/migrations/0003_weather_snapshots.py
weather/migrations/0004_weathercontext_coordinate_source_and_more.py
weather/migrations/0005_administrativearea.py
weather/migrations/0006_alter_weathercontext_location_source_and_more.py
weather/migrations/0007_nationwide_geographic_provenance.py
weather/migrations/__init__.py
weather/models.py
weather/nationwide.py
weather/presentation.py
weather/services.py
weather/templates/weather/admin_location_fields.html
weather/templates/weather/case_summary.html
weather/templates/weather/location_fields.html
weather/templates/weather/location_picker.html
weather/templates/weather/options.html
weather/templates/weather/search.html
weather/templates/weather/widget.html
weather/templatetags/__init__.py
weather/templatetags/weather_display.py
weather/tests/__init__.py
weather/tests/test_context_location_consistency.py
weather/tests/test_current_weather.py
weather/tests/test_dashboard.py
weather/tests/test_dashboard_ui.py
weather/tests/test_diagnosis_weather.py
weather/tests/test_farm_registration.py
weather/tests/test_history.py
weather/tests/test_location_form_state.py
weather/tests/test_location_picker.js
weather/tests/test_location_resolution.py
weather/tests/test_location_selectors.js
weather/tests/test_nationwide_geography.py
weather/tests/test_ocha_import.py
weather/tests/test_simple_farms.py
weather/tests/test_weather_service.py
weather/urls.py
weather/views.py
```
