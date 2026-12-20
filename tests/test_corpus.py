from typing import Any

import pytest

from tests.corpus import UnreadSectionsError, load, quirks
from tests.test_word_tokenizer import WordsCase


def test_a_key_no_runner_reads_fails_the_case() -> None:
    misspelt: dict[str, Any] = {
        "name": "a typo",
        "line": "rose",
        "interior_mark": "-",
        "interior_marks": "-",
        "words": ["rose"],
    }

    with pytest.raises(TypeError, match="interior_mark"):
        WordsCase(**misspelt)


def test_a_case_that_does_not_name_its_interior_marks_cannot_be_read() -> None:
    unnamed: dict[str, Any] = {"name": "no language", "line": "beauty's rose", "words": ["beauty's", "rose"]}

    with pytest.raises(TypeError, match="interior_marks"):
        WordsCase(**unnamed)


def test_a_key_no_runner_reads_fails_inside_an_allowance_too() -> None:
    with pytest.raises(TypeError, match="before"):
        quirks({"in sense": [{"heard": "incense", "before": "bring"}]})


def test_a_section_no_runner_reads_fails_the_case_file() -> None:
    with pytest.raises(UnreadSectionsError, match="corrections"):
        load("tracker_tests.yaml", "tests")
