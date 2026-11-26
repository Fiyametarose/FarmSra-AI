"""Plain-text advisory presentation helpers; never update saved evidence or history."""
import re


SOURCE_LABEL = r"(?:source\s*ids?|chunk\s*ids?|citation\s*ids?|kitambulisho\s+cha\s+chanzo|vitambulisho\s+vya\s+vyanzo|id\s+ya\s+chanzo|የምንጭ\s+መለያ|የምንጮች\s+መለያ)"
SOURCE_HEADINGS = (
    "Cited sources", "Sources", "References", "Citations",
    "Retrieved Research Citations & Sources", "Retrieved Agricultural Citations",
    "Vyanzo vilivyonukuliwa", "Vyanzo", "Marejeo", "የተጠቀሱ ምንጮች", "ምንጮች", "ማጣቀሻዎች",
)
_LABELLED_CITATION = re.compile(
    rf"[\[(]\s*{SOURCE_LABEL}\s*[:：]\s*[^\])\n]*[\])]", re.IGNORECASE
)
_INTERNAL_ID = re.compile(
    r"(?<![\w:])(?:(?:proto:|knowledge:|chunk[-_:])(?:[\w:-]+(?:\.[\w:-]+)*|\.{3,})|SRC\d+\b)", re.IGNORECASE
)
_UUID = re.compile(r"(?<!\w)[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}(?!\w)", re.IGNORECASE)
_NUMBERED = re.compile(r"^\s*(\d+)[.)]\s+(.+)$")
_BULLET = re.compile(r"^\s*[-*•]\s+(.+)$")


def heading_text(line):
    return re.sub(r"^#{1,6}\s+", "", line.strip()).strip("* :：\t")


def without_source_section(text):
    lines = []
    for line in text.splitlines():
        if heading_text(line).casefold() in {label.casefold() for label in SOURCE_HEADINGS}:
            break
        lines.append(line)
    return "\n".join(lines)


def clean_advisory_text(value, identifiers=()):
    """Remove citation syntax from a display copy, preserving agricultural numbers."""
    text = without_source_section(str(value or ""))
    text = _LABELLED_CITATION.sub("", text)
    # Strip known opaque IDs too: Chroma accepts arbitrary IDs, not just proto: IDs.
    # Numeric IDs must not erase numbered recommendations or treatment quantities.
    for identifier in sorted({str(item) for item in identifiers if item}, key=len, reverse=True):
        if len(identifier) > 3 and not identifier.isdecimal():
            text = re.sub(r"(?<![\w:-])" + re.escape(identifier) + r"(?![\w:-])", "", text)
    text = _INTERNAL_ID.sub("", text)
    text = _UUID.sub("", text)
    text = re.sub(rf"{SOURCE_LABEL}[ \t]*[:：][ \t]*(?:[\w:-]+(?:\.[\w:-]+)*)?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[\[(]\s*[,;\s]*[\])]", "", text)
    text = re.sub(r"[ \t]+([.,;:!?።፣፤])", r"\1", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def advisory_identifiers(version):
    identifiers = list(getattr(version, "citations", None) or [])
    for source in getattr(version, "source_references", None) or []:
        if isinstance(source, dict):
            identifiers.extend(source.get(key) for key in ("chunk_id", "source_id", "document_version_id"))
    return identifiers


def text_blocks(text):
    """Small, escaped-by-template Markdown subset: paragraphs, headings and lists."""
    blocks = []
    paragraph = []

    def flush():
        if paragraph:
            blocks.append({"kind": "paragraph", "text": " ".join(paragraph)})
            paragraph.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        # Keep readable words without emitting model-supplied HTML or Markdown tags.
        line = re.sub(r"\*\*(.*?)\*\*|__(.*?)__", lambda m: m[1] or m[2], line)
        numbered = _NUMBERED.match(line)
        bullet = _BULLET.match(line)
        if numbered or bullet:
            flush()
            kind = "ordered" if numbered else "unordered"
            number = int(numbered[1]) if numbered else None
            if not blocks or blocks[-1]["kind"] != kind or (
                numbered and number != blocks[-1]["start"] + len(blocks[-1]["items"])
            ):
                blocks.append({"kind": kind, "start": number, "items": []})
            blocks[-1]["items"].append(numbered[2] if numbered else bullet[1])
        elif re.match(r"^#{1,6}\s+", line):
            flush()
            blocks.append({"kind": "heading", "text": heading_text(line)})
        elif raw[:1].isspace() and blocks and blocks[-1]["kind"] in {"ordered", "unordered"}:
            blocks[-1]["items"][-1] += " " + line
        else:
            paragraph.append(line)
    flush()
    return blocks
