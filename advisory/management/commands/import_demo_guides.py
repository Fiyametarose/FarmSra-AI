"""Import source-linked multilingual educational draft guides into the prototype RAG index.

This command intentionally does not approve documents for production and does not
mark them as verified or agronomist-reviewed.
"""
import hashlib
import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max

from advisory.models import KnowledgeDocument, KnowledgeDocumentVersion
from advisory.prototype import (
    EVIDENCE_SECTIONS,
    index_prototype_version,
    model_classes,
    parse_markdown_document,
    parse_sections,
    remove_prototype_chunks,
)


class Command(BaseCommand):
    help = "Import extended source-linked educational guides into prototype RAG (not production approval)."

    def add_arguments(self, parser):
        parser.add_argument("--directory", default="knowledge_assets/expanded_guides/guides")
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--index", action="store_true")

    def handle(self, *args, **options):
        directory = Path(options["directory"])
        if not directory.is_absolute():
            directory = Path(settings.BASE_DIR) / directory
        if not directory.is_dir():
            raise CommandError(f"Guide directory not found: {directory}")
        paths = sorted(directory.glob("*.md"))
        if not paths:
            raise CommandError("No Markdown guides found.")
        labels = model_classes()
        validated = []
        errors = []
        topic_languages = set()
        source_parity = {}
        topic_parity = {}
        for path in paths:
            try:
                raw = path.read_bytes()
                meta, body = parse_markdown_document(raw.decode("utf-8-sig"))
                required = ("title", "topic_id", "topic_type", "crop", "condition", "language",
                            "rag_approval_scope", "production_approval", "agronomist_signoff", "sources")
                missing = [key for key in required if key not in meta]
                if missing:
                    raise ValueError(f"missing front-matter keys: {missing}")
                if not isinstance(meta["topic_id"], str) or not meta["topic_id"].startswith("expanded_"):
                    raise ValueError("topic_id must begin with expanded_")
                if meta["language"] not in {"en", "sw", "am"} or meta["topic_type"] not in {"disease", "symptom"}:
                    raise ValueError("Only English, Swahili, or Amharic disease/symptom guides are accepted")
                key = (meta["topic_id"], meta["language"])
                if key in topic_languages:
                    raise ValueError("duplicate topic_id/language combination")
                topic_languages.add(key)
                if meta["language"] != "en" and not path.stem.endswith("_" + meta["language"]):
                    raise ValueError("translated filename must end in _sw.md or _am.md")
                if meta["language"] == "en" and path.stem.endswith(("_sw", "_am")):
                    raise ValueError("English filename cannot have language suffix")
                if meta["language"] != "en" and meta.get("source_language") != "en":
                    raise ValueError("translated source_language must be en")

                if meta["crop"] not in labels:
                    raise ValueError("crop must be tomato, potato or maize")
                if meta["topic_type"] == "disease" and meta["condition"] not in labels[meta["crop"]]:
                    raise ValueError("disease condition must match an exact trained model class")
                if meta["topic_type"] == "symptom" and meta["condition"] != "general":
                    raise ValueError("symptom guides must have condition='general'")
                if (meta["rag_approval_scope"] != "educational_prototype_only"
                        or meta["production_approval"] is not False
                        or meta["agronomist_signoff"] is not False):
                    raise ValueError("guides must remain educational-only and unreviewed")
                sources = meta["sources"]
                if meta.get("approved_for_rag", True) is not True:
                    raise ValueError("guide is not approved for educational retrieval")
                if not isinstance(sources, list) or not sources:
                    raise ValueError("at least one institutional source is required")
                ids = set()
                for source in sources:
                    if not isinstance(source, dict) or not all(source.get(key) for key in ("id", "title", "publisher", "url")):
                        raise ValueError("sources require id, title, publisher, url")
                    if source["id"] in ids or not str(source["url"]).startswith("https://"):
                        raise ValueError("source IDs must be unique and links must use HTTPS")
                    ids.add(source["id"])
                sections = parse_sections(body)
                present = [s["key"] for s in sections]
                if len(present) != len(set(present)) or set(EVIDENCE_SECTIONS) - set(present):
                    raise ValueError("required evidence sections are missing or duplicated")
                if any(key not in set(EVIDENCE_SECTIONS) | {"references"} for key in present):
                    raise ValueError("unexpected section key")
                source_key = tuple(sorted((str(src["id"]),str(src["publisher"]),str(src["title"]),str(src["url"])) for src in sources))
                prev = source_parity.setdefault(meta["topic_id"], source_key)
                if prev != source_key:
                    raise ValueError("source references differ across languages")
                signature = (meta["crop"], meta["condition"], meta["topic_type"], tuple(present))
                if topic_parity.setdefault(meta["topic_id"], signature) != signature:
                    raise ValueError("crop, condition, topic type or sections differ across languages")
                if meta["language"] == "am":
                    if len(__import__("re").findall(r"[ሀ-፿]", body)) < 90:
                        raise ValueError("Amharic body is not translated")
                if meta["language"] == "sw":
                    if len(body.split()) < 150:
                        raise ValueError("Swahili body is too short to be a useful guide")
                validated.append((path, raw, meta, body))
            except (ValueError, UnicodeError, OSError) as exc:
                errors.append(f"{path.name}: {exc}")
        if not errors:
            groups = {}
            for topic_id,lang in topic_languages:
                groups.setdefault(topic_id, set()).add(lang)
            for topic_id,langs in sorted(groups.items()):
                if langs != {"en", "sw", "am"}:
                    errors.append(f"{topic_id}: expected all three languages, found {sorted(langs)}")
        if errors:
            raise CommandError("Guide validation failed:\n" + "\n".join(errors))
        if len(validated) != 138 or len(topic_parity) != 46:
            raise CommandError("Expected 138 guides covering 46 complete multilingual topics.")
        ledgers = {}
        for name in ("CLAIM_SOURCE_LEDGER.csv", "SYMPTOM_SECTION_SOURCE_LEDGER.csv"):
            ledger_path = directory.parent / name
            if not ledger_path.is_file():
                raise CommandError(f"Missing claim ledger: {ledger_path}")
            with ledger_path.open(encoding="utf-8-sig", newline="") as stream:
                ledgers[name] = list(csv.DictReader(stream))

        self.stdout.write(f"Validated {len(validated)} educational disease and symptom guides with institutional source URLs (46 en, 46 sw, 46 am).")
        if options["dry_run"]:
            self.stdout.write("Dry run: no database or Chroma changes.")
            return

        created = updated = unchanged = indexed = failures = 0
        for path, raw, meta, body in validated:
            digest = hashlib.sha256(raw).hexdigest()
            source_identity = f"farmsra-expanded-demo:{meta['topic_id']}:{meta['language']}"
            old_versions = []
            with transaction.atomic():
                document, new = KnowledgeDocument.objects.select_for_update().get_or_create(
                    source_identity=source_identity,
                    defaults={
                        "title": meta["title"],
                        "publisher": meta["sources"][0]["publisher"],
                        "source_url": meta["sources"][0]["url"],
                        "original_language": meta.get("source_language", "en"),
                        "crops": [meta["crop"]],
                        "diseases": [meta["condition"]],
                        "usage_permissions": "Original educational synthesis; links to third-party sources, no reproduction of original publications.",
                        "provenance": "Research-informed educational draft, not local government approved, not agronomist reviewed.",
                    },
                )
                latest = document.versions.order_by("-version").first()
                if latest and latest.content_hash == digest and latest.prototype_approved:
                    version = latest
                    unchanged += 1
                else:
                    old_versions = list(document.versions.filter(prototype_approved=True))
                    for old in old_versions:
                        old.prototype_approved = False
                        old.lifecycle_status = KnowledgeDocumentVersion.Lifecycle.SUPERSEDED
                        old.save(update_fields=["prototype_approved", "lifecycle_status", "updated_at"])
                    next_number = (document.versions.aggregate(Max("version"))["version__max"] or 0) + 1
                    reference_ids = " ".join(item["id"] for item in meta["sources"])
                    version = KnowledgeDocumentVersion.objects.create(
                        document=document, version=next_number,
                        approval_scope=KnowledgeDocumentVersion.ApprovalScope.EDUCATIONAL_PROTOTYPE,
                        prototype_approved=True,
                        original_filename=path.name, file_size=len(raw),
                        content_type="text/markdown", content_hash=digest,
                        extracted_text=body,
                        extraction_status=KnowledgeDocumentVersion.Extraction.SUCCEEDED,
                        lifecycle_status=KnowledgeDocumentVersion.Lifecycle.DRAFT,
                        verification_status=KnowledgeDocumentVersion.Verification.UNVERIFIED,
                        expert_review_status=KnowledgeDocumentVersion.ExpertReview.PENDING,
                        is_active=False,
                        review_notes="Educational prototype: source claims, translations, and local agronomy approval are pending expert review.",
                        metadata={
                            "archive": "FarmSra_Expanded_Educational_Guides",
                            "topic_id": meta["topic_id"],
                            "topic_type": meta["topic_type"],
                            "language": meta["language"], "crop": meta["crop"],
                            "condition": meta["condition"],
                            "content_version": str(next_number),
                            "source_language": meta.get("source_language", "en"), "references": meta["sources"],
                            "translation_review": meta.get("translation_review", "pending"),
                            "translation_method": meta.get("translation_method", "English original"),
                            "symptom_aliases": meta.get("symptom_aliases", ""),
                            "potential_model_classes": meta.get("potential_model_classes", []),
                            "out_of_model_differentials": meta.get("out_of_model_differentials", []),
                            "claim_ledger": [
                                row for rows in ledgers.values() for row in rows
                                if row.get("topic_id") == meta["topic_id"]
                                or row.get("guide") == path.stem.removesuffix("_sw").removesuffix("_am") + ".md"
                            ],
                            "evidence_map": {key: reference_ids for key in EVIDENCE_SECTIONS},
                            "rag_approval_scope": "educational_prototype_only",
                            "production_approval": False, "agronomist_signoff": False,
                            "review_status": meta.get("review_status", "educational draft"),
                        },
                    )
                    created += int(new)
                    updated += 1
            if options["index"]:
                try:
                    for old in old_versions:
                        remove_prototype_chunks(old)
                    if index_prototype_version(version):
                        indexed += 1
                    else:
                        failures += 1
                        self.stderr.write(f"Index failed: {path.name}; see Chroma logs")
                except Exception as exc:
                    failures += 1
                    self.stderr.write(f"Index failed: {path.name}: {exc}")
        self.stdout.write(self.style.SUCCESS(
            f"Imported: {created} new documents, {updated} new versions, {unchanged} unchanged; "
            f"Chroma indexed {indexed}, failed {failures}."
        ))
        if not options["index"]:
            self.stdout.write("Run again with --index to add these guides to prototype Chroma retrieval.")
        if failures:
            raise CommandError("Some guides could not be indexed; review Chroma errors and retry with --index.")
