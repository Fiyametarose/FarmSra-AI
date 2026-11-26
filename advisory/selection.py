"""One authorized selection/status policy for the diagnosis and guidance pages."""
from django.utils.translation import gettext as _

from .uncertainty import POLICY, obsolete_fallback


def advisory_state(case, language, *, enqueue=False):
    versions = list(case.advisory_versions.filter(language=language, status="succeeded").order_by("-version"))
    historical = versions[0] if versions and obsolete_fallback(versions[0]) else None
    selected = next((version for version in versions if not obsolete_fallback(version)), None)
    job = case.advisory_jobs.filter(language=language).order_by("-created_at").first()
    # Never mistake a request-policy marker for evidence that a fresh worker ran.
    stale_execution = bool(
        job and job.status == "succeeded" and job.advisory_version
        and job.advisory_version.context_snapshot.get("advisory_policy") == POLICY
        and obsolete_fallback(job.advisory_version)
    )
    needs_generation = selected is None or historical is not None
    if enqueue and needs_generation and case.status == "completed" and case.predicted_class:
        if job is None or (job.status == "succeeded" and not stale_execution):
            from .workflow import enqueue_for_case
            job = enqueue_for_case(case, case.farmer, language)
    pending = bool(job and job.status in {"pending", "running"})
    status = "failed" if stale_execution else (job.status if pending or (needs_generation and job) else
                                              "succeeded" if selected else "missing")
    error = (_("The worker returned obsolete guidance. Restart the advisory worker and request a new version.")
             if stale_execution else (job.error_message if job and job.status == "failed" else ""))
    return {
        "version": selected, "historical": historical, "job": job,
        "status": status, "stage": "unavailable" if stale_execution else (job.stage if job else "preparing"),
        "error": error, "pending": pending, "stale_execution": stale_execution,
    }
