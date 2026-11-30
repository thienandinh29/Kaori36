"""What plain code can measure in an essay (specs/writing/step-2.1.md). Pure functions, no model.

Counting rules: a word is a run of letters, digits, apostrophes or hyphens that contains a letter
or a digit (so "don't", "well-known" and "2025" are one word each); sentences end at ., ! or ?
followed by space or the end; paragraphs are separated by blank lines, or by single newlines after
sentence-ending punctuation when the essay has no blank lines.
"""

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

TASK_MIN_WORDS = {1: 150, 2: 250}
_WORD = re.compile("[A-Za-z0-9][A-Za-z0-9'\u2019-]*")
_SENTENCE_END = re.compile('(?<=[.!?])["\u201d\u2019)]*\\s+')
_PARAGRAPH = re.compile(r"\r?\n(?:[ \t]*\r?\n)+")
_LINE_BREAK = re.compile(r"\r?\n")
_SENTENCE_CLOSE = re.compile(r'[.!?]["\u201d\u2019\')\]]*$')


def words(text: str) -> list[str]:
    return _WORD.findall(text)


def sentences(text: str) -> list[str]:
    flat = " ".join(text.split())
    return [s for s in _SENTENCE_END.split(flat) if words(s)]


def paragraphs(text: str) -> list[str]:
    """Split an essay into paragraphs, matching `paragraphsOf` in `apps/web/lib/english/writing.ts`.

    Blank lines always win. Without blank lines, a single newline after sentence-ending punctuation
    starts a new paragraph while mid-sentence line wraps stay in the same paragraph. Each returned
    paragraph is a trimmed slice of `text`.
    """
    trimmed = text.strip()
    if not words(trimmed):
        return []
    if _PARAGRAPH.search(trimmed):
        return [p.strip() for p in _PARAGRAPH.split(trimmed) if words(p)]
    if "\n" not in trimmed and "\r" not in trimmed:
        return [trimmed]
    spans: list[tuple[int, int]] = []
    pos = 0
    for m in _LINE_BREAK.finditer(trimmed):
        spans.append((pos, m.start()))
        pos = m.end()
    spans.append((pos, len(trimmed)))
    groups: list[tuple[int, int]] = []
    for start, end in spans:
        line = trimmed[start:end].strip()
        if not words(line):
            continue
        if not groups:
            groups.append((start, end))
            continue
        prev_start, prev_end = groups[-1]
        if _SENTENCE_CLOSE.search(trimmed[prev_start:prev_end].rstrip()):
            groups.append((start, end))
        else:
            groups[-1] = (prev_start, end)
    return [trimmed[s:e].strip() for s, e in groups]


def load_linking_words(path: Path) -> dict[str, tuple[str, ...]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {group: tuple(str(w).lower() for w in items) for group, items in raw.items()}


def linking_found(text: str, linking: Mapping[str, Sequence[str]]) -> dict[str, dict[str, int]]:
    """Linking words used, by function, with counts; whole words or phrases, ignoring case."""
    lowered = " ".join(text.lower().replace("\u2019", "'").split())
    found: dict[str, dict[str, int]] = {}
    for group, items in linking.items():
        for item in items:
            n = len(re.findall(rf"(?<![a-z']){re.escape(item)}(?![a-z'])", lowered))
            if n:
                found.setdefault(group, {})[item] = n
    return found


@dataclass(frozen=True)
class Analysis:
    words: int
    sentences: int
    paragraphs: int
    min_words: int
    long_enough: bool
    avg_sentence_words: float
    longest_sentence_words: int
    linking: dict[str, dict[str, int]] = field(default_factory=dict)
    linking_groups_used: int = 0

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


def analyse(
    text: str,
    task: int,
    linking: Mapping[str, Sequence[str]],
    *,
    sentence_texts: Sequence[str] | None = None,
) -> Analysis:
    """Plain measures. `sentence_texts`: sentences from spaCy (step 2.2), else split by a regex."""
    text = unicodedata.normalize("NFC", text)
    split = sentences(text) if sentence_texts is None else sentence_texts
    lengths = [len(words(s)) for s in split if words(s)]
    n_words = len(words(text))
    found = linking_found(text, linking)
    return Analysis(
        words=n_words,
        sentences=len(lengths),
        paragraphs=len(paragraphs(text)),
        min_words=TASK_MIN_WORDS[task],
        long_enough=n_words >= TASK_MIN_WORDS[task],
        avg_sentence_words=round(sum(lengths) / len(lengths), 1) if lengths else 0.0,
        longest_sentence_words=max(lengths, default=0),
        linking=found,
        linking_groups_used=len(found),
    )
