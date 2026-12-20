from dataclasses import dataclass

from readaloudkit import Elisions, RecognizerQuirks, SpokenLineTracker, SpokenWords, WordCheck, WordTokenizer
from tests.corpus import SONNETS_MARKS, QuirkTable, each, elisions, load, quirks

WRITTEN = load("spoken_words_tests.yaml", "tests", "faithful")


@dataclass(frozen=True)
class SpokenWordsCase:
    name: str
    expected: list[str]
    heard: list[str]
    matches: list[dict[str, list[int]]]
    faithful: list[int]
    quirks: QuirkTable | None = None
    elisions: dict[str, list[str]] | None = None


@dataclass(frozen=True)
class FaithfulCase:
    name: str
    heard: str
    written: str
    faithful: bool
    elisions: dict[str, list[str]] | None = None


@each(SpokenWordsCase, WRITTEN["tests"])
def test_accepts_only_faithful_words(case: SpokenWordsCase) -> None:
    checked = SpokenWords.check(
        expected=case.expected,
        heard=case.heard,
        quirks=quirks(case.quirks),
        elisions=elisions(case.elisions),
        numerals=None,
    )

    assert [
        {"expected": [match.expected.start, match.expected.stop], "heard": [match.heard.start, match.heard.stop]}
        for match in checked.matches
    ] == case.matches
    assert checked.faithful == set(case.faithful)


@each(FaithfulCase, WRITTEN["faithful"])
def test_tells_a_faithful_spelling(case: FaithfulCase) -> None:
    faithful = SpokenLineTracker.is_faithful(case.heard, case.written, elisions=elisions(case.elisions), numerals=None)

    assert faithful is case.faithful


def test_the_tracker_credits_the_words_this_check_accepts() -> None:
    table = RecognizerQuirks({"heir": ["air"], "O": ["oh"]})
    tracker = SpokenLineTracker(
        lines=["O heir of love"],
        quirks=table,
        elisions=Elisions.none,
        tokenizer=WordTokenizer(SONNETS_MARKS),
        numerals=None,
    )

    progress = tracker.progress("oh air of dove")
    checked = SpokenWords.check(
        expected=["O", "heir", "of", "love"],
        heard=["oh", "air", "of", "dove"],
        quirks=table,
        elisions=Elisions.none,
        numerals=None,
    )

    credited = [index for index, check in enumerate(progress.checks) if check is WordCheck.CORRECT]
    assert credited == sorted(word for index in checked.faithful for word in checked.matches[index].expected)


def test_the_first_printed_word_follows_no_other_not_the_last_one() -> None:
    checked = SpokenWords.check(
        expected=["boat", "by", "shore"],
        heard=["boats", "by", "shore"],
        quirks=RecognizerQuirks({"boat": [RecognizerQuirks.Allowance("boats", after="shore")]}),
        elisions=Elisions.none,
        numerals=None,
    )

    assert checked.pairs == {1: 1, 2: 2}


def test_pairs_name_the_first_heard_word_of_each_accepted_written_word() -> None:
    checked = SpokenWords.check(
        expected=["what", "ever", "love"],
        heard=["whatever", "dove"],
        quirks=RecognizerQuirks.none,
        elisions=Elisions.none,
        numerals=None,
    )

    assert checked.pairs == {0: 0, 1: 0}
