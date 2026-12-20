from dataclasses import dataclass
from enum import Enum


class WordReadingState(Enum):
    """How one printed word is shown while a reading is in progress."""

    AHEAD = "ahead"
    """A later word not yet reached."""
    CLOSE = "close"
    """A near miss aligned with this printed word."""
    EXPECTED = "expected"
    """The next word expected before an attempt begins."""
    MISSED = "missed"
    """A printed word not faithfully heard."""
    SAID = "said"
    """A printed word faithfully heard."""


class WordCheck(str, Enum):
    """The result of checking one printed word.

    The values are spelled alike in every port, so a stored result can be read by another.
    """

    CLOSE = "close"
    """A near miss was aligned with the word."""
    CORRECT = "correct"
    """The word was faithfully heard."""
    WRONG = "wrong"
    """No faithful or near matching word was heard."""


@dataclass(frozen=True)
class WordAttempt:
    """A printed word with the result of one reading attempt."""

    word: str
    check: WordCheck
