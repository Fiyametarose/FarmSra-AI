# FarmSra AI

**An integrated crop-health decision-support prototype for East African farmers.**

FarmSra AI is a university software-engineering project that brings crop-leaf image classification, evidence-linked agricultural guidance, local weather context, case history, multilingual assistance, and farmer-initiated expert consultation into a single web application. Its initial scope is **tomato, potato, and maize**, with **English, Swahili, and Amharic** interfaces.

> [!IMPORTANT]
> **Academic prototype — not a field diagnostic or professional agronomy service.** Image predictions are tentative, model confidence does not measure disease severity, and the educational-prototype knowledge base has not received professional agronomist sign-off or certified translation. Do not use its output as the sole basis for pesticide or other high-risk decisions.

## What the application does

| Area | Implemented workflow |
| --- | --- |
| Crop-health assessment | Farmer selects a crop species and submits a required leaf photograph. Registered-crop association, growing location and additional symptoms are optional; the corresponding local MobileNetV2 model returns a class prediction and confidence. |
| Automatic advisory | A durable background worker retrieves eligible agricultural evidence, builds available case context, and processes a structured advisory request. The interface displays progress and preserves generated advisory versions. |
| Agricultural knowledge | A searchable guidance library and Chroma-backed retrieval use separately governed knowledge collections with source attribution. |
| AI assistant | A floating, case-aware chatbot supports crop questions, follow-up conversations, citations, and persistent history; external Gemini generation is optional, with labelled evidence-excerpt fallback when it cannot generate a valid answer. |
| Weather | Open-Meteo current observations and forecasts use the saved growing location. Case pages offer cached current conditions, explicit refresh and preserved observation history. |
| Case follow-up | Farmers can record crop condition, symptoms, optional photographs and actions attempted, explicitly request reassessment, and review preserved assessment history. |
| Expert consultation | A farmer selects an expert (or requests any available expert), explicitly consents to case sharing, exchanges messages, receives a review, and can revoke access. No referral is triggered automatically. |
| Accounts and language | Email-based authentication, separate farmer/expert/administrator permissions, and Django gettext interface catalogs for English, Swahili, and Amharic. |

### End-to-end workflow

```mermaid
flowchart TD
    Farmer[Farmer submits crop image and symptoms] --> Django[Django application]
    Django --> Model[Crop-specific MobileNetV2 inference]
    Model --> Case[Prediction, confidence and saved case]
    Case --> Queue[Advisory job in PostgreSQL]
    Queue --> Worker[Background advisory worker]
    Worker --> Evidence[Governed retrieval in Chroma]
    Worker --> Weather[Available weather and case context]
    Evidence --> Generation[Optional Gemini advisory generation]
    Weather --> Generation
    Generation --> Advisory[Saved advisory and citations]
    Case --> Followup[Follow-ups and reassessment]
    Case --> Consent[Farmer-authorized expert consultation]
    Consent --> Expert[Assigned expert review and messaging]
```

The system is a **Django 5.2 modular monolith** using Django templates, CSS and JavaScript, PostgreSQL, TensorFlow/Keras, Chroma, and optional external services. Image inference runs locally; Gemini, if configured, is used for language generation rather than image classification.

## Model coverage

Three previously trained **MobileNetV2-based Keras classifiers** are integrated. They accept **224 × 224 RGB images**, with preprocessing defined by the saved models. The trained weights are supplied separately from this repository.

| Crop | Output classes | Accuracy reported in model export metadata |
| --- | ---: | ---: |
| Tomato | 10 | 93.59% |
| Potato | 3 | 98.15% |
| Maize | 4 | 96.35% |

These are **metadata-reported held-out accuracies**, not independently reproduced field-performance measurements. Class indices must retain the exact order from each crop's `*_classes.json` file. The tomato model also outputs **two-spotted spider mites**, which is identified as a pest result outside the disease-focused advisory scope. Low-confidence and healthy outputs receive conservative handling.

The configurable provisional presentation threshold is **50%**. It is not an empirically calibrated disease-confirmation boundary and does not prevent evidence-grounded advisory generation. Stored probabilities, model outputs and historical advisory versions retain their original values. Simple chatbot questions about the selected case use authorized PostgreSQL records without requiring Gemini; agricultural knowledge questions retain the existing RAG/generation workflow.

