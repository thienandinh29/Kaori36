"""Clip selection from existing recogniser output (step 5.12)."""

from app.speaking.pronunciation_replay import Replay, candidate


def test_replay_uses_the_least_certain_playable_word_and_bounds_its_context() -> None:
    words = [
        {"word": "sure", "start": 0, "end": 0.1, "probability": 0.5},
        {"word": "outside", "start": 0.9, "end": 1.2, "probability": 0.1},
        {"word": "...", "start": 0.1, "end": 0.2, "probability": 0.1},
        {"word": "legacy", "start": 0.1, "end": 0.2},
        {"word": "reversed", "start": 0.3, "end": 0.2, "probability": 0.1},
        {"word": "least", "start": 0.4, "end": 0.7, "probability": 0.3},
        {"word": "tie", "start": 0.7, "end": 0.9, "probability": 0.3},
        {"word": "uncertain", "start": 0.7, "end": 0.9, "probability": 0.4},
    ]
    assert candidate({"words": words}, 1) == Replay(0.3, "least", 0, 1)
    assert candidate({"words": words[:5]}, 1) is None
    assert candidate({"text": "legacy transcript"}, 1) is None
