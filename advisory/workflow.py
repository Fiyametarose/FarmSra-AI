import hashlib
import json
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils.translation import gettext as _, override
from django.db import models
from django.db.models import Max
from django.utils import timezone

from users.models import normalize_language

from .context import build_case_context, retrieval_query_texts
from .models import AdvisoryGenerationJob, AdvisoryResult, AdvisoryVersion
from .uncertainty import POLICY, uncertain_context, uncertain_queries, obsolete_fallback
from .services import (
    SECTION_LABELS,
    format_advisory,
    generate_advisory_payload,
    retrieve_evidence,
)


SAFE_SECTIONS = {
    "en": {
        "healthy": {
            "diagnosis_summary": "The model found a healthy-crop visual match. This is a tentative image assessment, not a field diagnosis.",
            "monitoring": "Continue routine monitoring and record any new symptoms with clear photographs.",
            "expert_consultation": "Consult an agricultural expert if symptoms develop or the crop declines.",
        },
        "uncertain": {
            "diagnosis_summary": "The model prediction is uncertain because its confidence is below the advisory threshold.",
            "symptoms_to_inspect": "Inspect the whole plant and record where symptoms began and how they change.",
            "immediate_actions": "Do not begin disease-specific treatment from this prediction alone.",
            "expert_consultation": "Ask an agricultural expert to verify the crop condition.",
        },
        "spider_mite": {
            "diagnosis_summary": "The model returned the two-spotted spider-mite class, which is outside this disease advisory scope.",
            "symptoms_to_inspect": "Check leaf undersides for mites, fine webbing and stippled discoloration.",
            "immediate_actions": "Do not use disease-treatment advice for this result.",
            "expert_consultation": "Seek pest-specific advice from an agricultural expert.",
        },
    },
    "sw": {
        "healthy": {
            "diagnosis_summary": "Mfumo ulipata mfanano wa picha wa zao lenye afya. Hii ni tathmini ya awali ya picha, si utambuzi wa shambani.",
            "monitoring": "Endelea kufuatilia zao mara kwa mara na urekodi dalili mpya kwa picha zilizo wazi.",
            "expert_consultation": "Wasiliana na mtaalamu wa kilimo ikiwa dalili zitatokea au hali ya zao itazorota.",
        },
        "uncertain": {
            "diagnosis_summary": "Utabiri wa mfumo hauna uhakika kwa sababu kiwango cha kujiamini kiko chini ya kizingiti cha ushauri.",
            "symptoms_to_inspect": "Chunguza mmea mzima na urekodi dalili zilipoanza na jinsi zinavyobadilika.",
            "immediate_actions": "Usianze matibabu mahususi ya ugonjwa kwa kutegemea utabiri huu pekee.",
            "expert_consultation": "Mwombe mtaalamu wa kilimo athibitishe hali ya zao.",
        },
        "spider_mite": {
            "diagnosis_summary": "Mfumo ulirudisha kundi la utitiri mwenye madoa mawili, ambalo liko nje ya wigo wa ushauri huu wa magonjwa.",
            "symptoms_to_inspect": "Chunguza chini ya majani kuona utitiri, utando mwembamba na madoadoa ya rangi.",
            "immediate_actions": "Usitumie ushauri wa matibabu ya magonjwa kwa matokeo haya.",
            "expert_consultation": "Tafuta ushauri mahususi wa wadudu kutoka kwa mtaalamu wa kilimo.",
        },
    },
    "am": {
        "healthy": {
            "diagnosis_summary": "ሞዴሉ ጤናማ ሰብልን የሚመስል ምስል አግኝቷል። ይህ ጊዜያዊ የምስል ግምገማ እንጂ የመስክ ምርመራ አይደለም።",
            "monitoring": "መደበኛ ክትትልን ይቀጥሉ እና አዲስ ምልክቶችን ግልጽ በሆኑ ፎቶዎች ይመዝግቡ።",
            "expert_consultation": "ምልክቶች ከታዩ ወይም ሰብሉ ከተዳከመ የግብርና ባለሙያን ያማክሩ።",
        },
        "uncertain": {
            "diagnosis_summary": "የሞዴሉ እርግጠኝነት ከምክር መስጫ ገደብ በታች ስለሆነ ትንበያው እርግጠኛ አይደለም።",
            "symptoms_to_inspect": "ሙሉውን ተክል ይመርምሩ፤ ምልክቶቹ የጀመሩበትንና ለውጣቸውን ይመዝግቡ።",
            "immediate_actions": "በዚህ ትንበያ ብቻ የተወሰነ የበሽታ ሕክምና አይጀምሩ።",
            "expert_consultation": "የሰብሉን ሁኔታ እንዲያረጋግጥ የግብርና ባለሙያን ያማክሩ።",
        },
        "spider_mite": {
            "diagnosis_summary": "ሞዴሉ ከዚህ የበሽታ ምክር ወሰን ውጭ የሆነውን ባለሁለት ነጥብ ሸረሪት ሚጥ ክፍል መልሷል።",
            "symptoms_to_inspect": "ከቅጠሎች በታች ሚጦች፣ ቀጭን ድር እና ነጠብጣብ ያለው የቀለም ለውጥ ይፈልጉ።",
            "immediate_actions": "ለዚህ ውጤት የበሽታ ሕክምና ምክርን አይጠቀሙ።",
            "expert_consultation": "ከግብርና ባለሙያ ተባይ-ተኮር ምክር ይጠይቁ።",
        },
    },
}


