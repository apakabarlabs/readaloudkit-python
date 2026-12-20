from dataclasses import dataclass

from readalign import is_figure, is_punctuation, is_sign

from .characters import characters, is_letter, is_space
from .passage import LineSegment, Passage, SpokenWord


@dataclass(frozen=True)
class WordTokenizer:
    """Splits printed lines into the words a reader actually says.

    `interior_marks` are the characters a word may hold once it has begun, such as an
    apostrophe or a hyphen, as the data of the text names them for its language. A
    writing system without spaces needs another tokenizer rather than other marks.

    A character, as Unicode clusters it, is a letter or a space by its base: the code
    point its combining marks sit on, past any sign prepended to it. A private-use
    character is never a letter, whatever a font draws for it. Where a character ends
    and whether it is a letter follow the Unicode data of the installed `regex` package.
    """

    interior_marks: str

    def words(self, passage: Passage) -> list[SpokenWord]:
        """Return every spoken word with its place in the passage."""
        words: list[SpokenWord] = []
        for line_index, line in enumerate(passage.lines):
            for index_in_line, found in enumerate(self.word_ranges(line)):
                words.append(
                    SpokenWord(
                        line_index=line_index,
                        index_in_passage=len(words),
                        index_in_line=index_in_line,
                        range=found,
                        text=line[found.start : found.stop],
                    )
                )
        return words

    def segments(self, passage: Passage) -> list[list[LineSegment]]:
        """Split every line of the passage into word-and-punctuation segments."""
        return [self.line_segments(line) for line in passage.lines]

    def line_segments(self, line: str) -> list[LineSegment]:
        """Split one line into segments that put it back together unchanged."""
        ranges = self.word_ranges(line)
        if not ranges:
            return [LineSegment(None, "", "", line, "")] if line else []

        gaps_before = [0, *(found.stop for found in ranges[:-1])]
        openings = [
            _opening_marks_start(line, range(gap, found.start), is_first_word=index == 0)
            for index, (gap, found) in enumerate(zip(gaps_before, ranges, strict=True))
        ]
        segments = [LineSegment(None, "", "", "", line[: openings[0]])] if openings[0] else []
        ends = [*openings[1:], len(line)]
        for index, (opening, found, end) in enumerate(zip(openings, ranges, ends, strict=True)):
            closing_marks = _marks_before_a_space(line[found.stop : end])
            segments.append(
                LineSegment(
                    word_index=index,
                    opening_marks=line[opening : found.start],
                    word=line[found.start : found.stop],
                    closing_marks=closing_marks,
                    space=line[found.stop + len(closing_marks) : end],
                )
            )
        return segments

    def word_ranges(self, line: str) -> list[range]:
        """Return the offsets of every word in one line."""
        cut = _CutLine(line)
        ranges: list[range] = []
        start: int | None = None
        for index in range(len(cut.characters)):
            if self._belongs_to_a_word(cut, index, has_started=start is not None):
                start = index if start is None else start
            elif start is not None:
                ranges.append(cut.word(start, index))
                start = None
        if start is not None:
            ranges.append(cut.word(start, len(cut.characters)))
        return ranges

    def _belongs_to_a_word(self, cut: "_CutLine", index: int, *, has_started: bool) -> bool:
        if cut.is_letter_or_figure(index):
            return True
        character = cut.characters[index]
        after_a_figure = has_started and cut.is_figure(index - 1)
        before_a_figure = cut.is_figure(index + 1)
        if is_sign(character) and (before_a_figure or after_a_figure):
            return True
        if is_punctuation(character) and before_a_figure and after_a_figure:
            return True
        return has_started and all(point in self.interior_marks for point in character)


class _CutLine:
    def __init__(self, line: str) -> None:
        self.characters = characters(line)
        self.offsets = [0]
        for character in self.characters:
            self.offsets.append(self.offsets[-1] + len(character))

    def is_figure(self, index: int) -> bool:
        return 0 <= index < len(self.characters) and is_figure(self.characters[index])

    def is_letter_or_figure(self, index: int) -> bool:
        return is_letter(self.characters[index]) or self.is_figure(index)

    def word(self, start: int, stop: int) -> range:
        while stop > start and not self._ends_a_word(stop - 1, start):
            stop -= 1
        return range(self.offsets[start], self.offsets[stop])

    def _ends_a_word(self, index: int, start: int) -> bool:
        if self.is_letter_or_figure(index):
            return True
        return is_sign(self.characters[index]) and index > start and self.is_figure(index - 1)


def _opening_marks_start(line: str, gap: range, *, is_first_word: bool) -> int:
    offset = gap.stop
    for character in reversed(characters(line[gap.start : gap.stop])):
        if is_space(character):
            return offset
        offset -= len(character)
    return gap.start if is_first_word else gap.stop


def _marks_before_a_space(text: str) -> str:
    marks = ""
    for character in characters(text):
        if is_space(character):
            break
        marks += character
    return marks
