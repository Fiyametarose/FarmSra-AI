import time
import traceback

from django.core.management.base import BaseCommand

from advisory.workflow import POLICY, claim_next_job, execute_job, fail_claimed_job


class Command(BaseCommand):
    help = "Run the durable agricultural advisory generation worker."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--poll-seconds", type=float, default=2.0)
        parser.add_argument("--job-id", help="Process only this advisory job; useful for a controlled retry.")

    def handle(self, *args, **options):
        self.stdout.write(f"Advisory worker policy={POLICY}")
        while True:
            job = claim_next_job(job_id=options["job_id"]) if options.get("job_id") else claim_next_job()
            if job:
                claim_time = job.claimed_at
                self.stdout.write(f"Processing advisory job {job.pk}")
                try:
                    execute_job(job)
                except Exception as exc:
                    self.stderr.write(
                        f"Advisory job {job.pk} failed: {type(exc).__name__}: {exc}"
                    )
                    traceback.print_exc()
                    fail_claimed_job(job.pk, claim_time)
            if options["once"]:
                return
            if not job:
                time.sleep(max(0.2, options["poll_seconds"]))