NOT_APPLICABLE = {
    "en": "Not applicable to this result.",
    "sw": "Haitumiki kwa matokeo haya.",
    "am": "ለዚህ ውጤት አይመለከትም።",
}


def _context_key(case, language, context):
    payload = json.dumps(
        {
            "case": str(case.id), "language": language,
            "context": {k: v for k, v in context.items() if k != "previous_advisories"},
        },
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _safe_kind(case):
    if case.is_spider_mite:
        return "spider_mite"
    if case.is_uncertain:
        return None
    if case.predicted_class.endswith("healthy"):
        return "healthy"
    return None


def enqueue_for_case(case, farmer, language=None):
    from django.core.exceptions import PermissionDenied
    if not farmer.is_authenticated or farmer.role != 'farmer' or farmer.pk != case.farmer_id:
        raise PermissionDenied
    from weather.services import ensure_case_weather_location
    weather_lookup = ensure_case_weather_location(case)
    language = normalize_language(language or farmer.preferred_language)
    context = build_case_context(farmer, case)
    if weather_lookup and weather_lookup['status'] != 'available':
        # Preserve old snapshots in history, never present them as current inputs.
        context['weather'] = None
        context['missing']['weather'] = True
        context['weather_availability'] = weather_lookup['status']
    context = uncertain_context(context)
    from .generation_context import PRESENTATION_POLICY
    from weather.presentation import case_timezone, WEATHER_UNITS
    context['presentation_policy'] = PRESENTATION_POLICY
    context['display_timezone'] = case_timezone(case)
    if context.get('weather'):
        context['weather']['units'] = dict(WEATHER_UNITS)
        context['weather']['timezone'] = case_timezone(case)
    context["advisory_mode"] = ("uncertain" if case.is_uncertain else
                               "healthy" if case.predicted_class.endswith("healthy") else
                               "pest" if case.is_spider_mite else "disease")
    context["retrieval_plan"] = "diagnosis-and-crop-care-v1"
    key = _context_key(case, language, context)
    with transaction.atomic():
        type(case).objects.select_for_update().get(pk=case.pk)
        # The compatibility record is a current mirror, not versioned history.
        # Preserve a legacy-only advisory before a new generation can replace it.
        legacy = AdvisoryResult.objects.filter(diagnosis=case).first()
        if legacy and not case.advisory_versions.exists():
            historical = AdvisoryVersion.objects.create(
                diagnosis=case, version=1, language=language, status="succeeded",
                is_generated=legacy.is_generated, content=legacy.content,
                source_references=legacy.retrieved_sources,
                context_snapshot={"historical_legacy_result": str(legacy.pk),
                                  "original_language_unrecorded": True},
                completed_at=legacy.updated_at,
            )
            AdvisoryVersion.objects.filter(pk=historical.pk).update(created_at=legacy.created_at)
        job = AdvisoryGenerationJob.objects.select_for_update().filter(idempotency_key=key).first()
        # Preserve bad completed attempts, including ones written by an old
        # long-running worker. An explicit retry creates a separate version.
        while job and job.status == "succeeded" and obsolete_fallback(job.advisory_version):
            key = hashlib.sha256((key + str(job.advisory_version_id)).encode()).hexdigest()
            job = AdvisoryGenerationJob.objects.select_for_update().filter(idempotency_key=key).first()
        if job and job.status != AdvisoryGenerationJob.Status.FAILED:
            return job
        if job is None:
            number = (AdvisoryVersion.objects.filter(diagnosis=case).aggregate(Max("version"))["version__max"] or 0) + 1
            version = AdvisoryVersion.objects.create(
                diagnosis=case, version=number, language=language,
                status=AdvisoryVersion.Status.PENDING, context_snapshot=context,
            )
            job = AdvisoryGenerationJob.objects.create(
                diagnosis=case, idempotency_key=key, language=language,
                status=AdvisoryGenerationJob.Status.PENDING, advisory_version=version,
            )
        else:
            version = job.advisory_version
            job.status = AdvisoryGenerationJob.Status.PENDING
            job.stage = "preparing"
            job.error_code = job.error_message = ""
            job.claimed_at = job.started_at = None
            job.completed_at = None
            job.save(update_fields=["status", "stage", "error_code", "error_message", "claimed_at", "started_at", "completed_at"])
            version.status = AdvisoryVersion.Status.PENDING
            version.started_at = None
            version.completed_at = None
            version.save(update_fields=["status", "started_at", "completed_at"])
    return job


def claim_next_job(job_id=None):
    stale = timezone.now() - timedelta(seconds=settings.ADVISORY_JOB_STALE_AFTER_SECONDS)
    with transaction.atomic():
        job = (
            AdvisoryGenerationJob.objects.select_for_update(skip_locked=True)
            .filter(**({"pk": job_id} if job_id else {}))
            .filter(status__in=[AdvisoryGenerationJob.Status.PENDING, AdvisoryGenerationJob.Status.RUNNING])
            .filter(models.Q(status=AdvisoryGenerationJob.Status.PENDING) | models.Q(claimed_at__lte=stale))
            .order_by("created_at").first()
        )
        if not job:
            return None
        now = timezone.now()
        job.status = job.Status.RUNNING
        job.stage = "retrieving"
        job.claimed_at = job.started_at = now
        job.attempt_count += 1
        job.error_code = job.error_message = ""
        job.save(update_fields=["status", "stage", "claimed_at", "started_at", "attempt_count", "error_code", "error_message"])
        AdvisoryVersion.objects.filter(pk=job.advisory_version_id).update(
            status=AdvisoryVersion.Status.RUNNING, started_at=now, completed_at=None
        )
        return job


def fail_claimed_job(job_id, claim_time):
    """Fail only the execution that raised; a reclaimed job belongs to its new worker."""
    if claim_time is None:
        return False
    with transaction.atomic():
        job = AdvisoryGenerationJob.objects.select_for_update().filter(
            pk=job_id, status=AdvisoryGenerationJob.Status.RUNNING, claimed_at=claim_time,
        ).first()
        if job is None:
            return False
        finished = timezone.now()
        AdvisoryGenerationJob.objects.filter(pk=job.pk, claimed_at=claim_time, status="running").update(
            status="failed", stage="unavailable", error_code="worker_error",
            error_message="The advisory worker could not complete this request. Please retry.",
            completed_at=finished,
        )
        AdvisoryVersion.objects.filter(pk=job.advisory_version_id, status="running").update(
            status="failed", completed_at=finished,
        )
        return True


def execute_job(job, retrieve_func=None, generate_func=None):
    retrieve_func = retrieve_func or retrieve_evidence
    generate_func = generate_func or generate_advisory_payload
    claim_time = job.claimed_at
    job.refresh_from_db()
    if claim_time is None or job.status != job.Status.RUNNING or job.claimed_at != claim_time:
        return job
    case = job.diagnosis
    language = job.language
    version = job.advisory_version
    context = version.context_snapshot

    sources = []
    citations = []
    sections = {}
    content = None
    is_generated = False
    error_code = ""
    error_message = ""
    # All confidences, including 0%, 100% and healthy/pest visual matches, must
    # attempt evidence retrieval. Confidence affects caution, never eligibility.
    evidence = retrieve_func(
        case.crop, None if context.get("advisory_mode") != "disease" else case.predicted_class,
        query_texts=uncertain_queries(context) if context.get("is_uncertain") else retrieval_query_texts(context),
        language=language,
    )
    if context.get("advisory_mode") != "disease":
        # Symptom similarity alone can fill the evidence window with differential
        # diagnoses. Retrieve complementary crop care rather than asking the
        # generator to invent prevention from a symptom-identification passage.
        care = retrieve_func(
            case.crop, None, language=language,
            query_texts=[case.crop, "crop-specific prevention and non-chemical management",
                         "sanitation crop rotation irrigation monitoring practices"],
        )
        combined, seen = [], set()
        for item in list(evidence or []) + list(care or []):
            identifier = item.get("chunk_id")
            if identifier and identifier not in seen:
                combined.append(item)
                seen.add(identifier)
        evidence = combined
    if evidence:
        if not AdvisoryGenerationJob.objects.filter(
            pk=job.pk, status=job.Status.RUNNING, claimed_at=claim_time,
        ).update(stage="generating"):
            return job
        content, citations, sections = generate_func(
            case.crop, case.predicted_class, evidence, context, language
        )
        is_generated = bool(content)
        if content:
            cited = {str(item) for item in citations}
            sources = [item for item in evidence if str(item.get("chunk_id")) in cited]
            from .uncertainty import is_placeholder
            if not sources or any(is_placeholder(value) for value in (sections or {}).values()):
                content = None
                error_code = "invalid_generation"
                with override(language):
                    error_message = _("Generated guidance failed evidence validation. Please retry.")
        else:
            error_code = "generation_unavailable"
            with override(language):
                error_message = _("The advisory could not be generated in the selected language. Please retry.")
    else:
        error_code = "evidence_unavailable"
        with override(language):
            error_message = _("Approved agricultural evidence is currently unavailable. Please retry later.")

    finished = timezone.now()
    with transaction.atomic():
        job = AdvisoryGenerationJob.objects.select_for_update().get(pk=job.pk)
        if job.status != job.Status.RUNNING or job.claimed_at != claim_time:
            return job
        version = AdvisoryVersion.objects.select_for_update().get(pk=version.pk)
        if content:
            version.status = AdvisoryVersion.Status.SUCCEEDED
            version.is_generated = is_generated
            version.sections = sections
            version.content = content
            version.citations = citations
            version.source_references = sources
            version.context_snapshot = {**version.context_snapshot,
                                        "executed_advisory_policy": POLICY, "generation_path": "rag"}
            version.completed_at = finished
            version.save()
            AdvisoryResult.objects.update_or_create(
                diagnosis=case,
                defaults={"is_generated": is_generated, "content": content, "retrieved_sources": sources},
            )
            job.status = AdvisoryGenerationJob.Status.SUCCEEDED
            job.stage = "ready"
        else:
            version.status = AdvisoryVersion.Status.FAILED
            version.completed_at = finished
            version.save(update_fields=["status", "completed_at"])
            job.status = AdvisoryGenerationJob.Status.FAILED
            job.stage = "unavailable"
            job.error_code = error_code
            job.error_message = error_message[:300]
        job.completed_at = finished
        job.save()
    return job


def generate_for_case(case, farmer, language=None, retrieve_func=None, generate_func=None):
    """Compatibility helper for synchronous tests and administrative callers."""
    job = enqueue_for_case(case, farmer, language)
    if job.status in {job.Status.PENDING, job.Status.FAILED}:
        now = timezone.now()
        AdvisoryGenerationJob.objects.filter(pk=job.pk).update(
            status=job.Status.RUNNING, claimed_at=now, started_at=now,
            stage="retrieving", attempt_count=models.F("attempt_count") + 1,
        )
        job.refresh_from_db()
        return execute_job(job, retrieve_func, generate_func)
    return job
