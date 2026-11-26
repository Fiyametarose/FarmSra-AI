# Local demonstration records

`seed_demo` is an explicit management command. It does not run during startup or
migrations and never contains account credentials or downloaded photos in source.
It uses the existing local database, forms, authentication, inference, consent,
messaging and review workflows. It changes neither password validators nor models.

## Prerequisites

Use only a confirmed local development checkout with DEBUG enabled and a loopback
PostgreSQL connection. First create a custom-format database backup, restore it
successfully into a disposable database, and verify a media archive. Keep the dump,
archive, verification JSON, local config, source-image manifest, access reference
and ownership ledger under ignored `.artifacts/demo/`, with restricted local access.
Never publish backups, weak demonstration credentials or generated records.

The ignored `config.json` supplies `local_demo_approved`, the exact `database`,
`port` and absolute `checkout`, `backup_verification`, `image_manifest`, four
installed ET/KE administrative IDs under `areas`, and six `accounts` (three farmer
roles followed by three expert roles). Each account specifies `email`, `password`
and fictional `name`; experts additionally supply `specialization`. An optional
`administrator` specifies a separate email, strong password and fictional name.
No password defaults exist in source. Administrator passwords are validated.

The backup verification file records `database`, `dump`, `dump_sha256`,
`restore_verified`, `media_archive` and `media_archive_verified`. The command
requires matching local database identity and backup hashes before applying.

