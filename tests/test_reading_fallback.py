from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

import pytest
from readalign import Numerals, WordMatch

from readaloudkit import (
    Elisions,
    ReadingFallback,
    RecognizerQuirks,
    SpokenLineTracker,
    SpokenWords,
    WordCheck,
    WordTokenizer,
    spoken_line_tracker,
)
from tests.corpus import QuirkTable, each, load, quirks

CORRECT, CLOSE, WRONG = WordCheck.CORRECT, WordCheck.CLOSE, WordCheck.WRONG
WRITTEN = load("tracker_tests.yaml", "tests", "corrections", "fallbacks")


@dataclass(frozen=True)
class GapCase:
    printed: int
    spoken: int
    expected: list[str]
    heard: list[str]
    matches: list[list[int]]
    accept: list[int]

    def gap(self) -> ReadingFallback.Gap:
        return ReadingFallback.Gap(
            expected=dict(enumerate(self.expected, start=self.printed)),
            heard=dict(enumerate(self.heard, start=self.spoken)),
            matches=[
                WordMatch(range(first, stop), range(heard_first, heard_stop))
                for first, stop, heard_first, heard_stop in self.matches
            ],
        )


@dataclass(frozen=True)
class FallbackCase:
    name: str
    line: str
    heard: str
    gaps: list[dict[str, Any]]
    checks: list[str]
    quirks: QuirkTable | None = None


def credits_nothing(_gap: ReadingFallback.Gap) -> set[int]:
    return set()


def fallback(
    accepted: Callable[[ReadingFallback.Gap], set[int]] = credits_nothing,
    quirks: RecognizerQuirks = RecognizerQuirks.none,
    numerals: Numerals | None = None,
) -> ReadingFallback:
    return ReadingFallback(quirks=quirks, numerals=numerals, accepted=accepted)


def tracker(line: str, second: ReadingFallback | None, elisions: Elisions = Elisions.none) -> SpokenLineTracker:
    return SpokenLineTracker(
        lines=[line],
        quirks=RecognizerQuirks.none,
        elisions=elisions,
        tokenizer=WordTokenizer("’"),
        numerals=None,
        fallback=second,
    )


@each(FallbackCase, WRITTEN["fallbacks"])
def test_asks_about_the_gaps_the_case_names(case: FallbackCase) -> None:
    wanted = [GapCase(**gap) for gap in case.gaps]
    answers = iter(wanted)
    asked: list[ReadingFallback.Gap] = []

    def accepted(gap: ReadingFallback.Gap) -> set[int]:
        asked.append(gap)
        return set(next(answers).accept)

    checks = tracker(case.line, fallback(accepted, quirks(case.quirks))).progress(case.heard).checks

    assert asked == [gap.gap() for gap in wanted]
    assert [check.value for check in checks] == case.checks


def test_a_complete_reading_is_not_compared_again(monkeypatch: pytest.MonkeyPatch) -> None:
    def compared_again(*_given: object, **_named: object) -> list[WordCheck]:
        pytest.fail("a complete reading was compared again")

    monkeypatch.setattr(spoken_line_tracker, "fallback_checks", compared_again)

    assert tracker("by the quay", fallback()).progress("by the quay").is_complete


def test_the_fallback_hears_with_its_own_quirks_and_numerals() -> None:
    line = "twelve boats by the quay"
    second = fallback(quirks=RecognizerQuirks({"quay": ["key"]}), numerals=Numerals("eng"))

    assert tracker(line, None).progress("12 boats by the key").checks == [WRONG, CORRECT, CORRECT, CORRECT, WRONG]
    assert tracker(line, second).progress("12 boats by the key").is_complete


def test_the_fallback_credits_an_elision_its_quirks_bring_into_line() -> None:
    elisions = Elisions({"o’er": ["over"]})
    line = "quay o’er bright lantern"
    heard = "brigh lanter key over"

    assert tracker(line, None, elisions).progress(heard).checks == [WRONG, WRONG, CLOSE, CLOSE]
    second = fallback(quirks=RecognizerQuirks({"quay": ["key"]}))
    assert tracker(line, second, elisions).progress(heard).checks == [CORRECT, CORRECT, WRONG, WRONG]


def test_printed_words_heard_as_another_number_of_words_are_not_close() -> None:
    asked: list[Iterable[WordMatch]] = []

    def accepted(gap: ReadingFallback.Gap) -> set[int]:
        asked.append(gap.matches)
        return set()

    checks = tracker("we under stand", fallback(accepted)).progress("we undrstand").checks

    assert asked == [[WordMatch(range(1, 3), range(1, 2))]]
    assert checks == [CORRECT, WRONG, WRONG]


def test_the_fallback_leaves_the_corrected_transcript_alone() -> None:
    second = fallback(quirks=RecognizerQuirks({"quay": ["key"]}))

    assert tracker("by the quay", second).corrected("by the key") == "by the key"


def refined(expected: list[str], heard: list[str], second: RecognizerQuirks) -> SpokenWords.Check:
    first = SpokenWords.check(
        expected=expected, heard=heard, quirks=RecognizerQuirks.none, elisions=Elisions.none, numerals=None
    )
    return first.refined(expected=expected, heard=heard, quirks=second, elisions=Elisions.none, numerals=None)


def test_refining_keeps_accepted_pairs_and_realigns_the_gaps_between_them() -> None:
    second = refined(["the", "quay", "was", "grey"], ["the", "key", "was", "gray"], RecognizerQuirks({"quay": ["key"]}))

    assert second.matches == [WordMatch(range(index, index + 1), range(index, index + 1)) for index in range(4)]
    assert second.pairs == {0: 0, 1: 1, 2: 2}


def test_refining_never_reuses_a_heard_word_already_accepted() -> None:
    second = refined(["red", "read"], ["red"], RecognizerQuirks({"read": ["red"]}))

    assert second.pairs == {0: 0}


def test_a_near_miss_at_the_start_of_a_gap_is_allowed_after_the_word_before_the_gap() -> None:
    table = RecognizerQuirks({"boat": [RecognizerQuirks.Allowance("boats", after="one")]})

    assert refined(["one", "boat"], ["one", "boats"], table).pairs == {0: 0, 1: 1}
    assert refined(["won", "boat"], ["won", "boats"], table).pairs == {0: 0}


def test_a_gap_that_opens_the_text_follows_no_word_not_the_last_one() -> None:
    table = RecognizerQuirks({"boat": [RecognizerQuirks.Allowance("boats", after="shore")]})

    assert refined(["boat", "by", "shore"], ["boats", "by", "shore"], table).pairs == {1: 1, 2: 2}
