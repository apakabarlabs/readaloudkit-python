from collections.abc import Callable, Iterator, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass

from readalign import Numerals, WordMatch

from .elisions import Elisions
from .recognizer_quirks import RecognizerQuirks
from .spoken_words import SpokenWords
from .word_states import WordCheck


class ReadingFallback:
    """A second comparison, made only after the strict reading has failed.

    It keeps every pair the first comparison accepted and lines up the gaps between them
    again with its own `quirks` and `numerals`. Each gap still left between accepted words
    is then given to `accepted`, once, and the printed indices it returns are credited.
    Indices outside the gap are ignored. A gap in which nothing was heard earns nothing,
    and `accepted` is not asked about it.
    """

    @dataclass(frozen=True)
    class Gap:
        """The words between two accepted ones.

        `expected` and `heard` hold the printed and the heard words by their index in the
        whole text and the whole transcript, counted from zero, in order. `matches` holds
        the pairs the aligner suggests inside the gap, by the same indices; a word it
        paired with nothing is in none.
        """

        expected: Mapping[int, str]
        heard: Mapping[int, str]
        matches: list[WordMatch]

    def __init__(
        self,
        *,
        quirks: RecognizerQuirks,
        numerals: Numerals | None,
        accepted: Callable[[Gap], AbstractSet[int]],
    ) -> None:
        self._quirks = quirks
        self._numerals = numerals
        self._accepted = accepted


def fallback_checks(
    fallback: ReadingFallback, *, expected: list[str], heard: list[str], elisions: Elisions, first: SpokenWords.Check
) -> list[WordCheck]:
    second = first.refined(
        expected=expected, heard=heard, quirks=fallback._quirks, elisions=elisions, numerals=fallback._numerals
    )
    checks = [WordCheck.WRONG] * len(expected)
    for index, match in enumerate(second.matches):
        if index in second.faithful:
            for word in match.expected:
                checks[word] = WordCheck.CORRECT
        elif len(match.expected) == len(match.heard):
            for word in match.expected:
                checks[word] = WordCheck.CLOSE
    for gap in _gaps(second, expected, heard):
        for word in fallback._accepted(gap) & gap.expected.keys():
            checks[word] = WordCheck.CORRECT
    return checks


def _gaps(check: SpokenWords.Check, expected: list[str], heard: list[str]) -> Iterator[ReadingFallback.Gap]:
    printed, spoken = 0, 0
    inside: list[WordMatch] = []
    end = WordMatch(range(len(expected), len(expected)), range(len(heard), len(heard)))
    for index, match in enumerate([*check.matches, end]):
        if match is not end and index not in check.faithful:
            inside.append(match)
            continue
        gap = ReadingFallback.Gap(
            expected={word: expected[word] for word in range(printed, match.expected.start)},
            heard={word: heard[word] for word in range(spoken, match.heard.start)},
            matches=inside,
        )
        if gap.expected and gap.heard:
            yield gap
        printed, spoken, inside = match.expected.stop, match.heard.stop, []
