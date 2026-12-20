#!/usr/bin/env python3
"""Normalize display fields in publications.yaml and talks.yaml."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from talk_fields import parse_talk_fields  # noqa: E402

LINK_RE = re.compile(r"\(\s*link\s*\)|\[\s*link\s*\]", re.I)
ARXIV_TAIL_RE = re.compile(
    r",?\s*(?:arXiv:)?\s*\d{4}\.\d{4,5}(?:v\d+)?\s*(?:\[[^\]]+\])?\s*(?:\(\d{4}\))?\s*$",
    re.I,
)
YEAR_TAIL_RE = re.compile(r"\s*\(\d{4}\)\s*$")
STATUS_RE = re.compile(r"\b(preprint|submitted|accepted|published|in press)\b", re.I)
JOURNAL_HINT_RE = re.compile(
    r"(Phys\.?\s*Rev\.?|Phys\.?\s*Lett\.?|Commun\.?\s*Phys\.?|PRL|PRD|JHEP|EPJC|"
    r"Nature|Science|Chin\.?\s*Phys\.?|Nucl\.?\s*Phys\.?)",
    re.I,
)
# Broader cut-point for author extraction (journals + status words).
AUTHOR_CUT_RE = re.compile(
    r"(Phys\.?\s*Rev\.?|Phys\.?\s*Lett\.?|Commun\.?\s*Phys\.?|"
    r"PRL|PRD|JHEP|EPJC|JINST|Nature|Science|"
    r"Chin\.?\s*Phys\.?|Nucl\.?\s*Phys\.?|Eur\.?\s*Phys\.?|"
    r"Rept\.?\s*Prog\.?|Quantum\s+Sci|SciPost|LHEP|Phys\.?\s*Dark|"
    r"CERN\s+Yellow|Int\.?\s*J\.?\s*Mod\.?|J\.?\s*Phys\.?|"
    r"The\s+European\s+Physical|"
    r"\bpreprint\b|\bsubmitted\b|\baccepted\b|\bpublished\b|\bin press\b)",
    re.I,
)
# "E. Eichten", "Z. Liu", "A. B. Surname", or plain "Surname"
AUTHOR_PART_RE = re.compile(
    r"^(?:(?:[A-Z]\.\s*)+)?[A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+)?$"
)
_INITIALS = r"(?:[A-Z][a-z]?\.\s*-?\s*)+"
_NAME_WORD = r"(?:[A-ZÀ-ÞĀ-Ž][^\W\d_]*(?:['\-][^\W\d_]+)*|de|di|van|von|der|del|la|le)"
_NAME = rf"(?:{_INITIALS}\s*)?{_NAME_WORD}(?:\s+{_NAME_WORD})*"
# One comma-separated credit chunk: "L.-T. Wang", "Z. Liu and L.-T. Wang", "A. Romanenko et al".
NAME_CHUNK_RE = re.compile(rf"^{_NAME}(?:\s+and\s+{_NAME})*(?:\s+et\s+al\.?)?$")
CORRESPONDING_NOTE_RE = re.compile(
    r"\([^)]*\bcorresponding\b[^)]*\)",
    re.I,
)


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = LINK_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" ,.")
    return text


def simplify_venue(venue: str, arxiv: str) -> str:
    v = clean_text(venue)
    if arxiv:
        # Include optional "arXiv:" so we do not leave a bare prefix behind.
        v = re.sub(
            rf",?\s*(?:arXiv:\s*)?{re.escape(arxiv)}.*$",
            "",
            v,
            flags=re.I,
        )
    v = ARXIV_TAIL_RE.sub("", v)
    v = re.sub(r",?\s*arXiv:\s*$", "", v, flags=re.I)
    v = YEAR_TAIL_RE.sub("", v).strip(" ,.")
    v = re.sub(r"\s*\[[a-z][a-z\-.]*\]$", "", v, flags=re.I).strip(" ,.")
    return v


def extract_status(venue: str) -> str:
    m = STATUS_RE.search(venue or "")
    return m.group(1).lower() if m else ""


def looks_like_author_list(text: str) -> bool:
    parts = [p.strip() for p in (text or "").split(",") if p.strip()]
    if not parts:
        return False
    # Collaborations / et al. are venue credits, not personal author lists.
    if any(
        re.search(r"\b(collaboration|et\s+al\.?|and\s+others)\b", p, re.I)
        for p in parts
    ):
        return False
    return all(AUTHOR_PART_RE.match(p) for p in parts)


def normalize_author_spacing(text: str) -> str:
    """Fix stuck initials like Z.Liu / A.A. Surname."""
    s = clean_text(text)
    s = re.sub(r"\b([A-Z])\.([A-Z])\.", r"\1. \2.", s)
    s = re.sub(r"\b([A-Z])\.([A-Z][a-z])", r"\1. \2", s)
    s = re.sub(r"\s+", " ", s).strip(" ,.")
    return s


def split_name_run(text: str) -> tuple[str, str]:
    """Split "A. B, C. D, Journal 12, 345" into leading names and the remainder."""
    v = CORRESPONDING_NOTE_RE.sub("", text or "")
    v = re.sub(r"\s+", " ", v).strip(" ,.")
    parts = [p.strip() for p in v.split(",")]
    names: list[str] = []
    for part in parts:
        if part and not re.search(r"\d", part) and NAME_CHUNK_RE.match(part):
            names.append(part)
        else:
            break
    rest = ", ".join(parts[len(names):]).strip(" ,.")
    return ", ".join(names), rest


def extract_authors(venue: str, arxiv: str = "") -> str:
    """Pull the leading author / collaboration credit out of a CV venue string."""
    v = simplify_venue(venue or "", arxiv or "")
    if not v:
        return ""
    names, _ = split_name_run(v)
    if names:
        return normalize_author_spacing(names)
    v = CORRESPONDING_NOTE_RE.sub("", v)
    v = re.sub(r"\s+", " ", v).strip(" ,.")
    m = AUTHOR_CUT_RE.search(v)
    if m:
        v = v[: m.start()].strip(" ,.")
    # Drop trailing "et al" punctuation variants already kept as part of author string.
    v = normalize_author_spacing(v)
    # Reject leftover fragments that are clearly not names.
    if not v or AUTHOR_CUT_RE.search(v):
        return ""
    return v


def extract_journal(venue: str) -> str:
    v = simplify_venue(venue, "")
    if not v:
        return ""
    names, rest = split_name_run(v)
    if names:
        return STATUS_RE.sub("", rest).strip(" ,.")
    # Drop leading author list before journal name when comma-heavy.
    if JOURNAL_HINT_RE.search(v):
        m = JOURNAL_HINT_RE.search(v)
        if m:
            journal = v[m.start() :].strip(" ,.")
            # Strip trailing status words so status can live in its own field.
            journal = STATUS_RE.sub("", journal).strip(" ,.")
            return journal
    # Submitted/accepted with only author lists: not a journal name.
    if extract_status(v):
        return ""
    # Authors + arXiv only (e.g. "E. Eichten, Z. Liu, arXiv:…" → "E. Eichten, Z. Liu").
    if looks_like_author_list(v):
        return ""
    # White-paper style: keep tail after first comma chunk if short
    parts = [p.strip() for p in v.split(",") if p.strip()]
    if len(parts) >= 2 and len(parts[0]) < 60:
        return ", ".join(parts[1:])
    return v


def build_venue_display(pub: dict) -> str:
    venue = pub.get("venue") or ""
    arxiv = (pub.get("arxiv") or "").strip()
    journal = extract_journal(venue)
    status = extract_status(venue)
    parts: list[str] = []
    if journal:
        parts.append(journal)
    if status and status not in (parts[0].lower() if parts else ""):
        parts.append(status)
    elif not parts and venue:
        simplified = simplify_venue(venue, arxiv)
        if simplified and split_name_run(simplified)[1]:
            parts.append(simplified)
    # Leave arXiv-only papers with an empty venue_display; the template
    # already renders the arXiv link separately.
    return " · ".join(parts) if parts else ""


def simplify_talk_event(event: str) -> str:
    e = clean_text(event)
    e = re.sub(r"^,\s*", "", e)
    e = re.sub(
        r"^(?:\(scheduled\)\s*)?(?:invited|contributed)\s+(?:plenary\s+)?talk at\s+",
        "",
        e,
        flags=re.I,
    )
    e = re.sub(r"^(?:theory\s+seminar|seminar|colloquium),\s*", "", e, flags=re.I)
    e = re.sub(r",\s*May\.\s*202,\s*May\.\s*(\d{4})", r", May \1", e, flags=re.I)
    return e.strip(" ,.")


def is_placeholder_talk(title: str) -> bool:
    t = clean_text(title).lower()
    return t in {"tbd", "(scheduled) tbd"} or t.startswith("tbd ")


def _looks_like_author_credit(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return False
    if looks_like_author_list(t):
        return True
    return bool(re.search(r"\bet\s+al\.?\b", t, re.I))


def normalize_publication(pub: dict) -> dict:
    pub["title"] = clean_text(pub.get("title", ""))
    pub["venue"] = clean_text(pub.get("venue", ""))
    arxiv = (pub.get("arxiv") or "").strip()
    old_journal = pub.get("journal") or ""
    old_venue_display = pub.get("venue_display") or ""
    pub["authors"] = extract_authors(pub.get("venue", ""), arxiv)
    extracted_journal = extract_journal(pub.get("venue", ""))
    # Keep a known journal when the venue string only carries an author credit.
    if (
        old_journal
        and JOURNAL_HINT_RE.search(old_journal)
        and (not extracted_journal or _looks_like_author_credit(extracted_journal))
    ):
        pub["journal"] = old_journal
        pub["status"] = extract_status(pub.get("venue", "")) or (pub.get("status") or "")
        pub["venue_display"] = old_venue_display or old_journal
    else:
        pub["journal"] = extracted_journal
        pub["status"] = extract_status(pub.get("venue", ""))
        pub["venue_display"] = build_venue_display(pub)
    if arxiv and pub["venue_display"] and arxiv in pub["venue_display"]:
        pub["venue_display"] = simplify_venue(pub["venue_display"], arxiv)
    if pub["status"] and pub["venue_display"]:
        # Avoid duplicate "submitted"/"accepted" where venue text already includes it.
        if re.search(rf"\b{re.escape(pub['status'])}\b", pub["venue_display"], re.I):
            pub["status"] = ""
    # A venue that only repeats the author credit is not a venue (arXiv-only papers).
    if pub["authors"] and pub["venue_display"].strip().lower() == pub["authors"].strip().lower():
        pub["venue_display"] = ""
        pub["journal"] = ""
    return pub


def normalize_talk(talk: dict) -> dict:
    talk["event"] = simplify_talk_event(clean_text(talk.get("event", "")))
    raw = clean_text(talk.get("raw_text", ""))
    raw = re.sub(r",\s*May\.\s*202,\s*May\.\s*(\d{4})", r", May \1", raw, flags=re.I)
    if raw:
        talk["raw_text"] = raw
    else:
        talk.pop("raw_text", None)
    return parse_talk_fields(talk)


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean bibliography YAML display fields.")
    parser.add_argument("--pub", default="data/publications.yaml")
    parser.add_argument("--talks", default="data/talks.yaml")
    parser.add_argument("--skip-talks", action="store_true", help="Only normalize publications.yaml")
    parser.add_argument("--skip-pubs", action="store_true", help="Only normalize talks.yaml")
    args = parser.parse_args()

    pub_path = Path(args.pub)
    talk_path = Path(args.talks)

    if not args.skip_pubs:
        pubs = yaml.safe_load(pub_path.read_text(encoding="utf-8")) or []
        pubs = [normalize_publication(p) for p in pubs]
        pub_path.write_text(
            yaml.safe_dump(pubs, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        empty_authors = sum(1 for p in pubs if not (p.get("authors") or "").strip())
        print(f"Cleaned {len(pubs)} publications ({empty_authors} without authors) -> {pub_path}")

    if not args.skip_talks:
        talks = yaml.safe_load(talk_path.read_text(encoding="utf-8")) or []
        talks = [normalize_talk(t) for t in talks]
        talk_path.write_text(
            yaml.safe_dump(talks, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        placeholders = sum(1 for t in talks if t.get("placeholder"))
        print(f"Cleaned {len(talks)} talks ({placeholders} placeholders flagged) -> {talk_path}")


if __name__ == "__main__":
    main()