See [`docs/reference/MODEL_INTEGRATION.md`](docs/reference/MODEL_INTEGRATION.md) for the artifact contract, preprocessing, class counts, and validation caveats.

## Getting started (Windows / PowerShell)

### Prerequisites

- **Python 3.13** and `pip`
- **PostgreSQL** (via Docker Compose or a locally installed server)
- Sufficient storage and RAM for TensorFlow, Chroma, and the three Keras model files
- **Git**; **Docker Desktop** is optional if you already have PostgreSQL
- Network access for installing dependencies and for optional Gemini/Open-Meteo calls; first-time embedding-model setup may also require a download

### 1. Clone and install

```powershell
git clone https://github.com/Fiyametarose/FarmSra-AI.git
cd FarmSra-AI
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder `POSTGRES_PASSWORD` and `DJANGO_SECRET_KEY` values. Do not commit the file. If PowerShell refuses to activate the virtual environment, use `.\.venv\Scripts\python.exe` in place of `python` for the remaining commands.

### 2. Start PostgreSQL

The included `compose.yaml` starts PostgreSQL on **`127.0.0.1:5433`**:

```powershell
docker compose up -d db
```

The Compose database and user are both `farmsra`; its password is read from `.env`. If using an existing PostgreSQL installation instead, create the database and user and set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` accordingly (often port `5432`).

### 3. Install the trained model weights

Obtain the **separately distributed, trusted** model bundle and place the three `.keras` files at these paths:

```text
model_artifacts/
├── tomato/tomato_mobilenetv2_final.keras
├── potato/potato_mobilenetv2_final.keras
└── maize/maize_mobilenetv2_final.keras
```

The matching `*_classes.json` and `*_model_metadata.json` files are **already tracked** in this repository. Preserve their contents and exact class order. The project intentionally does **not** commit `.keras` weights, training datasets, or intermediate checkpoints. Use only model files from a trusted source.

There is currently no published model-bundle download URL in this repository. Obtain the matching exports from the project maintainer through an authorized distribution channel; a source-only checkout cannot perform image inference until they are supplied. Confirm the bundle's provenance, class ordering and redistribution rights before sharing it. Do not upload local weights or duplicate checkpoints as part of the source commit.

### 4. Initialize the database and educational knowledge

```powershell
python manage.py migrate
python manage.py import_knowledge_archive --archive knowledge_assets/farmsra_rag_v6 --dry-run
python manage.py import_knowledge_archive --archive knowledge_assets/farmsra_rag_v6 --index
python manage.py import_demo_guides --dry-run
python manage.py import_demo_guides --index
```

The base directory contains **69 Markdown documents** (23 topics × 3 languages) and **8 supporting metadata files**. The additional source-linked guides and their manifests live in `knowledge_assets/expanded_guides/`. Include that directory and the `import_demo_guides` command when committing the current implementation. These commands import into PostgreSQL and build the separate educational-prototype Chroma collection; repeat imports are designed to be idempotent.

For the **local university demonstration**, enable educational-prototype retrieval by adding or changing the following in `.env`:

```dotenv
RAG_EDUCATIONAL_PROTOTYPE_MODE=true
```

This is **off by default**. The imported documents remain unverified, inactive, and non-expert-reviewed under the `educational_prototype` approval scope; enabling this mode does **not** mark them professionally approved. Prototype citations and warnings remain visible in the application.

**Original knowledge sources are retained separately.** The 13 original Markdown files in `advisory/sources/` have a governed registration and approval workflow:

```powershell
python manage.py import_legacy_knowledge
python manage.py ingest_knowledge
```

`import_legacy_knowledge` registers those sources as **inactive, unverified drafts**. `ingest_knowledge` **only indexes existing database versions** that are active, verified, expert-reviewed, and approved; it does not automatically approve or import raw Markdown into the production collection. The two collections may coexist without treating prototype evidence as production-approved material.

### 5. Create accounts

```powershell
python manage.py createsuperuser
```

The superuser receives the administrator role. Use `/admin/` to create expert users, assign their **Expert** role, and complete their specialization, supported languages, availability, and service areas. Public registration is **farmer-only**. Farmer and expert accounts have separate dashboards and case-access permissions.

