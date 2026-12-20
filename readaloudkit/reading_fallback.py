from collections.abc import Callable
from dataclasses import dataclass

from readalign import Numerals

from .elisions import Elisions
from .recognizer_quirks import RecognizerQuirks
from .spoken_words import SpokenWords
from .word_states import WordCheck


@dataclass(frozen=True)
class ReadingFallback:
    """A second comparison, made only after the strict reading has failed.

    It keeps every pair the first comparison accepted and lines up the gaps between them
    again with its own `quirks` and `numerals`. A pair still refused is offered to
    `accepts`, called with the index of the printed word and the printed and heard
    spellings; a word that nothing was heard for is never offered.
    """

    quirks: RecognizerQuirks
    numerals: Numerals | None
    accepts: Callable[[int, str, str], bool]

    def checks(
        self, *, expected: list[str], heard: list[str], elisions: Elisions, first: SpokenWords.Check
    ) -> list[WordCheck]:
        """Return the result for every expected word, given the `first` comparison."""
        second = first.refined(
            expected=expected, heard=heard, quirks=self.quirks, elisions=elisions, numerals=self.numerals
        )
        checks = [WordCheck.WRONG] * len(expected)
        for index, match in enumerate(second.matches):
            if index in second.faithful:
                for word in match.expected:
                    checks[word] = WordCheck.CORRECT
            elif len(match.expected) == len(match.heard):
                for word, said in zip(match.expected, match.heard, strict=True):
                    accepted = self.accepts(word, expected[word], heard[said])
                    checks[word] = WordCheck.CORRECT if accepted else WordCheck.CLOSE
        return checks
