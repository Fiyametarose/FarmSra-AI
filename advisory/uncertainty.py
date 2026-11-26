"""Policy for cautious evidence-grounded advisories; never changes predictions."""
import math
import re
import logging

from django.conf import settings


POLICY = "evidence-guidance-v2"
logger = logging.getLogger(__name__)
REQUIRED_SECTIONS = (
    "diagnosis_summary", "symptoms_to_inspect", "possible_causes", "immediate_actions",
    "prevention", "monitoring", "treatment_considerations", "expert_consultation",
)
PLACEHOLDERS = {
    "not applicable to this result", "not applicable", "n/a",
    "haitumiki kwa matokeo haya", "haitumiki", "ለዚህ ውጤት አይመለከትም",
}


def is_placeholder(value):
    return str(value or "").strip().rstrip(".።").casefold() in PLACEHOLDERS


def uncertain_context(context):
    """Only the winning probability is stored; do not fabricate a distribution."""
    result = dict(context)
    probability = context.get("confidence")
    available = isinstance(probability, (int, float)) and math.isfinite(probability) and 0 <= probability <= 1
    result.update(
        advisory_mode="uncertain", advisory_policy=POLICY,
        confidence_threshold=settings.DIAGNOSIS_CONFIDENCE_THRESHOLD,
        available_prediction_probabilities=(
            [{"class": context.get("predicted_class"), "probability": probability}]
            if available and context.get("predicted_class") else []
        ),
        full_probability_distribution_available=False,
    )
    return result


def uncertain_queries(context):
    # Symptoms precede the unconfirmed label so the bounded retrieval query
    # retains observations even without weather or a detailed symptom history.
    return [
        context["crop"],
        "Observed symptoms: " + (context.get("symptoms") or "not recorded")[:80],
        "Unconfirmed image hypothesis: " + (context.get("predicted_class") or "unavailable"),
        "compare symptoms possible causes prevention monitoring",
    ]


def legacy_uncertain(version):
    context = getattr(version, "context_snapshot", None) or {}
    sections = getattr(version, "sections", None) or {}
    return bool(
        not getattr(version, "is_generated", False) and context.get("is_uncertain")
        and isinstance(sections, dict)
        and any(is_placeholder(value) for value in sections.values())
    )


def obsolete_fallback(version):
    """Judge actual saved output, not the policy requested by its enqueuer."""
    if version is None:
        return False
    sections = getattr(version, "sections", None) or {}
    if isinstance(sections, dict) and any(is_placeholder(value) for value in sections.values()):
        return True
    content = str(getattr(version, "content", "") or "")
    if any(marker in content.casefold() for marker in PLACEHOLDERS if len(marker) > 8):
        return True
    if not getattr(version, "is_generated", False) and isinstance(sections, dict):
        from .workflow import SAFE_SECTIONS
        return sections.get("diagnosis_summary") in {
            item["diagnosis_summary"] for locale in SAFE_SECTIONS.values() for item in locale.values()
        }
    return False


def uncertain_sections_are_safe(sections, evidence):
    """Reject placeholders, repeated filler, affirmative diagnoses and dosing.

    This supplements the existing citation and chemical checks. It does not
    claim to prove semantic entailment of arbitrary natural-language output.
    """
    values = [sections.get(key, "") for key in REQUIRED_SECTIONS]
    def reject(category):
        logger.warning("Uncertain advisory safety category=%s", category)
        return False
    if any(not str(value).strip() or is_placeholder(value) for value in values):
        return reject("missing_or_placeholder")
    if len({re.sub(r"\s+", " ", value.strip()).casefold() for value in values}) != len(values):
        return reject("repeated_section")
    affirmative = re.compile(
        r"\b(?:diagnosis is confirmed|this is (?:a )?confirmed diagnosis|definitely (?:has|is)|certainly (?:has|is))\b"
        r"|(?:ugonjwa|utambuzi)\s+(?:huu\s+)?umethibitishwa"
        r"|(?:በሽታው|ምርመራው)\s+ተረጋግጧል", re.I,
    )
    for value in values:
        for match in affirmative.finditer(value):
            before = value[max(0, match.start() - 50):match.start()]
            after = value[match.end():match.end() + 35]
            qualified = re.search(
                r"\b(?:not|never|no|cannot|isn't|until|before|unless|whether|if|"
                r"si|sio|siwezi|haiwezi|haimaanishi|bila|kabla)\s+(?:\w+\s+){0,5}$", before, re.I)
            negated_after = re.match(r"\s+ማለት\s+አይደለም", after)
            if not qualified and not negated_after:
                return reject("affirmative_diagnosis")
    treatment = sections["treatment_considerations"]
    # A low-confidence result cannot justify operational treatment instructions.
    if re.search(
        r"\d+(?:[.,]\d+)?\s*(?:ml|mg|kg|g|l|ppm|grams?|litres?|liters?|gramu|lita|ግራም|ሚሊሊትር)\b"
        r"|\b(?:mix|dilute|spray|apply)\b.*\b(?:fungicide|pesticide|insecticide|product)\b"
        r"|(?:nyunyiza|changanya|tumia)\b.*\b(?:kiuatilifu|dawa)\b"
        r"|(?:ፀረ|ጸረ).*?(?:ይርጩ|ይቀላቅሉ|ይጠቀሙ)",
        treatment, re.I,
    ):
        return reject("operational_treatment")
    # Named Latin binomials must occur in the supplied evidence. Preserve the
    # original scientific spelling in every response language.
    evidence_text = " ".join(str(item.get("text", "")) + " " + str(item.get("text_en", "")) +
                             " " + str(item.get("title", "")) for item in evidence).casefold()
    evidence_text = re.sub(r"\s+", " ", evidence_text.replace("*", "").replace("_", " "))
    for name in re.findall(r"\b[A-Z][a-z]{3,}\s+[a-z]{3,}\b", sections["possible_causes"]):
        # Restrict to biological genera represented by the current crop-health
        # vocabulary; ordinary sentence starts are not scientific names.
        if name.split()[0] in {"Alternaria", "Phytophthora", "Fusarium", "Puccinia", "Cercospora",
                              "Exserohilum", "Rhizoctonia", "Pythium", "Ralstonia", "Xanthomonas"}:
            if name.casefold() not in evidence_text:
                return reject("unsupported_scientific_cause")
    return True