### 6. Start the application and advisory worker

Open **two PowerShell terminals** in the project directory and activate the same virtual environment.

**Terminal A — web server:**

```powershell
python manage.py runserver 127.0.0.1:9000
```

Open **http://127.0.0.1:9000/**. Port `9000` is a local example, not a project requirement; select another unreserved port if necessary. Set `APP_BASE_URL=http://127.0.0.1:9000` in `.env` when using this port for notification links.

**Terminal B — background worker:**

```powershell
python manage.py run_advisory_worker
```

The worker uses PostgreSQL to claim queued advisory jobs and **does not open an HTTP port**. A quiet terminal can be normal while there are no jobs. To process at most one job and exit, use `python manage.py run_advisory_worker --once`.

When the selected Python 3.13 installation has the dependencies installed, the Windows launcher equivalents are `py -3.13 manage.py runserver 9000` and `py -3.13 manage.py run_advisory_worker`. With an activated virtual environment, prefer the `python` commands above so both processes use that environment.

### Optional Gemini generation and external services

Set `GEMINI_API_KEY` in your local `.env` to enable Gemini-backed response generation. Set `GEMINI_ADVISORY_MODEL` to a model available to **your API key and API version**; model availability and quotas can change. The assistant can return clearly identified evidence excerpts when generation fails, but these excerpts are **not** successful live Gemini-generated answers. Case advisories may show an unavailable/retry state when evidence or generation is insufficient.

Chat generation uses bounded retries (`GEMINI_MAX_ATTEMPTS`, default 2, maximum 3) with exponential backoff for transient failures. Advisory generation uses the pinned `google-genai` SDK. In version 0.3.x its synchronous API-key transport does not enforce the `http_options` timeout supplied by this application; do not assume a strict advisory network deadline. Updating or replacing that transport requires a separately verified compatibility change. HTTP 503 indicates a provider-side unavailable response; do not treat it as a successful generation or retry indefinitely.

Weather uses **Open-Meteo**; it depends on network access and unambiguous locations. In-app notifications work without SMTP. Email delivery needs a configured email backend and SMTP settings; otherwise the default backend does not send real email.

## Key configuration

| Variable | Purpose | Default or example |
| --- | --- | --- |
| `POSTGRES_PASSWORD` | PostgreSQL password; required by Compose | Set locally in `.env` |
| `POSTGRES_DB`, `POSTGRES_USER` | Database and user | `farmsra` / `farmsra` |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Database connection | `127.0.0.1` / `5433` |
| `DJANGO_SECRET_KEY` | Django signing secret | Set a long, unique local secret |
| `DJANGO_DEBUG` | Django development mode | `true` in `.env.example` |
| `RAG_EDUCATIONAL_PROTOTYPE_MODE` | Allow retrieval of prototype documents | `false` unless enabled |
| `GEMINI_API_KEY` | Optional Google Gemini access | Unset |
| `GEMINI_ADVISORY_MODEL` | Gemini model identifier | Set to an accessible model |
| `GEMINI_CHAT_TIMEOUT` | Chat answer request timeout | Configurable in `advisory/chat.py` |
| `APP_BASE_URL` | Links in notifications | `http://127.0.0.1:8000` unless overridden |
| `DJANGO_ALLOWED_HOSTS` | Allowed web hostnames | `127.0.0.1,localhost` |
| `WEATHER_CACHE_SECONDS` | Current-weather provider cache duration | `600` |
| `WEATHER_REFRESH_MIN_SECONDS` | Minimum interval for forced refresh | `60` |
| `WEATHER_STALE_AFTER_MINUTES` | Maximum accepted age of a current observation | `60` |

Never commit API keys, passwords, `.env`, `.django-secret`, user uploads, generated embeddings, or local database contents.

## Structured farm locations

After migrations, load the sourced country/administrative catalog and preserve legacy profiles as farms:

```powershell
python manage.py import_geography --countries ET KE UG --max-level 4
python manage.py import_ocha_geography --countries ET KE --kenya-wards
python manage.py bootstrap_farms
```

The importer uses GeoNames country identifiers and geoBoundaries administrative IDs, geometries, source years and licenses. It can load additional ISO country codes with the same command. Coverage and vintages differ by country; ambiguous parentage and unavailable levels are omitted. Existing IDs and registration records are retained. Farm creation/editing uses searchable dependent selectors and permits the most specific available administrative selection without a map or coordinates. Imported boundaries are reference data, not a guarantee of current administrative coverage.

