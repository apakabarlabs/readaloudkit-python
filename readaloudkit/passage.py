from dataclasses import dataclass

from .bare_string import refuse_bare_string


@dataclass(frozen=True)
class Passage:
    """Printed lines in reading order, read as one continuous text."""

    lines: list[str]

    def __post_init__(self) -> None:
        refuse_bare_string(self.lines, "lines")


@dataclass(frozen=True)
class LineSegment:
    """One part of a line, keeping the marks and the spacing around a word.

    `word_index` is the index of the word in its line, or `None` for a segment that
    holds no word.
    """

    word_index: int | None
    opening_marks: str
    word: str
    closing_marks: str
    space: str

    @property
    def word_with_marks(self) -> str:
        """The word with its opening and closing punctuation, without the space after it."""
        return self.opening_marks + self.word + self.closing_marks

    @property
    def text(self) -> str:
        """The stretch of the line this segment stands for, unchanged."""
        return self.word_with_marks + self.space


@dataclass(frozen=True)
class SpokenWord:
    """One spoken word with its place in the passage.

    `range` holds the offsets of `text` in the printed line.
    """

    line_index: int
    index_in_passage: int
    index_in_line: int
    range: range
    text: str
