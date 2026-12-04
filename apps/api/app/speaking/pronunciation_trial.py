"""Owner-confirmed original speech, aligned locally for an experimental aggregate."""

import io
import math
import re
import urllib.error
import wave
from collections.abc import Callable, Mapping, Sequence
from typing import Any, NamedTuple
from uuid import uuid4

import psycopg
from psycopg.types.json import Jsonb

from app.pronunciation.analysis import Score
from app.pronunciation.word import closeness, model_phones, phones_from_ipa

CONSENT = "speaking-pronunciation-trial-v1"
WORD = re.compile(r"[a-z][a-z'-]{0,39}")
EDGE = '.,!?;:()"“”'
MAX_WORDS = 12
MAX_SECONDS = 6.0
Phonemize = Callable[[Sequence[str]], Mapping[str, str]]


class Span(NamedTuple):
    word: str
    start: float
    end: float


def spans(transcript: Mapping[str, Any], seconds: float) -> list[Span | None]:
    out: list[Span | None] = []
    for row in transcript.get("words", []):
        word = row["word"].strip().strip(EDGE).lower().replace("\u2019", "'")
        start, end = row["start"], row["end"]
        if WORD.fullmatch(word) and 0 <= start < end <= seconds and end - start <= MAX_SECONDS:
            out.append(Span(word, start, end))
        else:
            out.append(None)
    return out


def groups(words: Sequence[Span | None], expected: Mapping[str, list[str]]) -> list[list[Span]]:
    out: list[list[Span]] = []
    current: list[Span] = []
    for word in words:
        if current and (
            word is None
            or word.word not in expected
            or len(current) >= MAX_WORDS
            or word.start < current[-1].end
            or word.end - current[0].start > MAX_SECONDS
        ):
            out.append(current)
            current = []
        if word is not None and word.word in expected:
            current.append(word)
    if current:
        out.append(current)
    return out


def analyse(
    audio: bytes,
    transcript: Mapping[str, Any],
    phonemize: Phonemize,
    score: Score,
    vocabulary: set[str],
) -> dict[str, int]:
    counts = {"words": 0, "phones": 0, "sum": 0}
    with wave.open(io.BytesIO(audio)) as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, 16000):
            return counts
        words = spans(transcript, source.getnframes() / 16000)
        unique = sorted({w.word for w in words if w is not None})
        expected = {
            word: phones
            for word, ipa in phonemize(unique).items()
            if (phones := model_phones(phones_from_ipa(ipa))) and set(phones) <= vocabulary
        }
        for group in groups(words, expected):
            phones = [phone for w in group for phone in expected[w.word]]
            if len(phones) > 200:
                continue
            start, end = round(group[0].start * 16000), round(group[-1].end * 16000)
            source.setpos(start)
            packet = io.BytesIO()
            with wave.open(packet, "wb") as target:
                target.setparams(source.getparams())
                target.writeframes(source.readframes(end - start))
            try:
                aligned = score(packet.getvalue(), phones)["phones"]
            except OSError as exc:
                if isinstance(exc, urllib.error.HTTPError) and exc.code == 422:
                    continue
                if counts["phones"]:
                    break  # keep measured coverage if the service stops responding mid-answer
                raise
            if [p["phone"] for p in aligned] != phones:
                continue
            gop = [float(p["gop"]) for p in aligned]
            if not all(math.isfinite(g) for g in gop):
                continue
            counts["sum"] += sum(closeness(min(0.0, g)) for g in gop)
            counts["phones"] += len(gop)
            counts["words"] += len(group)
    return counts


def summary(rows: Sequence[Any], available: bool) -> dict[str, Any]:
    scored = [r[4] for r in rows if r[1] == "done" and r[4]]
    phones = sum(r["phones"] for r in scored)
    return {
        "available": available,
        "consent": CONSENT,
        "average": round(sum(r["sum"] for r in scored) / phones, 1) if phones else None,
        "recorded": len(rows),
        "scored": len(scored),
        "words": sum(r["words"] for r in scored),
        "transcribed_words": sum(r[3] for r in rows),
        "phones": phones,
        "answers": [
            {"id": str(key), "status": status, "eligible": eligible}
            for key, status, eligible, _, _ in rows
        ],
    }


def requeue(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "update speaking_answers set pronunciation_trial_status='queued', "
            "pronunciation_trial_claim=null where pronunciation_trial_status='working'"
        )


def process_next(
    database_url: str, phonemize: Phonemize, score: Score, vocabulary: set[str]
) -> bool:
    claim = uuid4()
    with psycopg.connect(database_url) as conn:
        row = conn.execute(
            "select id from speaking_answers where pronunciation_trial_status='queued' "
            "order by recorded_at, id limit 1 for update skip locked"
        ).fetchone()
        if row is None:
            return False
        answer = row[0]
        conn.execute(
            "update speaking_answers set pronunciation_trial_status='working', "
            "pronunciation_trial_claim=%s where id=%s",
            (claim, answer),
        )
        data = conn.execute(
            "select audio, transcript from speaking_answers where id=%s and audio is not null "
            "and (delete_after is null or delete_after > now())",
            (answer,),
        ).fetchone()
    result = None
    status = "unscored"
    if data:
        try:
            result = analyse(bytes(data[0]), data[1], phonemize, score, vocabulary)
            status = "done" if result["phones"] else "unscored"
        except (OSError, ValueError, KeyError, TypeError, EOFError, wave.Error):
            status = "failed"
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "update speaking_answers set pronunciation_trial_status=case when audio is not null "
            "and (delete_after is null or delete_after > now()) then %s else 'unscored' end, "
            "pronunciation_trial_result=case when audio is not null "
            "and (delete_after is null or delete_after > now()) then %s::jsonb else null end, "
            "pronunciation_trial_claim=null where id=%s and pronunciation_trial_claim=%s",
            (status, Jsonb(result) if result is not None else None, answer, claim),
        )
    return True