Account signup collects personal details and language. Use **My Farms** for farm names and geographic selections. Crop registration contains crop name, species, planting date and the owned farm selector; a sole active farm is preselected. Existing explicit crop sites are copied exactly into farm records by migration 0006, without geocoding or guessing. Removing a farm or crop requires confirmation and archives it while retaining diagnosis history; reassign crops before archiving a farm if they should remain active. Old manual addresses remain available for guided correction. Weather uses saved farm coordinates or clearly identified verified administrative reference points; it never fabricates exact farm coordinates. Weather caching includes coordinates, provider parameters and the current time window; equal genuine weather values are never artificially changed.

OCHA COD-AB provides reviewed P-code hierarchies for Ethiopia (2025) and Kenya (2019 boundaries reviewed in 2025). The optional Kenya ward supplement accepts only geographically consistent geoBoundaries records. Historical geographic IDs remain stored for existing registrations. See [farm registration cleanup verification](docs/reports/FARM_REGISTRATION_CLEANUP.md) for coverage and limitations. Additional country hierarchies can be configured with `FARM_ADMIN_HIERARCHIES`; only imported source options appear. The import commands never fabricate missing levels.

Reproducing the separately reviewed nationwide supplement also requires the official source downloads and generated manifest described in [maintenance tools](scripts/maintenance/README.md). These downloads, the generated manifest, and the installed PostgreSQL geography are not Git assets. The basic imports above alone do not reproduce every locally installed electoral, administrative, or Addis Ababa supplement. Source availability and vintages remain explicit limitations.

Download geographic sources from the authoritative URLs documented by the preparation script and coverage report. Keep raw archives/PDFs and generated manifests in ignored `.artifacts/geography/`; check each source's current licence and attribution terms before any redistribution. Importing locally does not establish permission to publish the source files. The OCHA importer checks the expected licence and refuses a changed licence. Neither a runtime PostgreSQL dump nor a Chroma directory is required in Git: apply migrations, import permitted source records and rebuild the knowledge index using the commands above.

Registered-farm creation and optional standalone diagnosis locations use searchable administrative selectors and permit the most specific verified level available; neither requires a map or coordinates. Administrative weather locations are approximate. The optional profile-location picker retains its map and confirmed-coordinate controls. Its map uses a normal browser origin referrer and provider caching. `FARM_MAP_TILE_URL`, `FARM_MAP_ATTRIBUTION` and `FARM_MAP_MAX_ZOOM` allow an authorized alternative provider with a public browser token. No access-control bypass, identity rotation, tile proxy or prefetch is implemented. Failed tile layers stop requesting tiles. Device position is never silently substituted for a registered growing location.

The inference loader supports the existing final model in either the crop artifact directory or its `models/` subdirectory, with labels and metadata in the crop directory. It does not substitute a different checkpoint. New completed diagnoses record a hash of the exact image bytes used in inference.

See [location registration verification](docs/reports/LOCATION_REGISTRATION_VERIFICATION.md) for actual dataset coverage, live place/weather checks and image replay limitations.