The image manifest contains exactly four photographs per supported crop. Each
entry records `key` (crop plus ordinal), `crop`, `path`, `sha256`, `source_url`,
`license`, `license_evidence` and preferably original label, revision, attribution
and modification statement. Source images remain unchanged; the normal upload
form validates and copies them to private case storage. PlantVillage's author
[dataset card](https://huggingface.co/datasets/mohanty/PlantVillage) declares
CC BY-SA 3.0; preserve attribution and licence terms with any redistributed copy.
The demonstration is not a model evaluation or proof of field accuracy.

## Preview, apply and inspect

```powershell
python -B manage.py seed_demo --dry-run
python -B manage.py seed_demo --apply
python -B manage.py seed_demo --apply --advisories
```

The default is non-mutating. Apply requires explicit local approval in the ignored
configuration and a verified backup. Reruns use the ownership ledger, preserve
saved predictions and skip completed inference. Only previously owned account
passwords may be reconciled. An existing unrelated matching email aborts setup.
Concurrent seeder runs are rejected by a PostgreSQL advisory lock.

`--advisories` enqueues at most three representative jobs once, using the real RAG
and advisory worker. It does not invent output or automatically retry failed jobs.
Inspect actual job states in the application or ignored `results.json`. Weather
is optional and uses existing administrative references with approximate precision.
Initially, expert profiles are unverified and explicitly fictional. Consultation states
are created by actual consent, messaging and review endpoints; no fake verified
status is assigned. Outgoing emails are suppressed inside the command only;
normal in-app notifications are preserved.

Open http://127.0.0.1:9000/ and use the private `LOCAL_ACCESS.txt` reference. Admin
uses the existing `/admin/` interface. The optional browser utility is explicit:

```powershell
python -B scripts/browser/check_demo_setup.py
```

It logs in through real browser forms, checks English/Swahili/Amharic pages and
ownership boundaries, and saves one clearly labelled expert reply. It requires
Chrome and optional websocket-client. Only seeded records are used; screenshots
and a separate temporary Chrome profile are kept out of Git. Automated regression
tests use disposable PostgreSQL/media with mocked model/backup fixtures.

## Safe removal

Keep the ownership ledger and take a fresh recoverable backup before removal.

```powershell
python -B manage.py seed_demo --cleanup --dry-run
python -B manage.py seed_demo --cleanup --apply --confirm OWNER_TOKEN
```

`OWNER_TOKEN` must exactly match the private ledger. Cleanup checks record identity,
refuses additional manually created records or active advisory work, and removes
only tracked demo roots, their derived records and their recorded image copies.
It does not delete source photos or backups. Changed image references abort cleanup.
Storage copies are removed only after database commit. Genuine accounts are never
selected by email patterns for deletion, and no database flush is performed.

If the ownership ledger is missing or a collision is detected, stop and review it;
do not adopt accounts merely because their email or name looks like a demo account.

## Approved profile and verification scenarios

An ignored configuration with `profile_updates: true` may supply each account's
`display_name`, `city`, and `profile_area_id`. Kenyan profiles additionally specify
a separately verified `administrative_subcounty_id`; electoral ward ancestry is
not relabelled as an administrative subcounty. Expert rows supply natural
`professional_description` and `service_areas` values based on their assigned
specializations. No degrees, licences or experience are inferred.

```powershell
python -B manage.py seed_demo --profiles-only --dry-run
python -B manage.py seed_demo --profiles-only --apply
```

This mode requires existing owned accounts and the owned, securely passworded demo
administrator. It updates only user/profile fields; it does not move farms or crops,
rewrite diagnosis snapshots/weather, run inference, or queue/regenerate advisories.
Ordinary seeder reruns also retain these approved configured profiles.

The permissionless `FarmSra local demonstration accounts` group is the persistent
internal marker. Only administrator-controlled provisioning adds it. Expert
verification is changed by the existing ModelAdmin workflow with its normal audit
LogEntry. Labels normally qualify the verified state as simulated. For a private
local presentation only, explicitly set `LOCAL_DEMO_PRESENTATION=true`: the clean
translated Verified badge requires DEBUG, exclusively loopback ALLOWED_HOSTS and a
loopback APP_BASE_URL. Public configurations retain the qualification. The admin
always shows the readonly simulation scope. Marked accounts cannot authenticate
or reuse sessions with DEBUG disabled.
This does not establish professional credential verification. Do not distribute
the demo database or local passwords as a public deployment.

An optional private `consultation_examples` list contains six crop-matched scripts
(`case`, `expert` account index, `farmer`, `expert_reply`, `evidence`, `complete`,
`findings`, `next_steps`). It extends the three original consultations to two per
expert through the existing consent, administrator assignment, message and review
routes. Existing messages and reviews are never rewritten. The ownership ledger
records the scripted origin and retrieved evidence separately from the natural
conversation text; these are not Gemini outputs or genuine professional reviews.
Reruns reuse recorded messages, referrals and reviews. No new inference or advisory
request is made for completed cases unless explicitly requested separately.

Run `scripts/browser/check_demo_profiles.py --polish` against the local running
server to check six logins, twelve authorized history photographs, farm/crop lists,
six consultations, permission denials, three languages and the administrator scope.
Its private screenshots/results remain excluded under `.artifacts/demo/`.

## Owned presentation corrections and additional photographs

The source manifest accepts four to six uniquely keyed photographs for each of
tomato, potato and maize (12–18 total). Keys retain the `<species>-<number>` format.
Every missing case still passes through the normal upload form, claim, MobileNetV2
prediction and completion service. All completed predictions are reused on rerun;
source labels never replace actual model outputs. Keep source URLs, licence
evidence, original filenames, revision identifiers and SHA-256 hashes privately.
A deliberately selected demonstration distribution is not model-accuracy evidence.

Optional `content_updates` maps owned ledger keys to approved text fields. It can
rename farms/plots and replace visible scripted descriptions, consultation text
and follow-up notes. Original text and correction provenance remain in the private
ownership ledger. Prediction fields, IDs, ownership, geographic evidence, dates,
weather and generated advisory versions cannot be edited through this interface.
All text changes validate before a single atomic database update. Interrupted
approved renames can recover their identity signatures; arbitrary edits still
fail the ownership guard. Atomic ledger replacement uses bounded retries for
temporary Windows file locks, retaining the original file on permanent failure.

## Offline consultation translations

For the explicitly enabled loopback presentation, set
`LOCAL_DEMO_TRANSLATIONS_FILE=.artifacts/demo/message-translations.json` in the
ignored local environment. Supply `message_translations` in the private seeder
config, keyed by owned message ledger key, with exact canonical `en` and faithful
`sw`/`am` text for all owned messages. The explicit seeder exports a hash-bound
sidecar; no schema change or Gemini request is needed. It validates the sender,
referral and canonical-body hash before display. Missing files, stale hashes and
public/production configurations retain original text. Templates identify display
translations. Genuine messages are never translated or rewritten automatically.
Cleanup clears only this owner's translation export and refuses unowned chat
questions before deleting demonstration accounts.

`record_translations` optionally uses the same owned ledger keys to provide
`en`/`sw`/`am` display versions of case symptoms, follow-up symptoms/notes/actions,
and expert-review findings/next steps. English must match the canonical field.
The sidecar binds each field to its hash and record identity; templates and saved
chat facts identify translated display text. Names, coordinates, predictions,
dates and history are never rewritten. Unknown or edited genuine content falls
back to the original. This is offline presentation data, not automatic translation
of arbitrary user content or an evaluated linguistic guarantee.

`check_demo_profiles.py --polish --presentation-audit --consultation-chat` runs
Hana's six English saved-fact questions in the Amharic interface, then repeats
them for a different selected diagnosis on mobile. It appends at most twelve
questions through the real UI, records the verification-origin message IDs, and
reuses them on rerun. Existing chat history and rate limits remain unchanged.
These are deterministic PostgreSQL facts, not Gemini-generated answers.

Use `scripts/browser/check_demo_profiles.py --polish --presentation-audit --output
PRIVATE_DIRECTORY` to verify natural visible content, images, actual confidence
values and owned record pages. It keeps administrator simulation notices visible
and does not automatically request new advisories for additional diagnoses.
