"""Grammar and vocabulary checks on a Speaking transcript (specs/speaking/step-5.3.md, 5.3a).

Code only, on our own machines: the Writing pipeline's tools run on the transcript, so nothing is
sent to a model provider. Grammar flags on speech are hints, never evidence: spoken grammar is not
written grammar, and the recogniser may have mis-heard or "corrected" the learner. A suggestion
that only adds an ending (-s, -es, -ed, -d) is kept apart as a possibly missing ending, never as a
grammar error: it may be pronunciation, grammar or the recogniser.
"""

import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from spacy.lang.en.stop_words import STOP_WORDS

from app.lessons.graded import WordIndex
from app.speaking.measures import SHORT_ANSWER_SECONDS, is_filler
from app.writing import guardrails
from app.writing.analysis import words as split_words
from app.writing.descriptor_features import mtld, word_levels
from app.writing.error_map import ErrorMap
from app.writing.grammar import Annotator, Issue, analyse_grammar
from app.writing.languagetool import Match

HINT_CATEGORIES = {
    "GRAMMAR": "grammar",
    "CONFUSED_WORDS": "word",
}  # spelling, casing, punctuation: no
ENDINGS = ("s", "es", "ed", "d")
MAX_REPEAT_WORDS = 4  # a repeated phrase of up to this many words
MAX_REPEATS = 10
_NOT_WORD = re.compile(r"[^\w']+")
MAX_HINTS = 10
TOP_REPEATED = 5
MIN_REPEATS = 3


def ending_only(original: str, suggestion: str | None) -> bool:
    """Whether the suggestion only adds an ending (go -> goes, cat -> cats, walk -> walked)."""
    if not suggestion:
        return False
    a, b = original.strip().lower(), suggestion.strip().lower()
    if not a or not b or " " in a or " " in b or a == b:
        return False
    if b.startswith(a) and b[len(a) :] in ENDINGS:
        return True
    return a.endswith("y") and b in (a[:-1] + "ies", a[:-1] + "ied")


def _tokens(text: str) -> list[str]:
    """Lower-case words without punctuation (the recogniser adds commas and full stops)."""
    return [t for t in (_NOT_WORD.sub("", w.lower()) for w in text.split()) if t]


def is_repeat(text: str, suggestion: str | None) -> bool:
    """Whether the words are one phrase said twice in a row ("for much for much" -> "for much"):
    hesitation in speech, counted apart from grammar."""
    words = _tokens(text)
    if suggestion is not None:
        once = _tokens(suggestion)
        return bool(once) and words == once + once
    half = len(words) // 2
    return half > 0 and len(words) % 2 == 0 and words[:half] == words[half:]


def _norm_tokens(words: Sequence[Mapping[str, Any]]) -> list[str]:
    return [_NOT_WORD.sub("", str(w["word"]).lower()) for w in words]


def find_repeats(tokens: Sequence[str]) -> list[tuple[int, int]]:
    """(start, length) of each phrase of 1 to MAX_REPEAT_WORDS words said twice in a row; the
    longest phrase wins and a word is in at most one repeat. All-filler repeats are left out."""
    found: list[tuple[int, int]] = []
    i = 0
    while i < len(tokens):
        step = 1
        for n in range(MAX_REPEAT_WORDS, 0, -1):
            first, second = tokens[i : i + n], tokens[i + n : i + 2 * n]
            if (
                len(second) == n
                and list(first) == list(second)
                and all(first)
                and not all(is_filler(t) for t in first)
            ):
                found.append((i, n))
                step = 2 * n
                break
        i += step
    return found


def _small_change(a: str, b: str) -> bool:
    """Whether two different words are one small slip apart: a/an, an ending, or one letter."""
    if {a, b} == {"a", "an"} or ending_only(a, b) or ending_only(b, a):
        return True
    if len(a) < 3 or len(b) < 3 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    short, long = sorted((a, b), key=len)
    return any(long[:k] + long[k + 1 :] == short for k in range(len(long)))