## Run checks and tests

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python -B scripts/testing/run_regression.py --fast-passwords --database test_farmsra_regression --output .artifacts/tests/regression
python -m pip check
```

The regression runner uses a separate test database and temporary media storage; the test run needs PostgreSQL credentials with test-database creation permissions. `--fast-passwords` affects only the isolated test process. The full suite may be resource-intensive because it includes model and RAG integration scenarios. Targeted tests can be run by app, for example:

```powershell
python -B scripts/testing/run_regression.py advisory.tests.test_chat advisory.tests.test_global_chat --fast-passwords
python -B scripts/testing/run_regression.py expert_reviews diagnoses.tests.test_followups --fast-passwords
python -B scripts/testing/run_regression.py advisory.tests.test_prototype --fast-passwords
```

Reusable browser QA scripts are included in [`scripts/browser/`](scripts/browser/README.md). They use Chrome's DevTools Protocol and the optional `websocket-client` package; install that package separately for browser QA. For example, `python -B scripts/browser/check_localization_ui.py` runs against a disposable test database and temporary media. Review each script's prerequisites: some other scripts require an explicitly configured local demonstration. Generated screenshots, profiles and test reports stay in ignored `.artifacts/`. These checks do not establish field accuracy or exhaustive browser compatibility.

After changing gettext `.po` files, rebuild the translation catalogs using:

```powershell
python -c "from pathlib import Path; import polib; [polib.pofile(str(p)).save_as_mofile(str(p.with_suffix('.mo'))) for p in Path('locale').glob('*/LC_MESSAGES/django.po')]"
```

## Demonstration walkthrough

1. **Farmer:** Register or sign in, add a crop and location, and open **Diagnose Crop**.
2. **Diagnosis:** Upload a real tomato, potato, or maize leaf photograph; review the **tentative** prediction and confidence.
3. **Advisory:** Open the case to observe background processing and the available evidence-linked guidance or clear retry/unavailable status.
4. **Assistant:** Open the floating chatbot, ask a crop question, and review its citations and prototype notices. Demonstrate case-specific conversation and history.
5. **Case management:** Add a follow-up observation or photograph, explicitly request reassessment, and show the preserved assessment history.
6. **Expert:** Initiate a consultation with explicit consent; demonstrate the assigned expert's review, two-way messages, and farmer revocation of access.
7. **Languages:** Switch between English, Swahili, and Amharic; describe any known limitations in dynamic content or external translation/generation.

For a predictable demo, use a **pre-tested specimen whose displayed photograph matches the actual inference run**, and preserve a completed case in case an external service becomes unavailable.

Optional owned demonstration provisioning, private configuration, offline display translations and cleanup safeguards are documented in [`docs/DEMONSTRATION_SETUP.md`](docs/DEMONSTRATION_SETUP.md). It requires explicit invocation and a verified backup; no accounts, credentials, images or translation sidecars are provisioned automatically by a fresh checkout.

## Repository structure

```text
advisory/          # RAG retrieval, knowledge governance, chat, advisory jobs and actions
diagnoses/         # Upload, image inference, case history, follow-ups, reassessment
crops/             # Farmer-owned farms and their crop registrations
expert_reviews/    # Expert profiles, consent, assignment, messaging and reviews
weather/           # Geocoding, current conditions and case weather snapshots
notifications/     # In-app events and optional email delivery
users/             # Authentication, farmer profile, language and settings
config/            # Django settings and URL routing
knowledge_assets/  # Tracked educational-prototype RAG documents and metadata
model_artifacts/   # Tracked model metadata/labels; separate .keras weights
locale/            # Swahili/Amharic gettext catalogs; English uses source messages
static/            # CSS, JavaScript and visual assets
scripts/           # Explicit maintenance, browser QA and regression tools
.artifacts/        # Ignored generated evidence, reports and reference downloads
docs/reports/      # Historical implementation and verification reports
docs/reference/    # Integration and design reference notes
```

## Prototype boundaries

- **Diagnostic validity:** The classifiers were evaluated on controlled held-out data according to their export metadata; field performance, calibration, disease severity, and treatment effectiveness have not been independently established.
- **Knowledge quality:** The multilingual educational collection is source-linked but not professionally approved or certified as translated. Governed production retrieval remains separate.
- **AI availability:** Gemini requests can fail or be rejected by evidence-grounding and chemical-safety checks. The chatbot may display source excerpts in their original English instead of a generated answer; case advisories can require retry.
- **Weather:** Geocoding refuses ambiguous matches rather than choosing coordinates arbitrarily. Weather availability, freshness, and saved snapshots depend on successful location resolution and provider access.
- **Expert identity:** Expert accounts and profiles are administrator-managed; the university prototype does not independently certify professional credentials.
- **Deployment:** The supplied setup is for local academic demonstration, not hardened production hosting, offline field operation, or autonomous agricultural treatment decisions.

## Project status and distribution

**Status:** University prototype with implemented and locally tested core workflows. It is not a production agricultural service.

This repository provides the web application, tracked model labels/metadata, and educational-prototype source documents. **Trained `.keras` weights and local runtime data must be supplied separately.**

Repository maintenance and verified cleanup results: [organization review](docs/REPOSITORY_ORGANIZATION.md).
