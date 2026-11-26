from django import template
from advisory.services import SECTION_LABELS
from advisory.presentation import (
    advisory_identifiers, clean_advisory_text as clean_text, heading_text, text_blocks,
)
from advisory.uncertainty import legacy_uncertain, is_placeholder

register = template.Library()

@register.filter
def clean_advisory_text(value, version=None):
    return clean_text(value, advisory_identifiers(version))

@register.simple_tag
def advisory_rows(version):
    sections = (version.sections or {}) if version is not None else {}
    if not isinstance(sections, dict):
        sections = {}
    labels = SECTION_LABELS.get(getattr(version, "language", "en"), SECTION_LABELS["en"])
    historical_limited = legacy_uncertain(version)
    rows = [
        {"label": label, "blocks": text_blocks(clean_advisory_text(sections[key], version))}
        for key, label in labels.items()
        if key != "sources" and isinstance(sections.get(key), str) and sections[key].strip()
        and not (historical_limited and is_placeholder(sections[key]))
    ]
    rows = [row for row in rows if row["blocks"]]
    if rows or version is None or historical_limited:
        return rows
    # Older versions may only have Markdown content. Parse a display copy, not history.
    known_labels = {
        label.casefold() for locale in SECTION_LABELS.values()
        for key, label in locale.items() if key != "sources"
    } | {"explanation", "management", "next steps"}
    label, lines = "", []
    for line in clean_advisory_text(getattr(version, "content", ""), version).splitlines():
        candidate = heading_text(line)
        if candidate.casefold() in known_labels:
            if lines:
                rows.append({"label": label, "blocks": text_blocks("\n".join(lines))})
            label, lines = candidate, []
        else:
            lines.append(line)
    if lines:
        rows.append({"label": label, "blocks": text_blocks("\n".join(lines))})
    return rows


@register.simple_tag
def legacy_uncertain_advisory(version):
    return legacy_uncertain(version)

@register.filter
def unique_research_sources(sources):
    seen = set()
    result = []
    for source in sources or []:
        if not isinstance(source, dict):
            continue
        key = (source.get("url") or source.get("title") or source.get("chunk_id") or "").strip().casefold()
        if key not in seen:
            seen.add(key)
            result.append(source)
    return result
