from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from readalign import Numerals

from .bare_string import refuse_bare_string
from .elisions import Elisions
from .reading_fallback import ReadingFallback, fallback_checks
from .recognizer_quirks import RecognizerQuirks
from .spoken_words import CLOSE_SIMILARITY_THRESHOLD, SpokenWords, is_faithful
from .word_states import WordAttempt, WordCheck, WordReadingState
from .word_tokenizer import WordTokenizer

STATES = {
    WordCheck.CORRECT: WordReadingState.SAID,
    WordCheck.CLOSE: WordReadingState.CLOSE,
    WordCheck.WRONG: WordReadingState.MISSED,
}


class SpokenLineTracker:
    """Checks a complete spoken attempt against one or more printed lines.

    The whole transcript is aligned at once, so one misrecognised word does not shift
    every word that follows it.

    `quirks`, `elisions`, `tokenizer` and `numerals` have no default: each comes from the
    data of the recogniser, the text or its language. Pass `RecognizerQuirks.none` or
    `Elisions.none` where there is nothing to list, and `None` for the numerals of a
    language readalign does not describe. With a `fallback`, `progress` compares an
    incomplete reading a second time.
    """

    CLOSE_SIMILARITY_THRESHOLD = CLOSE_SIMILARITY_THRESHOLD
    """The least similarity that lines a near miss up with a printed word.

    It decides which words are compared, not which are credited: that takes a faithful
    spelling or an explicit quirk.
    """

    @dataclass(frozen=True)
    class Progress:
        """The result for every expected word in one attempt, in the order printed."""

        checks: list[WordCheck]

        @property
        def is_complete(self) -> bool:
            """Whether every expected word was said faithfully."""
            return self._every_check_is(WordCheck.CORRECT)

        @property
        def is_all_wrong(self) -> bool:
            """Whether no expected word could be credited or lined up as a near miss."""
            return self._every_check_is(WordCheck.WRONG)

        @property
        def word_states(self) -> list[WordReadingState]:
            """The state each check is shown as."""
            return [STATES[check] for check in self.checks]

        def _every_check_is(self, wanted: WordCheck) -> bool:
            return bool(self.checks) and all(check is wanted for check in self.checks)

    def __init__(
        self,
        *,
        lines: Iterable[str],
        quirks: RecognizerQuirks,
        elisions: Elisions,
        tokenizer: WordTokenizer,
        numerals: Numerals | None,
        fallback: ReadingFallback | None = None,
    ) -> None:
        words = [_spellings(line, tokenizer.word_ranges(line)) for line in refuse_bare_string(lines, "lines")]
        self.expected = [word for line in words for word in line]
        """The printed words, in the order printed."""
        self.line_lengths = [len(line) for line in words]
        """The number of expected words in each printed line."""
        self.quirks = quirks
        self.elisions = elisions
        self.tokenizer = tokenizer
        self.numerals = numerals
        self._fallback = fallback

    @staticmethod
    def is_faithful(heard: str, written: str, *, elisions: Elisions, numerals: Numerals | None) -> bool:
        """Tell whether a heard spelling faithfully represents a written one.

        Case and punctuation are ignored. An elided spelling also counts as said when the
        heard one is a full form `elisions` gives for it, and a number when `numerals`
        reads the one side as the other; nothing else is restored.
        """
        return is_faithful(heard, written, elisions=elisions, numerals=numerals)

    @staticmethod
    def words_per_line(lines: Iterable[str], tokenizer: WordTokenizer) -> list[int]:
        """Count the spoken words in each line."""
        return [len(tokenizer.word_ranges(line)) for line in refuse_bare_string(lines, "lines")]

    @staticmethod
    def line_word_states(
        states: Sequence[WordReadingState], line_index: int, *, words_per_line: Sequence[int]
    ) -> list[WordReadingState]:
        """Return the part of a passage-wide list of states that belongs to one line."""
        if line_index not in range(len(words_per_line)):
            return []
        start = sum(words_per_line[:line_index])
        return list(states[start : start + words_per_line[line_index]])

    def word_states(self, states: Sequence[WordReadingState], line_index: int) -> list[WordReadingState]:
        """Return the part of a passage-wide list of states that belongs to one tracked line."""
        return self.line_word_states(states, line_index, words_per_line=self.line_lengths)

    @property
    def untried_word_states(self) -> list[WordReadingState]:
        """The states before an attempt: the first word expected and the later ones ahead."""
        return [WordReadingState.AHEAD if index else WordReadingState.EXPECTED for index in range(len(self.expected))]

    def progress(self, heard: str) -> Progress:
        """Check a complete recognised transcript against the printed words.

        The transcript is cut by the tracker's own tokenizer, so printed and heard words
        are cut by one rule. Extra words outside the best alignment do not count against
        the printed ones.
        """
        said = _spellings(heard, self.tokenizer.word_ranges(heard))
        checked = self._check(said)
        checks = [WordCheck.WRONG] * len(self.expected)
        for index, match in enumerate(checked.matches):
            for word in match.expected:
                checks[word] = WordCheck.CORRECT if index in checked.faithful else WordCheck.CLOSE
        strict = self.Progress(checks)
        if self._fallback is None or strict.is_complete:
            return strict
        return self.Progress(
            fallback_checks(self._fallback, expected=self.expected, heard=said, elisions=self.elisions, first=checked)
        )

    def corrected(self, transcript: str) -> str:
        """Return the transcript as its recogniser answers once its hearing table is applied.

        Every span the quirks let stand for printed words is put back in the printed
        spelling; everything else, case and punctuation included, stays as heard. A full
        form the elisions give for an elided spelling is left as heard, because saying it
        is saying the printed word. Whatever checks the result needs no table of the
        build that heard it.
        """
        spans = self.tokenizer.word_ranges(transcript)
        heard = _spellings(transcript, spans)
        checked = self._check(heard)
        restored = ""
        kept = 0
        for index in sorted(checked.faithful):
            match = checked.matches[index]
            said = " ".join(heard[match.heard.start : match.heard.stop])
            printed = " ".join(self.expected[match.expected.start : match.expected.stop])
            if is_faithful(said, printed, elisions=self.elisions, numerals=self.numerals):
                continue
            restored += transcript[kept : spans[match.heard.start].start] + printed
            kept = spans[match.heard.stop - 1].stop
        return restored + transcript[kept:]

    def attempts(self, progress: Progress) -> list[WordAttempt]:
        """Return the printed words with the results `progress` gives them."""
        return [WordAttempt(word, check) for word, check in zip(self.expected, progress.checks, strict=False)]

    def _check(self, heard: list[str]) -> SpokenWords.Check:
        return SpokenWords.check(
            expected=self.expected,
            heard=heard,
            quirks=self.quirks,
            elisions=self.elisions,
            numerals=self.numerals,
        )


def _spellings(line: str, ranges: Iterable[range]) -> list[str]:
    return [line[found.start : found.stop] for found in ranges]
