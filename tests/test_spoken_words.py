from dataclasses import dataclass
from unittest.mock import call, patch

from readalign import normalize

from readaloudkit import Elisions, RecognizerQuirks, SpokenLineTracker, SpokenWords, WordCheck, WordTokenizer
from tests.corpus import SONNETS_MARKS, QuirkTable, each, elisions, load, quirks

WRITTEN = load("spoken_words_tests.yaml", "tests", "faithful")


def test_matching_repeated_words_does_not_normalize_every_candidate_pair() -> None:
    table = RecognizerQuirks({"quay": ["key"]})
    for _ in range(2):
        with patch("readaloudkit.spoken_words.normalize", wraps=normalize) as normalized:
            checked = SpokenWords.check(
                expected=["quay"] * 8, heard=["key"] * 8, quirks=table, elisions=Elisions.none, numerals=None
            )
        assert checked.pairs == {index: index for index in range(8)}
        assert normalized.call_args_list.count(call("quayquay")) == 1


def test_long_joined_spellings_do_not_fill_the_cache() -> None:
    first, second = "quay" * 750, "port" * 750
    table = RecognizerQuirks({"quay": ["key"]})
    with (
        patch("readaloudkit.spoken_words.pair", return_value=[]) as align,
        patch("readaloudkit.spoken_words.normalize", wraps=normalize) as normalized,
    ):
        SpokenWords.check(expected=["quay"], heard=["key"], quirks=table, elisions=Elisions.none, numerals=None)
        equivalent = align.call_args.args[3]
        for _ in range(2):
            assert not equivalent(first, "key", None)
            assert not equivalent(second, "key", None)
            assert equivalent("quay", "key", None)
    assert normalized.call_args_list.count(call(first)) == 1
    assert normalized.call_args_list.count(call(second)) == 2
    assert normalized.call_args_list.count(call("key")) == 1


def test_overridden_allowances_still_pair_unlike_words() -> None:
    class Table(RecognizerQuirks):
        def allows(self, heard: str, written: str, after: str | None = None) -> bool:
            return (heard, written) == ("key", "quay")

    class Forms(Elisions):
        def full_forms(self, written: str) -> frozenset[str]:
            return frozenset({"key"}) if written == "quay" else frozenset()

    for table, forms in ((Table({}), Elisions.none), (RecognizerQuirks.none, Forms({}))):
        checked = SpokenWords.check(expected=["quay"], heard=["key"], quirks=table, elisions=forms, numerals=None)
        assert checked.pairs == {0: 0}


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
