"""Explicit, local-only demonstration provisioning using existing business workflows.

Credentials, photographs, source licences and ownership ledger are supplied locally;
none is embedded in application source or installed by startup/migrations.
"""
from contextlib import contextmanager
from datetime import timedelta
import hashlib
import json
import os
import time
from pathlib import Path
import uuid

from django.apps import apps
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import CommandError
from django.db import connection, transaction
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import User


def write_json(path, value):
    temporary = path.with_suffix('.pending')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')
    # Windows sync/indexing software can briefly hold the destination open.
    # Retry the atomic rename, never fall back to a truncated in-place write.
    for attempt in range(6):
        try:
            os.replace(temporary, path)
            break
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05 * (2 ** attempt))


class DemoSetup:
    def __init__(self, config_path):
        self.path = Path(config_path).resolve()
        self.config = json.loads(self.path.read_text(encoding='utf-8'))
        self.ledger_path = self.path.parent / 'ownership.json'
        self.ledger = (json.loads(self.ledger_path.read_text(encoding='utf-8')) if self.ledger_path.exists()
                       else {'version': 1, 'owner': str(uuid.uuid4()), 'records': {}, 'media': [], 'jobs': {}})
        self.clients = {}

    def guard(self):
        database = settings.DATABASES['default']
        if (not settings.DEBUG or database['HOST'] not in ('127.0.0.1', 'localhost', '::1')
                or not self.config.get('local_demo_approved')
                or self.config.get('database') != connection.settings_dict['NAME']
                or str(self.config.get('port')) != str(database['PORT'])
                or self.config.get('checkout') != str(settings.BASE_DIR.resolve())):
            raise CommandError('Refusing demo setup outside the explicitly approved local checkout/database.')
        if self.ledger.get('database', self.config['database']) != self.config['database']:
            raise CommandError('Ownership ledger belongs to a different database.')
        accounts = self.config['accounts']
        if ([row['role'] for row in accounts] != ['farmer']*3 + ['expert']*3
                or len({row['email'].lower() for row in accounts}) != 6
                or any(not row['email'].endswith('@demo.test') or not row.get('password') for row in accounts)):
            raise CommandError('Supply six distinct local demo accounts (three farmers, three experts).')
        for index, row in enumerate([*accounts, *([self.config['administrator']] if self.config.get('administrator') else [])]):
            key = 'account-' + str(index)
            existing = User.objects.filter(email__iexact=row['email']).first()
            if existing and (key not in self.ledger['records'] or self.lookup(key) != existing):
                raise CommandError('An account email is already in use and is not owned by this seeder.')
        if self.config.get('administrator'):
            admin = self.config['administrator']
            if not admin['email'].endswith('@demo.test'):
                raise CommandError('The optional administrator must be a separate local demo account.')
            validate_password(admin['password'], User(email=admin['email']))

    def require_backup(self):
        proof = json.loads(Path(self.config['backup_verification']).read_text(encoding='utf-8'))
        dump = Path(proof['dump'])
        if (proof.get('database') != self.config['database'] or not proof.get('restore_verified')
                or not proof.get('media_archive_verified') or not dump.is_file()
                or hashlib.sha256(dump.read_bytes()).hexdigest() != proof.get('dump_sha256')
                or not Path(proof['media_archive']).is_file()):
            raise CommandError('A verified, recoverable database/media backup is required before apply.')

    def save_ledger(self):
        self.ledger['database'] = self.config['database']
        write_json(self.ledger_path, self.ledger)

    @staticmethod
    def signature(obj):
        fields = ('email', 'role', 'date_joined', 'is_staff', 'is_superuser') if isinstance(obj, User) else (
            'farmer_id', 'user_id', 'sender_id', 'expert_id', 'referral_id', 'diagnosis_id', 'session_id', 'case_id', 'created_at', 'name')
        return {field: str(getattr(obj, field)) for field in fields if hasattr(obj, field)}

    def remember(self, key, obj):
        self.ledger['records'][key] = {'model': obj._meta.label, 'pk': str(obj.pk), 'signature': self.signature(obj)}
        self.save_ledger()
        return obj

    def lookup(self, key):
        entry = self.ledger['records'].get(key)
        if not entry:
            return None
        obj = apps.get_model(entry['model']).objects.filter(pk=entry['pk']).first()
        if obj is not None and self.signature(obj) != entry['signature']:
            # Recover an approved rename if a process ended after SQL commit but
            # before recording its new signature. All other identity fields must match.
            actual = self.signature(obj)
            correction = self.ledger.get('content_corrections', {}).get(key, {})
            approved_name = correction.get('replacement', {}).get('name')
            if (obj._meta.label not in ('crops.Farm','crops.Crop') or approved_name is None
                    or actual.get('name') != approved_name
                    or {k:v for k,v in actual.items() if k != 'name'} !=
                       {k:v for k,v in entry['signature'].items() if k != 'name'}):
                raise CommandError('Seeder-owned record identity changed; refusing to overwrite or delete it.')
        return obj

    def identifier(self, key):
        return uuid.uuid5(uuid.UUID(self.ledger['owner']), key)

    @contextmanager
    def locked(self):
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_try_advisory_lock(%s)', [467219063])
            if not cursor.fetchone()[0]:
                raise CommandError('Another demo setup/cleanup is already running.')
        try:
            yield
        finally:
            with connection.cursor() as cursor:
                cursor.execute('SELECT pg_advisory_unlock(%s)', [467219063])

    def preflight(self):
        self.guard()
        self.validate_profiles()
        from weather.models import AdministrativeArea
        areas = list(AdministrativeArea.objects.filter(pk__in=self.config['areas'], active=True, selectable=True, level__gt=0))
        if len(areas) != 4 or {area.country_code for area in areas} != {'ET', 'KE'}:
            raise CommandError('Supply four installed, selectable administrative IDs across Ethiopia and Kenya.')
        assets = json.loads(Path(self.config['image_manifest']).read_text(encoding='utf-8'))
        if (not 12 <= len(assets) <= 18 or len({a['key'] for a in assets}) != len(assets)
                or any(a['crop'] not in ('tomato','potato','maize') for a in assets)
                or any(not 4 <= sum(a['crop'] == crop for a in assets) <= 6 for crop in ('tomato','potato','maize'))
                or any(a['key'] not in {f"{a['crop']}-{i}" for i in range(1,7)} for a in assets)):
            raise CommandError('Supply four to six uniquely keyed source photographs per crop (12–18 total).')
        for asset in assets:
            if (not asset.get('license') or not asset.get('license_evidence') or not asset.get('source_url')
                    or hashlib.sha256(Path(asset['path']).read_bytes()).hexdigest() != asset['sha256']):
                raise CommandError('A photograph is missing verified provenance or its bytes changed.')
        return assets

    def client(self, user):
        if user.pk not in self.clients:
            account = next(row for row in [*self.config['accounts'], *([self.config['administrator']] if self.config.get('administrator') else [])]
                           if row['email'] == user.email)
            client = Client(HTTP_HOST='127.0.0.1')
            if not client.login(email=user.email, password=account['password']):
                raise CommandError('A demo account could not authenticate through the normal backend.')
            self.clients[user.pk] = client
        return self.clients[user.pk]

    def post(self, user, route, args, data):
        response = self.client(user).post(reverse(route, args=args), data)
        if response.status_code != 302:
            raise CommandError(f'Demo workflow {route} rejected the request (HTTP {response.status_code}).')

    def apply(self):
        assets = self.preflight()
        self.require_backup()
        with self.locked(), override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            try:
                self.accounts()
                self.reconcile_profiles()
                self.farms_and_crops()
                self.cases(assets)
                self.observations_and_consultations()
                self.complete_consultations()
                self.reconcile_content()
                self.write_message_translations()
                self.save_ledger()
                return self.summary()
            finally:
                for client in self.clients.values():
                    client.logout()
                self.clients.clear()

    def accounts(self):
        rows = [*self.config['accounts'], *([self.config['administrator']] if self.config.get('administrator') else [])]
        with transaction.atomic():
            for index, row in enumerate(rows):
                key = 'account-' + str(index)
                user = self.lookup(key)
                if user is None:
                    create = User.objects.create_superuser if index == 6 else User.objects.create_user
                    user = create(email=row['email'], password=row['password'], first_name='Demo',
                                  last_name=row['name'], preferred_language='en',
                                  **({} if index == 6 else {'role':row['role']}))
                    self.remember(key, user)
                elif not user.check_password(row['password']):
                    user.set_password(row['password'])
                    user.save(update_fields=['password'])
                if index in (3, 4, 5):
                    from expert_reviews.models import ExpertProfile
                    profile, _ = ExpertProfile.objects.get_or_create(user=user, defaults={
                        'specialization':row['specialization'], 'speaks_english':True,
                        'speaks_swahili':True, 'speaks_amharic':True, 'availability':'available',
                        'verification_status':'unverified', 'service_areas':'Demonstration farms in Ethiopia and Kenya',
                        'professional_description':'SCRIPTED UNIVERSITY DEMONSTRATION. Fictional profile; not a professionally verified agricultural advisor.'})
                    self.remember('profile-'+str(index), profile)

    def validate_profiles(self):
        from weather.models import AdministrativeArea
        if not self.config.get('profile_updates'):
            return []
        plans = []
        for row in self.config['accounts']:
            name = row.get('display_name', '').strip().split(maxsplit=1)
            area = AdministrativeArea.objects.filter(pk=row.get('profile_area_id'),active=True,selectable=True).first()
            if len(name) != 2 or not row.get('city') or not area or area.level == 0:
                raise CommandError('Supply a natural display name, city and installed detailed administrative ID for every demo profile.')
            chain = area.ancestors()
            if any(not node.active or node.country_code != area.country_code for node in chain):
                raise CommandError('Profile location has inactive or inconsistent source ancestry.')
            subcounty = None
            if area.country_code == 'KE':
                subcounty = AdministrativeArea.objects.filter(pk=row.get('administrative_subcounty_id'),active=True,division_name='Subcounty').first()
                county = next((node.pk for node in chain if node.level == 1), None)
                if (area.division_name != 'Ward' or not subcounty or subcounty.country_code != 'KE'
                        or next((node.pk for node in subcounty.ancestors() if node.level == 1), None) != county):
                    raise CommandError('Kenyan profiles need separately sourced ward and administrative subcounty IDs in the same county.')
            elif not any(node.division_name in ('Woreda','Special woreda') for node in chain):
                raise CommandError('Select a supported Ethiopian woreda or a descendant locality.')
            plans.append((row, name, area, chain, subcounty))
        return plans

    def apply_profiles(self):
        """Update only the six owned profiles, without touching any growing site."""
        self.guard()
        self.require_backup()
        self.validate_profiles()
        with self.locked(), override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            try:
                self.reconcile_profiles()
                return self.summary()
            finally:
                for client in self.clients.values():
                    client.logout()
                self.clients.clear()

    def reconcile_profiles(self):
        plans = self.validate_profiles()
        if not plans:
            return
        from django.contrib.auth.models import Group
        from expert_reviews.models import ExpertProfile
        actor = self.lookup('account-6')
        if not actor or not actor.is_active or not actor.is_staff or not actor.is_superuser or actor.role != 'administrator':
            raise CommandError('A seeder-owned, authorized demo administrator is required for simulated verification.')
        members = [self.lookup('account-'+str(index)) for index in range(7)]
        if any(user is None for user in members):
            raise CommandError('Profiles-only updates require all existing seeder-owned accounts.')
        with transaction.atomic():
            group, created = Group.objects.get_or_create(name=User.LOCAL_DEMO_GROUP)
            if group.permissions.exists() or group.user_set.exclude(pk__in=[user.pk for user in members]).exists():
                raise CommandError('The local demo marker contains unrelated users or permissions; refusing adoption.')
            for user in members:
                user.groups.add(group)
            self.remember('local-demo-group',group)
            geography = {}
            for index, (row, name, area, chain, subcounty) in enumerate(plans):
                user = members[index]
                values = {'first_name':name[0], 'last_name':name[1], 'country':area.country_code,
                          'country_name':chain[0].name, 'town':row['city'], 'admin_area':area,
                          'region':next(node.name for node in chain if node.level == 1),
                          'subcounty':'', 'ward':'', 'locality':''}
                if subcounty:
                    values.update(subcounty=subcounty.name,ward=area.name)
                else:
                    values['subcounty'] = next((node.name for node in chain if node.division_name == 'Subcity'),
                        next((node.name for node in chain if node.division_name in ('Zone','Special zone')), ''))
                    values['ward'] = next(node.name for node in reversed(chain) if node.division_name in ('Woreda','Special woreda'))
                    values['locality'] = next((node.name for node in reversed(chain) if node.division_name in ('Kebele','Locality')), '')
                for field, value in values.items():
                    setattr(user,field,value)
                # Does not call sync_profile_farm or any growing-location service.
                user.save(update_fields=list(values))
                if not user.check_password(row['password']):
                    user.set_password(row['password'])
                    user.save(update_fields=['password'])
                geography[str(user.pk)] = {'area_id':area.pk, 'source':area.source,
                    'administrative_subcounty_id':subcounty.pk if subcounty else None,
                    'subcounty_source':subcounty.source if subcounty else None,
                    'ancestry':[node.pk for node in chain]}
                if index < 3:
                    continue
                profile = self.lookup('profile-'+str(index))
                if profile is None or profile.user_id != user.pk:
                    raise CommandError('Expert profile is not owned by this seeder.')
                wanted = {'specialization':row['specialization'], 'availability':'available',
                    'professional_description':row['professional_description'],
                    'service_areas':row['service_areas'], 'verification_status':ExpertProfile.Verification.VERIFIED,
                    'speaks_english':True,'speaks_swahili':True,'speaks_amharic':True}
                if any(getattr(profile,field) != value for field,value in wanted.items()):
                    payload = {field:('on' if value is True else value) for field,value in wanted.items()}
                    payload.update(user=str(user.pk),_save='Save')
                    # The real ModelAdmin checks staff permissions and creates its
                    # normal administrator audit LogEntry. No self-verification API.
                    self.post(actor,'admin:expert_reviews_expertprofile_change',[profile.pk],payload)
                    profile.refresh_from_db()
                    if profile.verification_status != ExpertProfile.Verification.VERIFIED:
                        raise CommandError('The administrator workflow did not approve the simulated verified state.')
            self.ledger['profile_geography'] = geography
            self.ledger['simulated_verification'] = {'administrator_id':str(actor.pk),'group_id':group.pk,
                'notice':'Local demonstration; not independent professional credential verification.'}
            self.save_ledger()

    def farms_and_crops(self):
        from crops.models import Farm, Crop
        from crops.forms import FarmForm, CropForm
        owners = [0, 0, 1, 2]
        for index, owner in enumerate(owners):
            key = 'farm-'+str(index)
            if self.lookup(key):
                continue
            from weather.models import AdministrativeArea
            area = AdministrativeArea.objects.get(pk=self.config['areas'][index])
            farm = Farm(id=self.identifier(key), farmer=self.lookup('account-'+str(owner)))
            form = FarmForm({'name':f'DEMO Farm {chr(65+index)}', 'country':area.country_code, 'area_id':area.pk}, instance=farm)
            if not form.is_valid():
                raise CommandError('Farm registration rejected: '+form.errors.as_json())
            self.remember(key, form.save())
        # Give each fictional farmer a real registered primary region without
        # creating another farm or inventing precise coordinates. Preserve edits.
        for owner, farm_index in enumerate((0, 2, 3)):
            user = self.lookup('account-'+str(owner))
            if not user.country and not user.admin_area_id:
                farm = self.lookup('farm-'+str(farm_index))
                fields = ('country','country_name','region','subcounty','ward','locality','town','admin_area_id')
                for field in fields:
                    setattr(user, field, getattr(farm, field))
                user.farm_name = farm.name
                user.save(update_fields=[*fields, 'farm_name'])
        planting = timezone.localdate()-timedelta(days=45)
        for index, (farm_index, crop) in enumerate([(0,'tomato'),(0,'potato'),(1,'maize'),(2,'tomato'),(2,'maize'),(2,'maize'),(3,'potato'),(3,'maize')]):
            key = 'crop-'+str(index)
            if self.lookup(key):
                continue
            farm = self.lookup('farm-'+str(farm_index))
            instance = Crop(id=self.identifier(key), farmer=farm.farmer)
            form = CropForm({'name':f'DEMO {crop.title()} Plot {index+1}', 'species':crop,
                             'planting_date':planting.isoformat(), 'farm':str(farm.pk)}, instance=instance, farmer=farm.farmer)
            if not form.is_valid():
                raise CommandError('Crop registration rejected: '+form.errors.as_json())
            item = form.save(commit=False)
            item.notes = 'Scripted university demonstration crop; not a genuine field record.'
            item.save()
            self.remember(key, item)

    def cases(self, assets):
        from diagnoses.forms import DiagnosisUploadForm
        from diagnoses.models import DiagnosisCase
        from diagnoses.inference import predict, InferenceError, ModelUnavailableError
        from diagnoses.processing import claim_case, complete_case, fail_case
        arrangements = {'tomato':[(0,0),(0,None),(1,3),(1,None),(0,0),(1,None)],
                        'potato':[(0,1),(0,None),(2,6),(2,None),(0,1),(2,None)],
                        'maize':[(1,4),(1,None),(2,7),(2,None),(1,4),(2,None)]}
        for asset in assets:
            key = 'case-'+asset['key']
            case = self.lookup(key)
            if case is None:
                number = int(asset['key'].rsplit('-',1)[1])-1
                farmer_index, crop_index = arrangements[asset['crop']][number]
                farmer = self.lookup('account-'+str(farmer_index))
                data = {'symptoms':'Leaf photograph submitted for crop-health review. No additional field observations were reported.'}
                if crop_index is not None:
                    data['registered_crop'] = str(self.lookup('crop-'+str(crop_index)).pk)
                elif number == 1:
                    farm = self.lookup('farm-'+str([0,2,3][farmer_index]))
                    data.update(country=farm.country, area_id=farm.admin_area_id)
                path = Path(asset['path'])
                form = DiagnosisUploadForm(data, {'image':SimpleUploadedFile(path.name, path.read_bytes(), content_type='image/jpeg')},
                    farmer=farmer, crop_species=asset['crop'],
                    instance=DiagnosisCase(id=self.identifier(key), farmer=farmer, crop=asset['crop']))
                if not form.is_valid():
                    raise CommandError('Diagnosis upload rejected: '+form.errors.as_json())
                case = form.save()
                self.remember(key, case)
                self.ledger['media'].append(case.image.name)
                self.save_ledger()
            if case.status == DiagnosisCase.Status.PENDING:
                claim = claim_case(case.pk, case.farmer_id)
                if claim:
                    try:
                        result = predict(case.crop, case.image.path)
                    except (InferenceError, ModelUnavailableError) as exc:
                        fail_case(case.pk, case.farmer_id, claim, str(exc))
                    else:
                        complete_case(case.pk, case.farmer_id, claim, result)

    def observations_and_consultations(self):
        from diagnoses.forms import CaseFollowUpForm
        from diagnoses.followups import save_follow_up_observation
        from expert_reviews.models import ExpertReferral
        examples = [('tomato-2','improving',3),('maize-2','unchanged',None),('potato-3','worsening',4)]
        for asset_key, condition, expert_index in examples:
            case = self.lookup('case-'+asset_key)
            if case.status != 'completed':
                continue
            key = 'observation-'+asset_key
            if not self.lookup(key):
                form = CaseFollowUpForm({'request_token':str(self.identifier(key)), 'condition':condition,
                    'symptoms':f'SCRIPTED DEMO: farmer reports condition {condition}; this is not an actual field observation.',
                    'actions_taken':'SCRIPTED DEMO: recorded observations and avoided unverified chemical treatment.',
                    'observed_at':timezone.localtime().strftime('%Y-%m-%dT%H:%M')})
                if not form.is_valid():
                    raise CommandError('Follow-up rejected: '+form.errors.as_json())
                observation, _ = save_follow_up_observation(case, form.save(commit=False))
                self.remember(key, observation)
            key = 'referral-'+asset_key
            referral = self.lookup(key)
            if referral is None:
                self.post(case.farmer, 'request-review', [case.pk], {'recipient':'any' if expert_index is None else str(self.lookup('account-'+str(expert_index)).pk), 'consent':'on'})
                referral = case.expert_referrals.get()
                self.remember(key, referral)
            if expert_index is not None:
                for sender, tag, text in [(case.farmer,'farmer','SCRIPTED DEMO: Please review this teaching example and explain what further observations are needed.'),
                                          (referral.assigned_expert,'expert','SCRIPTED DEMO: Thank you. This is a fictional consultation. Record symptom distribution and obtain a real field assessment before treatment.')]:
                    message_key = 'message-'+asset_key+'-'+tag
                    if not self.lookup(message_key):
                        self.post(sender,'expert-send-message',[referral.pk],{'body':text})
                        self.remember(message_key,referral.messages.filter(sender=sender).latest('created_at'))
                if asset_key == 'potato-3' and referral.state == ExpertReferral.State.ASSIGNED:
                    self.post(referral.assigned_expert,'expert-submit-review',[referral.pk],{
                        'outcome':'inconclusive','findings':'SCRIPTED UNIVERSITY DEMONSTRATION, not a real professional review. The photograph alone cannot confirm the cause.',
                        'next_steps':'Demonstration recommendation: document symptom distribution and arrange a qualified field assessment before disease-specific treatment.'})
                    referral.refresh_from_db()
                    self.remember('review-'+asset_key,referral.review)

    def complete_consultations(self):
        """Append approved scripted examples through authorized application routes.

        Existing messages and reviews are immutable. The private ownership ledger
        records script provenance without putting demonstration labels in messages.
        """
        plans = self.config.get('consultation_examples', [])
        if not plans:
            return
        from expert_reviews.models import ExpertReferral
        expected = {'tomato-2':3, 'tomato-3':3, 'potato-3':4,
                    'potato-4':4, 'maize-2':5, 'maize-3':5}
        if {row['case']:row['expert'] for row in plans} != expected or len(plans) != 6:
            raise CommandError('Supply exactly six crop-matched consultation examples.')
        for row in plans:
            case = self.lookup('case-'+row['case'])
            expert = self.lookup('account-'+str(row['expert']))
            if not row.get('evidence') or not row.get('farmer') or not row.get('expert_reply'):
                raise CommandError('Consultation examples require recorded evidence and both messages.')
            key = 'referral-'+row['case']
            referral = self.lookup(key)
            if referral is None:
                self.post(case.farmer, 'request-review', [case.pk], {'recipient':str(expert.pk), 'consent':'on'})
                referral = case.expert_referrals.get()
                self.remember(key, referral)
            if referral.state == ExpertReferral.State.REQUESTED:
                administrator = self.lookup('account-6')
                if administrator is None:
                    raise CommandError('Normal administrator assignment requires a configured administrator.')
                self.post(administrator, 'admin:expert_reviews_expertreferral_change', [referral.pk],
                          {'assigned_expert':str(expert.pk), 'state':'assigned', '_save':'Save'})
                referral.refresh_from_db()
            if referral.assigned_expert_id != expert.pk or referral.state not in ('assigned', 'reviewed'):
                raise CommandError('Existing consultation is not authorized for this scripted exchange.')
            for tag, sender, body in [('farmer',case.farmer,row['farmer']), ('expert',expert,row['expert_reply'])]:
                message_key = 'polish-message-'+row['case']+'-'+tag
                if not self.lookup(message_key):
                    self.post(sender, 'expert-send-message', [referral.pk], {'body':body})
                    self.remember(message_key,referral.messages.filter(sender=sender).latest('created_at'))
                self.ledger.setdefault('scripted_conversations', {})[message_key] = {
                    'origin':'scripted university demonstration; not Gemini or a genuine field consultation',
                    'evidence':row['evidence'], 'record':self.ledger['records'][message_key]['pk']}
                self.save_ledger()
            if row.get('complete') and referral.state == ExpertReferral.State.ASSIGNED:
                self.post(expert,'expert-submit-review',[referral.pk], {
                    'outcome':'inconclusive', 'findings':row['findings'], 'next_steps':row['next_steps']})
                referral.refresh_from_db()
                self.remember('review-'+row['case'],referral.review)

    def reconcile_content(self):
        """Apply explicitly approved text corrections only to ledger-owned rows.

        Original text is retained privately. Predictions, dates, relationships,
        geographic evidence and historical generated advisories cannot be edited.
        """
        allowed = {'crops.Farm':{'name'}, 'crops.Crop':{'name','notes'},
                   'diagnoses.DiagnosisCase':{'symptoms'},
                   'diagnoses.CaseFollowUp':{'symptoms','notes','actions_taken'},
                   'expert_reviews.ExpertMessage':{'body'},
                   'expert_reviews.ExpertReview':{'findings','next_steps'},
                   'users.User':{'farm_name'}}
        changes = []
        recovered = []
        for key, fields in self.config.get('content_updates', {}).items():
            obj = self.lookup(key)
            if obj is None or not fields or not set(fields) <= allowed.get(obj._meta.label,set()):
                raise CommandError('Content correction is missing ownership or includes protected fields: '+key)
            if self.signature(obj) != self.ledger['records'][key]['signature']:
                recovered.append((key,obj))
            if any(not isinstance(value,str) for value in fields.values()):
                raise CommandError('Content corrections must contain text only.')
            for name,value in fields.items():
                obj._meta.get_field(name).clean(value,obj)
            if any(getattr(obj,name) != value for name,value in fields.items()):
                changes.append((key,obj,fields))
        originals = self.ledger.setdefault('content_corrections', {})
        # Persist the audit intent before the transaction, retaining previous text.
        for key,obj,fields in changes:
            originals.setdefault(key, {'original':{name:getattr(obj,name) for name in fields},
                                      'replacement':fields, 'origin':'approved local presentation correction'})
        self.save_ledger()
        with transaction.atomic():
            for key,obj,fields in changes:
                obj.__class__.objects.filter(pk=obj.pk).update(**fields)
        for key,obj,fields in changes:
            for name,value in fields.items():
                setattr(obj,name,value)
            self.remember(key,obj)
        for key,obj in recovered:
            self.remember(key,obj)

    def write_message_translations(self):
        """Export only hash-bound, ledger-owned messages; never edit canonical text."""
        translations = self.config.get('message_translations', {})
        if not translations:
            return
        rows = {}
        for key, texts in translations.items():
            message = self.lookup(key)
            if (message is None or message._meta.label != 'expert_reviews.ExpertMessage'
                    or set(texts) != {'en','sw','am'} or texts['en'] != message.body
                    or any(not isinstance(v,str) or not v.strip() for v in texts.values())):
                raise CommandError('Invalid owned message translation: '+key)
            rows[str(message.pk)] = {'sender_id':str(message.sender_id),
                'referral_id':str(message.referral_id),
                'canonical_sha256':hashlib.sha256(message.body.encode('utf-8')).hexdigest(),
                'translations':texts}
        owned_messages = {str(self.lookup(k).pk) for k,e in self.ledger['records'].items()
                          if e['model']=='expert_reviews.ExpertMessage' and self.lookup(k) is not None}
        if set(rows) != owned_messages:
            raise CommandError('Supply offline translations for every owned consultation message.')
        records={}
        permitted={'diagnoses.DiagnosisCase':{'symptoms'},'diagnoses.CaseFollowUp':{'symptoms','notes','actions_taken'},
                   'expert_reviews.ExpertReview':{'findings','next_steps'}}
        for key, fields in self.config.get('record_translations',{}).items():
            obj=self.lookup(key)
            if obj is None or not set(fields)<=permitted.get(obj._meta.label,set()):
                raise CommandError('Invalid owned narrative translation: '+key)
            entry={'identity':self.signature(obj),'fields':{}}
            for field,texts in fields.items():
                value=getattr(obj,field)
                if (set(texts)!={'en','sw','am'} or texts['en']!=value
                        or any(not isinstance(v,str) or not v.strip() for v in texts.values())):
                    raise CommandError('Invalid owned narrative translation: '+key)
                entry['fields'][field]={'canonical_sha256':hashlib.sha256(value.encode('utf-8')).hexdigest(),'translations':texts}
            records[obj._meta.label+':'+str(obj.pk)]=entry
        write_json(self.path.parent/'message-translations.json',{'owner':self.ledger['owner'],'messages':rows,'records':records})
        self.ledger['message_translation_keys'] = sorted(translations)
        self.save_ledger()

    def enqueue_advisories(self):
        from advisory.workflow import enqueue_for_case
        for key in ('tomato-2','potato-3','maize-2'):
            if key in self.ledger['jobs']:
                continue
            case = self.lookup('case-'+key)
            if case and case.status == 'completed':
                job = enqueue_for_case(case, case.farmer, 'en')
                self.ledger['jobs'][key] = str(job.pk)
                self.save_ledger()
        return self.summary()

    def summary(self):
        result = {'database':self.config['database'], 'owner':self.ledger['owner'], 'records':{}, 'predictions':[], 'advisories':[]}
        for key, entry in self.ledger['records'].items():
            obj = self.lookup(key)
            if obj:
                result['records'][key] = entry['pk']
                if key.startswith('case-'):
                    result['predictions'].append({'key':key,'id':str(obj.pk),'crop':obj.crop,'status':obj.status,
                        'label':obj.predicted_class,'confidence':obj.model_confidence,'image_sha256':obj.inference_image_sha256})
        from advisory.models import AdvisoryGenerationJob
        result['advisories'] = list(AdvisoryGenerationJob.objects.filter(pk__in=self.ledger['jobs'].values()).values('id','status','error_code','advisory_version_id'))
        result['advisories'] = [{k:str(v) if isinstance(v,uuid.UUID) else v for k,v in row.items()} for row in result['advisories']]
        return result

    def cleanup(self, confirm):
        if confirm != self.ledger['owner']:
            raise CommandError('Cleanup requires --confirm with the exact ownership token from the local ledger.')
        self.guard()
        self.require_backup()
        from crops.models import Farm, Crop
        from diagnoses.models import DiagnosisCase, CaseFollowUp
        from expert_reviews.models import ExpertReferral, ExpertMessage, ExpertReview
        from notifications.models import Notification
        from advisory.models import AdvisoryGenerationJob, AIChatMessage
        objects = [self.lookup(key) for key in self.ledger['records']]
        ids = lambda model: [obj.pk for obj in objects if isinstance(obj, model)]
        users, farms, crops, cases = ids(User), ids(Farm), ids(Crop), ids(DiagnosisCase)
        if (Farm.objects.filter(farmer_id__in=users).exclude(pk__in=farms).exists()
                or Crop.objects.filter(farmer_id__in=users).exclude(pk__in=crops).exists()
                or DiagnosisCase.objects.filter(farmer_id__in=users).exclude(pk__in=cases).exists()
                or CaseFollowUp.objects.filter(diagnosis_id__in=cases).exclude(pk__in=ids(CaseFollowUp)).exists()
                or ExpertReferral.objects.filter(diagnosis_id__in=cases).exclude(pk__in=ids(ExpertReferral)).exists()
                or ExpertMessage.objects.filter(referral_id__in=ids(ExpertReferral)).exclude(pk__in=ids(ExpertMessage)).exists()
                or ExpertReferral.objects.filter(assigned_expert_id__in=users).exclude(pk__in=ids(ExpertReferral)).exists()
                or AIChatMessage.objects.filter(session__farmer_id__in=users).exclude(pk__in=ids(AIChatMessage)).exists()
                or AdvisoryGenerationJob.objects.filter(diagnosis_id__in=cases,status='running').exists()):
            raise CommandError('Additional records or active work reference the demo accounts; cleanup refused for review.')
        photos = []
        for obj in objects:
            if isinstance(obj, DiagnosisCase) and obj.image:
                if obj.image.name not in self.ledger['media']:
                    raise CommandError('Image reference changed; cleanup refused.')
                photos.append((obj.image.storage,obj.image.name))
        with self.locked(), transaction.atomic():
            # PROTECT foreign keys require this explicit order. No broad flush.
            ExpertMessage.objects.filter(pk__in=ids(ExpertMessage)).delete()
            ExpertReview.objects.filter(pk__in=ids(ExpertReview)).delete()
            ExpertReferral.objects.filter(pk__in=ids(ExpertReferral)).delete()
            CaseFollowUp.objects.filter(pk__in=ids(CaseFollowUp)).delete()
            Notification.objects.filter(metadata__diagnosis_id__in=[str(pk) for pk in cases]).delete()
            DiagnosisCase.objects.filter(pk__in=cases).delete()
            Crop.objects.filter(pk__in=crops).delete()
            Farm.objects.filter(pk__in=farms).delete()
            User.objects.filter(pk__in=users).delete()
            for storage, name in photos:
                transaction.on_commit(lambda storage=storage,name=name: storage.delete(name))
        self.ledger['records'] = {}
        self.ledger['jobs'] = {}
        self.ledger['media'] = []
        self.ledger.pop('message_translation_keys',None)
        catalogue = self.path.parent/'message-translations.json'
        if catalogue.exists():
            data = json.loads(catalogue.read_text(encoding='utf-8'))
            if data.get('owner') == self.ledger['owner']:
                write_json(catalogue,{'owner':self.ledger['owner'],'messages':{},'records':{}})
        self.save_ledger()
