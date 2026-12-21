from collections.abc import Iterable, Mapping
from typing import ClassVar

from readalign import normalize

from .bare_string import refuse_bare_string


class Elisions:
    """The full forms of each elided spelling a text prints, from the text's own data.

    A recogniser writes an elision out in full: it hears `glimmered` where the page has
    `glimmer’d`. Which spellings are elisions, and what they stand for, belongs to the
    language and the edition, so the library holds no rule of its own and credits only
    the full forms it is given. One spelling may stand for several full forms, any of
    which counts as said. Spellings are compared as readalign normalizes them, and
    spellings that normalize alike are merged into one.
    """

    none: ClassVar["Elisions"]
    """No elided spelling is restored."""

    def __init__(self, full_forms: Mapping[str, Iterable[str]]) -> None:
        self._full_forms: dict[str, frozenset[str]] = {}
        for spelling, forms in full_forms.items():
            self._full_forms[normalize(spelling)] = self.full_forms(spelling).union(
                map(normalize, refuse_bare_string(forms, f"the full forms of {spelling!r}"))
            )

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Elisions) and self._full_forms == other._full_forms

    def full_forms(self, written: str) -> frozenset[str]:
        """Return the normalized full forms given for `written`; empty if none are."""
        return self._full_forms.get(normalize(written), frozenset())

    def _allows_normalized(self, said: str, printed: str) -> bool:
        return said in self._full_forms.get(printed, ())


Elisions.none = Elisions({})
