"""Find a word worth replaying from stored ASR output (Speaking step 5.12)."""

from collections.abc import Mapping
from typing import Any, NamedTuple

UNCERTAIN_BELOW = 0.50
CONTEXT_SECONDS = 0.5
MAX_CLIPS = 3


class Replay(NamedTuple):
    probability: float
    word: str
    start: float
    end: float


def candidate(transcript: Mapping[str, Any], seconds: float) -> Replay | None:
    """Return the recogniser's least certain playable word, with context."""
    best = None
    for entry in transcript.get("words", []):
        word, start, end, probability = (
            entry.get(key) for key in ("word", "start", "end", "probability")
        )
        if not isinstance(word, str) or not any(c.isalpha() for c in word):
            continue
        if not all(type(n) in (int, float) for n in (start, end, probability)):
            continue
        if not (0 <= start < end <= seconds and 0 <= probability < UNCERTAIN_BELOW):
            continue
        if best is None or probability < best.probability:
            best = Replay(
                probability,
                word.strip(),
                round(max(0, start - CONTEXT_SECONDS), 3),
                round(min(seconds, end + CONTEXT_SECONDS), 3),
            )
    return best
