from dataclasses import dataclass

from readalign import Numerals, WordMatch, normalize, pair

from .bare_string import refuse_bare_string
from .elisions import Elisions
from .recognizer_quirks import RecognizerQuirks

CLOSE_SIMILARITY_THRESHOLD = 0.6


class SpokenWords:
    """Decides whether recognised words faithfully represent the printed words."""

    @dataclass(frozen=True)
    class Check:
        """The alignment between written and heard words, and the pairs it accepted.

        `matches` holds every pair the aligner made, refused ones included, and
        `faithful` the indices into `matches` that count as faithfully spoken. A written
        word nothing was heard for is in no match at all, so a check with every match
        faithful can still miss words.
        """

        matches: list[WordMatch]
        faithful: frozenset[int]

        @property
        def pairs(self) -> dict[int, int]:
            """Each accepted written-word index with the first heard index of its match."""
            return {
                word: self.matches[index].heard.start
                for index in self.faithful
                for word in self.matches[index].expected
            }

        def refined(
            self,
            *,
            expected: list[str],
            heard: list[str],
            quirks: RecognizerQuirks,
            elisions: Elisions,
            numerals: Numerals | None,
        ) -> "SpokenWords.Check":
            """Align again only the gaps between faithful matches, using no heard word twice.

            A quirk tied to the printed word before it holds at the start of a gap too.
            """
            matches: list[WordMatch] = []
            faithful: set[int] = set()

            def align_gap(written: range, said: range) -> None:
                gap = _checked(
                    expected=expected[written.start : written.stop],
                    preceding=expected[written.start - 1] if written.start else None,
                    heard=heard[said.start : said.stop],
                    quirks=quirks,
                    elisions=elisions,
                    numerals=numerals,
                )
                faithful.update(len(matches) + index for index in gap.faithful)
                matches.extend(
                    WordMatch(_moved(match.expected, written.start), _moved(match.heard, said.start))
                    for match in gap.matches
                )

            printed, spoken = 0, 0
            for kept in (self.matches[index] for index in sorted(self.faithful)):
                align_gap(range(printed, kept.expected.start), range(spoken, kept.heard.start))
                faithful.add(len(matches))
                matches.append(kept)
                printed, spoken = kept.expected.stop, kept.heard.stop
            align_gap(range(printed, len(expected)), range(spoken, len(heard)))
            return SpokenWords.Check(matches=matches, faithful=frozenset(faithful))

    @staticmethod
    def check(
        *,
        expected: list[str],
        heard: list[str],
        quirks: RecognizerQuirks,
        elisions: Elisions,
        numerals: Numerals | None,
    ) -> Check:
        """Line heard words up with the expected ones and tell which were said.

        `SpokenLineTracker.CLOSE_SIMILARITY_THRESHOLD` decides which words may be
        compared. Accepting a pair still takes a faithful spelling, a full form `elisions`
        gives for an elided one, a number `numerals` reads as what was printed, or an
        explicit quirk. A listed full form or quirk also pairs its words however unlike
        they look.
        """
        return _checked(
            expected=expected, preceding=None, heard=heard, quirks=quirks, elisions=elisions, numerals=numerals
        )


def is_faithful(heard: str, written: str, *, elisions: Elisions, numerals: Numerals | None) -> bool:
    said = normalize(heard)
    if said == normalize(written) or said in elisions.full_forms(written):
        return True
    return numerals is not None and numerals.agree(written, heard)


def _checked(
    *,
    expected: list[str],
    preceding: str | None,
    heard: list[str],
    quirks: RecognizerQuirks,
    elisions: Elisions,
    numerals: Numerals | None,
) -> SpokenWords.Check:
    refuse_bare_string(expected, "expected")
    refuse_bare_string(heard, "heard")

    spellings: dict[str, str] = {}
    remaining = 8192

    def normalized(word: str) -> str:
        nonlocal remaining
        if word in spellings:
            return spellings[word]
        result = normalize(word)
        size = len(word) + len(result)
        if size <= remaining:
            remaining -= size
            spellings[word] = result
        return result

    standard_tables = type(quirks) is RecognizerQuirks and type(elisions) is Elisions

    def equivalent(written: str, said: str, before: str | None) -> bool:
        after = preceding if before is None else before
        if not standard_tables:
            return quirks.allows(said, written, after=after) or normalized(said) in elisions.full_forms(written)
        printed, heard_word = normalized(written), normalized(said)
        return elisions._allows_normalized(heard_word, printed) or quirks._allows_normalized(
            heard_word, printed, normalized(after) if after is not None else None
        )

    matches = pair(expected, heard, CLOSE_SIMILARITY_THRESHOLD, equivalent, numerals)
    faithful: set[int] = set()
    for index, match in enumerate(matches):
        written = expected[match.expected.start : match.expected.stop]
        said = heard[match.heard.start : match.heard.stop]
        before = expected[match.expected.start - 1] if match.expected.start else preceding
        if is_faithful(" ".join(said), " ".join(written), elisions=elisions, numerals=numerals) or quirks.allows(
            "".join(said), "".join(written), after=before
        ):
            faithful.add(index)
    return SpokenWords.Check(matches=matches, faithful=frozenset(faithful))


def _moved(words: range, by: int) -> range:
    return range(words.start + by, words.stop + by)
