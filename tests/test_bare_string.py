from collections.abc import Callable
from typing import Any

import pytest

from readaloudkit import Elisions, Passage, RecognizerQuirks, SpokenLineTracker, SpokenWords, WordTokenizer

ONE_STRING: Any = "quay"


def tracker() -> object:
    return SpokenLineTracker(
        lines="one line",
        quirks=RecognizerQuirks.none,
        elisions=Elisions.none,
        tokenizer=WordTokenizer(""),
        numerals=None,
    )


def check(expected: list[str], heard: list[str]) -> object:
    return SpokenWords.check(
        expected=expected, heard=heard, quirks=RecognizerQuirks.none, elisions=Elisions.none, numerals=None
    )


@pytest.mark.parametrize(
    ("made", "named"),
    [
        (tracker, "lines"),
        (lambda: SpokenLineTracker.words_per_line("one line", WordTokenizer("")), "lines"),
        (lambda: Passage(ONE_STRING), "lines"),
        (lambda: RecognizerQuirks({"quay": "key"}), "the allowances of 'quay'"),
        (lambda: Elisions({"o’er": "over"}), "the full forms of 'o’er'"),
        (lambda: check(ONE_STRING, ["quay"]), "expected"),
        (lambda: check(["quay"], ONE_STRING), "heard"),
    ],
    ids=["tracker", "words per line", "passage", "quirks", "elisions", "expected words", "heard words"],
)
def test_one_string_where_a_list_is_taken_is_refused_not_split_into_letters(
    made: Callable[[], object], named: str
) -> None:
    with pytest.raises(TypeError, match=f"^{named} takes a list"):
        made()
