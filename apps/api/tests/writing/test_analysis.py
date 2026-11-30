"""What plain code measures in an essay (specs/writing/step-2.1.md)."""

from pathlib import Path

import pytest

from app.writing.analysis import (
    analyse,
    linking_found,
    load_linking_words,
    paragraphs,
    sentences,
    words,
)
from app.writing.prompts import load_prompts

DATA = Path(__file__).resolve().parents[4] / "data" / "writing"
LINKING = load_linking_words(DATA / "linking-words.yaml")


@pytest.mark.parametrize(
    ("text", "n"),
    [
        ("I don't think so.", 4),
        ("I don\u2019t think so.", 4),  # a curly apostrophe typed on a phone
        ("A well-known fact.", 3),
        ("In 2025, 30% rose.", 4),
        ("— ... !", 0),
    ],
)
def test_counting_words(text: str, n: int) -> None:
    assert len(words(text)) == n


def test_sentences_and_paragraphs() -> None:
    text = "First point. Second point!\n\nIs it true? \n   \nYes"
    assert sentences(text) == ["First point.", "Second point!", "Is it true?", "Yes"]
    assert len(paragraphs(text)) == 3
    assert paragraphs("") == [] and sentences("") == []


def test_single_newline_paragraphs_and_wrapped_lines() -> None:
    from app.writing.rewrite import split_paragraphs

    single_enter = (
        "Plastic bags pollute rivers. I agree with a ban.\n"
        "First, wildlife is harmed by waste.\n"
        "Second, cloth bags are affordable.\n"
        "In conclusion, a ban is sensible"
    )
    assert len(paragraphs(single_enter)) == 4
    assert split_paragraphs(single_enter) == paragraphs(single_enter)

    # Blank lines take precedence over single newlines inside a paragraph.
    mixed = "Line one.\nLine two.\n\nParagraph two."
    assert paragraphs(mixed) == ["Line one.\nLine two.", "Paragraph two."]

    # Hard-wrapped mid-sentence lines (e.g. pasted from PDF) stay one exact-substring paragraph.
    wrapped = "Many people believe that\npublic transport is better\nthan private cars."
    assert paragraphs(wrapped) == [wrapped]

    # CRLF and an unpunctuated title line before a paragraph stay well-behaved.
    crlf = "First paragraph.\r\nSecond paragraph.\r\nThird paragraph."
    assert paragraphs(crlf) == ["First paragraph.", "Second paragraph.", "Third paragraph."]
    titled = "Plastic bag ban\nFirst, plastic bags pollute rivers.\nSecond, cloth bags last longer."
    assert len(paragraphs(titled)) == 2


def test_linking_words_are_whole_words_or_phrases() -> None:
    text = (
        "However, this is true. On the other hand, however small, thus... Howevering is not a word."
    )
    found = linking_found(text, LINKING)
    assert found["contrast"] == {"however": 2, "on the other hand": 1}
    assert found["cause_effect"] == {"thus": 1}
    assert "addition" not in found


def test_a_short_essay_is_flagged_and_a_long_one_is_not() -> None:
    short = analyse("Cities are busy. However, buses help.", 2, LINKING)
    assert short.words == 6 and short.sentences == 2 and not short.long_enough
    assert short.min_words == 250 and short.linking_groups_used == 1
    long_text = "\n\n".join(["This is a sentence with eight words in it."] * 32)
    long = analyse(long_text, 2, LINKING)
    assert long.words == 288 and long.long_enough and long.paragraphs == 32
    assert long.avg_sentence_words == 9.0 and long.longest_sentence_words == 9
    assert analyse("Words here.", 1, LINKING).min_words == 150


def test_the_prompts_and_linking_files_load() -> None:
    bank = load_prompts(DATA / "prompts.yaml")
    assert len([p for p in bank.prompts if p.task == 2]) >= 5
    assert len([p for p in bank.prompts if p.task == 1]) >= 4  # charts, step 2.5
    assert {"contrast", "addition", "conclusion"} <= set(LINKING)