def find_repairs(tokens: Sequence[str]) -> list[tuple[int, int]]:
    """(start, length) of each phrase of 2 to MAX_REPEAT_WORDS words said again straight away with
    one small change ("in a hour, in an hour"): the speaker corrected themselves, so the first
    version is not an error to point at."""
    found: list[tuple[int, int]] = []
    i = 0
    while i < len(tokens):
        step = 1
        for n in range(MAX_REPEAT_WORDS, 1, -1):
            first, second = tokens[i : i + n], tokens[i + n : i + 2 * n]
            if len(second) != n or not all(first) or not all(second):
                continue
            differing = [(a, b) for a, b in zip(first, second, strict=True) if a != b]
            if len(differing) == 1 and _small_change(*differing[0]):
                found.append((i, n))
                step = 2 * n
                break
        i += step
    return found


def repeats(words: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Phrases said twice in a row, found in the transcript's own words, with their time. A repeat
    is a hesitation, not an error: a count, never a hint."""
    tokens = _norm_tokens(words)
    return [
        {
            "text": " ".join(str(w["word"]).strip(".,;:?!") for w in words[i : i + n]),
            "start_s": round(float(words[i]["start"]), 2),
            "end_s": round(float(words[i + 2 * n - 1]["end"]), 2),
        }
        for i, n in find_repeats(tokens)
    ][:MAX_REPEATS]


def quote_hesitation(text: str) -> tuple[list[str], bool, bool]:
    """For a quoted phrase: its words, whether it holds an exact repeat, whether it holds a
    self-correction. Words are lower-case without punctuation."""
    tokens = [t for t in (_NOT_WORD.sub("", w.lower()) for w in text.split()) if t]
    return tokens, bool(find_repeats(tokens)), bool(find_repairs(tokens))


def without_repeats(tokens: Sequence[str]) -> list[str]:
    """The words with the first copy of every repeated phrase taken out."""
    drop = {k for i, n in find_repeats(tokens) for k in range(i, i + n)}
    return [t for k, t in enumerate(tokens) if k not in drop]


def hesitations(words: Sequence[Mapping[str, Any]]) -> dict[str, list[str]]:
    """What the speaker repeated and corrected, as text, for the model to leave alone."""
    tokens = _norm_tokens(words)
    plain = [str(w["word"]).strip(".,;:?!") for w in words]
    return {
        "repeats": [" ".join(plain[i : i + n]) for i, n in find_repeats(tokens)][:MAX_REPEATS],
        "corrections": [
            f"{' '.join(plain[i : i + n])} -> {' '.join(plain[i + n : i + 2 * n])}"
            for i, n in find_repairs(tokens)
        ][:MAX_REPEATS],
    }


def spans(texts: Sequence[str]) -> list[tuple[int, int]]:
    """Character spans of the words in their space-joined text (how the transcript text is made)."""
    out, pos = [], 0
    for t in texts:
        out.append((pos, pos + len(t)))
        pos += len(t) + 1
    return out


def seconds_of(
    words: Sequence[Mapping[str, Any]], start: int, end: int
) -> tuple[float, float] | None:
    """The seconds covered by characters [start, end) of the transcript, by the words they touch."""
    touched = [
        w
        for w, (a, b) in zip(words, spans([str(w["word"]) for w in words]), strict=True)
        if a < end and start < b
    ]
    if not touched:
        return None
    return round(float(touched[0]["start"]), 2), round(float(touched[-1]["end"]), 2)


def hints(issues: Sequence[Issue], words: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i in sorted(issues, key=lambda i: i.start):
        kind = HINT_CATEGORIES.get(i.category)
        if kind is None or is_repeat(i.text, i.suggestion):  # a repeat is counted, not hinted
            continue
        if kind == "grammar" and ending_only(i.text, i.suggestion):
            kind = "ending"
        when = seconds_of(words, i.start, i.end)
        out.append(
            {
                "kind": kind,
                "text": i.text,
                "suggestion": i.suggestion,
                "message_en": i.message_en,
                "rule_id": i.rule_id,
                "errant_type": i.errant_type,
                "start_s": None if when is None else when[0],
                "end_s": None if when is None else when[1],
            }
        )
    return out[:MAX_HINTS]


def vocabulary(text: str, index: WordIndex) -> dict[str, Any]:
    """Numbers about the words, fillers left out: diversity, share above B1, unknown, repeats."""
    tokens = [w for w in split_words(text) if not is_filler(w)]
    levels = word_levels(" ".join(tokens), index)
    content = Counter(w.lower() for w in tokens if w.lower() not in STOP_WORDS and len(w) > 2)
    return {
        "words": len(tokens),
        "mtld": mtld(tokens),
        "beyond_b1_share": levels.beyond_basic_share,
        "unknown_share": levels.unknown_share,
        "repeated": [{"word": w, "count": n} for w, n in content.most_common() if n >= MIN_REPEATS][
            :TOP_REPEATED
        ],
    }


def guard(text: str, question: str, templates: Sequence[str]) -> dict[str, Any]:
    """The memorised-phrase, repeated-run and question-word checks of Writing step 2.7."""
    g = guardrails.check(text, question, templates)
    return {
        "templates": g.templates,
        "template_words": g.template_words,
        "repeated_words": g.repeated_words,
        "repeated_sentences": g.repeated_sentences,
        "prompt_overlap": g.prompt_overlap,
        "off_topic": g.off_topic,
    }


@dataclass(frozen=True)
class LanguageStep:
    """What the worker needs, loaded once: the Writing grammar step's tools and the word list."""

    nlp: Any
    annotator: Annotator
    error_map: ErrorMap
    index: WordIndex
    templates: tuple[str, ...]
    matches: Callable[[str], list[Match]] | None  # None: LanguageTool is not configured

    def analyse(
        self, transcript: Mapping[str, Any], question: str, measures: Mapping[str, Any]
    ) -> dict[str, Any]:
        text = " ".join(
            str(w["word"]) for w in transcript.get("words", []) if not is_filler(str(w["word"]))
        )
        if not text or measures.get("speaking_seconds", 0) < SHORT_ANSWER_SECONDS:
            return {"skipped": "short"}
        result: dict[str, Any] = {
            "skipped": None,
            "guard": guard(text, question, self.templates),
            "vocabulary": vocabulary(text, self.index),
            "repeats": repeats(transcript.get("words", [])),
            "hints": None,
        }
        if self.matches is not None:
            # the matches are of the transcript as the recogniser wrote it, fillers included,
            # so that their offsets are the words' offsets
            full = " ".join(str(w["word"]) for w in transcript["words"])
            found = analyse_grammar(
                full, self.matches(full), self.nlp, self.annotator, self.error_map
            )
            result["hints"] = hints(found.issues, transcript["words"])
        return result


def build_step(settings: Any, grammar: Any) -> LanguageStep:
    """The language step from the Writing grammar step's tools and the word and phrase lists
    (the worker and the SPK-001 feature command build it the same way)."""
    from app.lessons.graded import build_index
    from app.vocabulary.wordlist import load_wordlist
    from app.writing import guardrails

    authored = load_wordlist(settings.vocab_dir / "core-seed.yaml")
    return LanguageStep(
        nlp=grammar.nlp,
        annotator=grammar.annotator,
        error_map=grammar.error_map,
        index=build_index(
            settings.vocab_imported_dir / "forms.yaml",
            [(w.lemma, w.level) for w in authored.words],
        ),
        templates=guardrails.load_templates(settings.writing_dir / "templates.yaml"),
        matches=grammar.client.matches if grammar.client is not None else None,
    )
