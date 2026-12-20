from readalign import Numerals, WordMatch

from readaloudkit import (
    Elisions,
    ReadingFallback,
    RecognizerQuirks,
    SpokenLineTracker,
    SpokenWords,
    WordCheck,
    WordTokenizer,
)

CORRECT, CLOSE, WRONG = WordCheck.CORRECT, WordCheck.CLOSE, WordCheck.WRONG


def tracker(line: str, fallback: ReadingFallback | None) -> SpokenLineTracker:
    return SpokenLineTracker(
        lines=[line],
        quirks=RecognizerQuirks.none,
        elisions=Elisions.none,
        tokenizer=WordTokenizer(""),
        numerals=None,
        fallback=fallback,
    )


def never(_index: int, _written: str, _heard: str) -> bool:
    return False


def test_the_fallback_credits_only_a_word_aligned_with_the_printed_one() -> None:
    fallback = ReadingFallback(
        quirks=RecognizerQuirks.none,
        numerals=None,
        accepts=lambda index, written, heard: (index, written, heard) == (1, "Helena", "Elena"),
    )
    lenient = tracker("Hola Helena", fallback)

    assert lenient.progress("Hola Elena").is_complete
    assert not lenient.progress("Hola").is_complete
    assert not lenient.progress("Elena").is_complete
    assert not lenient.progress("Hola Helen").is_complete


def test_a_reading_complete_at_first_is_not_compared_again() -> None:
    asked: list[str] = []

    def accepts(_index: int, written: str, _heard: str) -> bool:
        asked.append(written)
        return True

    lenient = tracker("Hola Helena", ReadingFallback(RecognizerQuirks.none, None, accepts))

    assert lenient.progress("hola helena").is_complete
    assert asked == []


def test_the_fallback_hears_with_its_own_quirks_and_numerals() -> None:
    fallback = ReadingFallback(RecognizerQuirks({"quay": ["key"]}), Numerals("eng"), never)
    line = "twelve boats by the quay"

    assert tracker(line, None).progress("12 boats by the key").checks == [WRONG, CORRECT, CORRECT, CORRECT, WRONG]
    assert tracker(line, fallback).progress("12 boats by the key").is_complete


def test_a_near_miss_the_fallback_refuses_stays_close() -> None:
    checks = tracker("Hola Helena", ReadingFallback(RecognizerQuirks.none, None, never)).progress("Hola Elena").checks

    assert checks == [CORRECT, CLOSE]


def test_the_fallback_leaves_the_corrected_transcript_alone() -> None:
    fallback = ReadingFallback(RecognizerQuirks({"quay": ["key"]}), None, never)

    assert tracker("by the quay", fallback).corrected("by the key") == "by the key"


def test_refining_keeps_accepted_pairs_and_realigns_the_gaps_between_them() -> None:
    expected = ["the", "quay", "was", "grey"]
    heard = ["the", "key", "was", "gray"]
    first = SpokenWords.check(
        expected=expected, heard=heard, quirks=RecognizerQuirks.none, elisions=Elisions.none, numerals=None
    )

    second = first.refined(
        expected=expected,
        heard=heard,
        quirks=RecognizerQuirks({"quay": ["key"]}),
        elisions=Elisions.none,
        numerals=None,
    )

    assert first.pairs == {0: 0, 2: 2}
    assert second.matches == [WordMatch(range(index, index + 1), range(index, index + 1)) for index in range(4)]
    assert second.pairs == {0: 0, 1: 1, 2: 2}


def test_refining_never_reuses_a_heard_word_already_accepted() -> None:
    expected = ["red", "read"]
    heard = ["red"]
    first = SpokenWords.check(
        expected=expected, heard=heard, quirks=RecognizerQuirks.none, elisions=Elisions.none, numerals=None
    )

    second = first.refined(
        expected=expected,
        heard=heard,
        quirks=RecognizerQuirks({"read": ["red"]}),
        elisions=Elisions.none,
        numerals=None,
    )

    assert second == first
