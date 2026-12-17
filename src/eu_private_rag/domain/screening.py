"""Find business secrets and turn a document into screened, safe text. Pure: no I/O."""

import re
from dataclasses import dataclass, field

from .policy import CATEGORY_ACTIONS, GLOSSARY, M_AND_A_TERMS, SECURITY_TERMS, Action

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
_MONTH_RE = "|".join(m.capitalize() for m in MONTHS)
_NUM = r"\d+(?:[.,]\d+)*"


@dataclass(frozen=True)
class Finding:
    start: int
    end: int
    category: str
    replacement: str

    @property
    def action(self) -> Action:
        return CATEGORY_ACTIONS[self.category]


@dataclass
class Segment:
    """A piece of screened text. 'original' is set only for generalised spans and must go to the vault."""
    text: str
    kind: str  # plain | generalised | blocked
    category: str = ""
    original: str = ""


@dataclass
class ScreenedDocument:
    segments: list[Segment] = field(default_factory=list)

    @property
    def safe_text(self) -> str:
        return "".join(s.text for s in self.segments)

    @property
    def originals(self) -> list[Segment]:
        return [s for s in self.segments if s.kind == "generalised"]

    @property
    def withheld_count(self) -> int:
        return sum(1 for s in self.segments if s.kind == "blocked")


def _quarter(month_name: str) -> str:
    return f"Q{MONTHS.index(month_name.lower()) // 3 + 1}"


def _regex_findings(text: str) -> list[Finding]:
    rules: list[tuple[str, str, object]] = [
        (rf"(?:€|EUR\s?)\s?{_NUM}(?:\s?(?:k|m|million|Mio|Mrd)\b\.?)?(?:\s?(?:per|/)\s?unit)?"
         rf"|{_NUM}\s?(?:(?:k|m|million|Mio)\b\.?)?\s?(?:€|EUR\b|euros?\b)", "pricing", "a confidential price"),
        (rf"\b{_NUM}\s?%", "margin", "a confidential percentage"),
        (rf"\b(?:on|by|from)?\s?\d{{1,2}}(?:st|nd|rd|th)?\.?\s(?:{_MONTH_RE})(?:\s\d{{4}})?"
         rf"|\b(?:on|by|from)?\s?(?:{_MONTH_RE})\s\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s\d{{4}})?", "roadmap_date", None),
        (rf"\b{_NUM}\s?(?:units|pieces|Stück|tonnes|tons)\b", "volume", "a confidential volume"),
        (r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "personal_email", "[contact email]"),
    ]
    found = []
    for pattern, category, replacement in rules:
        for m in re.finditer(pattern, text):
            span = m.group(0)
            lead = len(span) - len(span.lstrip())
            start, end = m.start() + lead, m.end()
            if replacement is None:  # date -> quarter
                month = next(mo for mo in MONTHS if mo in span.lower())
                prep = "in " if re.match(r"(?:on|by|from)\s", span.strip()) else ""
                replacement_text = f"{prep}{_quarter(month)}"
            else:
                replacement_text = replacement
            found.append(Finding(start, end, category, replacement_text))
    return found


def _glossary_findings(text: str) -> list[Finding]:
    found = []
    for term in sorted(GLOSSARY, key=len, reverse=True):
        category, replacement = GLOSSARY[term]
        for m in re.finditer(rf"\b{re.escape(term)}\b", text):
            found.append(Finding(m.start(), m.end(), category, replacement))
    return found


def detect(text: str) -> list[Finding]:
    """All span-level findings, overlaps resolved: longer span wins (glossary before shorter regex hits)."""
    candidates = sorted(_glossary_findings(text) + _regex_findings(text),
                        key=lambda f: (f.start, -(f.end - f.start)))
    kept: list[Finding] = []
    for f in candidates:
        if kept and f.start < kept[-1].end:
            continue
        kept.append(f)
    return kept


_SENTENCE_RE = re.compile(r".+?(?:[.!?](?=\s|$)|\n|$)", re.S)


def _blocked_category(sentence: str) -> str:
    lower = sentence.lower()
    if any(t in lower for t in M_AND_A_TERMS):
        return "m_and_a"
    if any(t in lower for t in SECURITY_TERMS):
        return "security"
    return ""


def screen(text: str) -> ScreenedDocument:
    """Strictest action wins: a sentence with M&A or security content is withheld entirely."""
    doc = ScreenedDocument()
    pos = 0
    for m in _SENTENCE_RE.finditer(text):
        if m.start() > pos:
            doc.segments.append(Segment(text[pos:m.start()], "plain"))
        sentence = m.group(0)
        blocked = _blocked_category(sentence)
        if blocked:
            lead = sentence[: len(sentence) - len(sentence.lstrip())]
            trailing = "\n" if sentence.endswith("\n") else ""
            label = {"m_and_a": "M&A / strategy", "security": "security internals"}[blocked]
            doc.segments.append(Segment(f"{lead}[withheld: {label}]{trailing}", "blocked", blocked))
        else:
            _append_generalised(doc, sentence)
        pos = m.end()
    if pos < len(text):
        doc.segments.append(Segment(text[pos:], "plain"))
    return doc


def _append_generalised(doc: ScreenedDocument, sentence: str) -> None:
    cursor = 0
    for f in detect(sentence):
        if f.start > cursor:
            doc.segments.append(Segment(sentence[cursor:f.start], "plain"))
        doc.segments.append(Segment(f.replacement, "generalised", f.category, sentence[f.start:f.end]))
        cursor = f.end
    if cursor < len(sentence):
        doc.segments.append(Segment(sentence[cursor:], "plain"))
