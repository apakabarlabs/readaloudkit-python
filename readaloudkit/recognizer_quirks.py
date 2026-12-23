import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import ClassVar

from readalign import normalize

from .bare_string import refuse_bare_string
from .characters import characters
from .served_text import member, optional_member, parsed


class RecognizerQuirks:
    """Explicit spellings one recogniser may return for particular written words.

    Quirks repair a named build's repeatable transcription; they are not general rules
    of pronunciation or of a language.

    `allowances` maps a written spelling to the heard spellings that count as it, each a
    string, or an `Allowance` where it counts only after one printed word. An `Allowance`
    with an empty `after` counts only at the start of a check, where no printed word comes
    before: a take graded on its own begins there wherever it stands in the work. Spellings
    are normalized, and written spellings that normalize alike are merged into one.

    `letter_replacements` maps a lowercase letter to the one it is compared as, on both
    sides: with `{"é": "e"}` a heard `cafe` counts as `café`, and the other way round.
    """

    @dataclass(frozen=True)
    class Allowance:
        """One permitted heard spelling, and the printed word it must follow, if any.

        `after` is `None` for any printed word before, and empty for none.
        """

        heard: str
        after: str | None = None

        def __post_init__(self) -> None:
            object.__setattr__(self, "heard", normalize(self.heard))
            object.__setattr__(self, "after", _normalized(self.after))

    class WrongBuildError(ValueError):
        """A published hearing table belongs to another recogniser build."""

        def __init__(self, requested: str, published: str) -> None:
            super().__init__(f"the hearing table was published for {published}, not {requested}")
            self.requested = requested
            self.published = published

    none: ClassVar["RecognizerQuirks"]
    """A set that permits no substitution."""

    def __init__(
        self,
        allowances: Mapping[str, Iterable[str | Allowance]],
        letter_replacements: Mapping[str, str] | None = None,
    ) -> None:
        self._letter_replacements = {
            unicodedata.normalize("NFC", letter): replacement
            for letter, replacement in (letter_replacements or {}).items()
        }
        self._variants: dict[str, set[RecognizerQuirks.Allowance]] = {}
        for written, entries in allowances.items():
            self._variants.setdefault(normalize(written), set()).update(
                self.Allowance(entry) if isinstance(entry, str) else entry
                for entry in refuse_bare_string(entries, f"the allowances of {written!r}")
            )

    @classmethod
    def decode(cls, data: bytes, build: str) -> "RecognizerQuirks":
        """Read the hearing table a server publishes for one recogniser build.

        The document is `{"build": ..., "version": ..., "words": {written: [allowance]}}`,
        each allowance `{"heard": ..., "after": ...}` with `after` optional, in UTF-8 with
        or without a byte order mark. A field the table does not know is read past, at any
        depth, so a field the server adds later stops no build already installed. The
        server may therefore never add a field that changes the meaning of one read here:
        an allowance whose `after` is misspelt is allowed after any word. Which value a
        key repeated within one object keeps is not promised.

        An empty `after` holds only at the start of a check. A version that reads it as a
        word compares it with the word before and finds no match anywhere, so a table may
        serve it to versions that predate it: they lose the allowance, but never widen it.

        Raises `NotUTF8Error` for text in another encoding, `MalformedDocumentError` for
        another shape, and `WrongBuildError` for a table published for another build.
        """
        table = parsed(data)
        published = member(table, "build", str)
        member(table, "version", str)
        words = member(table, "words", dict)
        allowances = {
            written: [cls._published_allowance(entry) for entry in member(words, written, list)] for written in words
        }
        if published != build:
            raise cls.WrongBuildError(requested=build, published=published)
        return cls(allowances)

    @classmethod
    def _published_allowance(cls, entry: object) -> Allowance:
        return cls.Allowance(heard=member(entry, "heard", str), after=optional_member(entry, "after", str))

    @property
    def is_empty(self) -> bool:
        """Whether this set permits no substitution."""
        return not self._variants and not self._letter_replacements

    def allows(self, heard: str, written: str, after: str | None = None) -> bool:
        """Tell whether `heard` is allowed for `written`, printed right after `after`.

        `after` is `None` when no printed word comes before `written`.
        """
        return self._allows_normalized(normalize(heard), normalize(written), _normalized(after))

    def _allows_normalized(self, said: str, printed: str, preceding: str | None) -> bool:
        if printed != said and self._replacing_letters(printed) == self._replacing_letters(said):
            return True
        if printed not in self._variants:
            return False
        before = "" if preceding is None else preceding
        return any(
            allowance.heard == said and allowance.after in (None, before) for allowance in self._variants[printed]
        )

    def _replacing_letters(self, word: str) -> str:
        if not self._letter_replacements:
            return unicodedata.normalize("NFC", word)
        replaced = "".join(self._letter_replacements.get(letter, letter) for letter in characters(word))
        return unicodedata.normalize("NFC", replaced)


def _normalized(word: str | None) -> str | None:
    return None if word is None else normalize(word)


RecognizerQuirks.none = RecognizerQuirks({})
