from dataclasses import dataclass

from readalign import Numerals

from readaloudkit import (
    Elisions,
    RecognizerQuirks,
    SpokenLineTracker,
    WordAttempt,
    WordCheck,
    WordReadingState,
    WordTokenizer,
)
from tests.corpus import SONNETS_MARKS, QuirkTable, each, elisions, load, quirks

WRITTEN = load("tracker_tests.yaml", "tests", "corrections", "fallbacks")
QUATRAIN = [
    "From fairest creatures we desire increase,",
    "That thereby beauty's rose might never die,",
    "But as the riper should by time decease,",
    "His tender heir might bear his memory:",
]


@dataclass(frozen=True)
class TrackerCase:
    name: str
    lines: list[str]
    interior_marks: str
    line_lengths: list[int]
    quirks: QuirkTable | None = None
    elisions: dict[str, list[str]] | None = None
    language: str | None = None
    heard: str | None = None
    checks: list[str] | None = None
    complete: bool | None = None
    all_wrong: bool | None = None
    attempts: list[dict[str, str]] | None = None
    untried: list[str] | None = None


@dataclass(frozen=True)
class CorrectionCase:
    name: str
    lines: list[str]
    interior_marks: str
    heard: str
    corrected: str
    quirks: QuirkTable | None = None
    elisions: dict[str, list[str]] | None = None


def plain_tracker(lines: list[str]) -> SpokenLineTracker:
    return SpokenLineTracker(
        lines=lines,
        quirks=RecognizerQuirks.none,
        elisions=Elisions.none,
        tokenizer=WordTokenizer(SONNETS_MARKS),
        numerals=None,
    )


@each(TrackerCase, WRITTEN["tests"])
def test_checks_the_reading(case: TrackerCase) -> None:
    tracker = SpokenLineTracker(
        lines=case.lines,
        quirks=quirks(case.quirks),
        elisions=elisions(case.elisions),
        tokenizer=WordTokenizer(case.interior_marks),
        numerals=Numerals(case.language) if case.language is not None else None,
    )

    assert tracker.line_lengths == case.line_lengths
    assert case.heard is not None or case.untried is not None, f"{case.name}: asserts nothing"
    if case.untried is not None:
        assert tracker.untried_word_states == [WordReadingState[state.upper()] for state in case.untried]
    if case.heard is None:
        return

    progress = tracker.progress(case.heard)

    assert [check.value for check in progress.checks] == case.checks
    assert progress.is_complete is case.complete
    assert progress.is_all_wrong is case.all_wrong
    if case.attempts is not None:
        assert tracker.attempts(progress) == [
            WordAttempt(word=attempt["word"], check=WordCheck(attempt["check"])) for attempt in case.attempts
        ]


@each(CorrectionCase, WRITTEN["corrections"])
def test_answers_with_the_table_applied(case: CorrectionCase) -> None:
    tracker = SpokenLineTracker(
        lines=case.lines,
        quirks=quirks(case.quirks),
        elisions=elisions(case.elisions),
        tokenizer=WordTokenizer(case.interior_marks),
        numerals=None,
    )

    assert tracker.corrected(case.heard) == case.corrected


def test_a_printed_word_heard_as_several_is_put_back_over_all_of_them() -> None:
    tracker = SpokenLineTracker(
        lines=["a long-liv’d lantern"],
        quirks=RecognizerQuirks({"long-liv’d": ["longlived"]}),
        elisions=Elisions.none,
        tokenizer=WordTokenizer(SONNETS_MARKS),
        numerals=None,
    )

    assert tracker.corrected("A long lived lantern!") == "A long-liv’d lantern!"


def test_a_number_heard_in_figures_is_left_for_the_reader_s_check() -> None:
    tracker = SpokenLineTracker(
        lines=["twelve dollars at the quay"],
        quirks=RecognizerQuirks({"quay": ["key"]}),
        elisions=Elisions.none,
        tokenizer=WordTokenizer(""),
        numerals=Numerals("eng"),
    )

    assert tracker.corrected("$12 at the key") == "$12 at the quay"


def test_the_states_come_back_apart_line_by_line() -> None:
    tracker = plain_tracker(QUATRAIN)

    states = tracker.progress(" ".join(QUATRAIN)).word_states

    assert [len(tracker.word_states(states, index)) for index in range(len(QUATRAIN))] == tracker.line_lengths
    assert tracker.word_states(states, len(QUATRAIN)) == []
    assert tracker.word_states(states, -1) == []


def test_a_line_of_states_is_cut_without_a_tracker_too() -> None:
    lines = ["Come in,", "sit down."]
    lengths = SpokenLineTracker.words_per_line(lines, WordTokenizer(""))
    states = [WordReadingState.SAID, WordReadingState.SAID, WordReadingState.CLOSE]

    assert lengths == [2, 2]
    assert SpokenLineTracker.line_word_states(states, 1, words_per_line=lengths) == [WordReadingState.CLOSE]


def test_a_check_shows_as_the_state_a_reader_sees() -> None:
    progress = SpokenLineTracker.Progress([WordCheck.CORRECT, WordCheck.CLOSE, WordCheck.WRONG])

    assert progress.word_states == [WordReadingState.SAID, WordReadingState.CLOSE, WordReadingState.MISSED]


def test_a_text_with_no_words_is_neither_complete_nor_all_wrong() -> None:
    progress = plain_tracker(["..."]).progress("hello")

    assert not progress.is_complete
    assert not progress.is_all_wrong


def test_a_tracker_keeps_what_it_was_made_with() -> None:
    tokenizer = WordTokenizer("-")
    listed = Elisions({"tatter’d": ["tattered"]})
    tracker = SpokenLineTracker(
        lines=["a tatter’d weed"],
        quirks=RecognizerQuirks.none,
        elisions=listed,
        tokenizer=tokenizer,
        numerals=None,
    )

    assert tracker.tokenizer == tokenizer
    assert tracker.elisions == Elisions({"TATTER'D": ["Tattered"]})
    assert tracker.elisions != Elisions.none
