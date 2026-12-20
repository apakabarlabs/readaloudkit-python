from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, TypeVar

import pytest
import yaml

from readaloudkit import Elisions, RecognizerQuirks

CASES = Path(__file__).parent / "cases"
SONNETS_MARKS = "'’-"

AllowanceEntry = str | dict[str, str]
QuirkTable = dict[str, list[AllowanceEntry]]


class UnreadSectionsError(ValueError):
    def __init__(self, name: str, unread: set[str]) -> None:
        super().__init__(f"{name}: sections no test reads: {sorted(unread)}")


class Named(Protocol):
    @property
    def name(self) -> str: ...


NamedCase = TypeVar("NamedCase", bound=Named)


def load(name: str, *sections: str) -> dict[str, Any]:
    written: dict[str, Any] = yaml.safe_load((CASES / name).read_text(encoding="utf-8"))
    unread = set(written) ^ set(sections)
    if unread:
        raise UnreadSectionsError(name, unread)
    return written


def each(kind: type[NamedCase], entries: Iterable[Mapping[str, Any]]) -> pytest.MarkDecorator:
    found = [kind(**entry) for entry in entries]
    return pytest.mark.parametrize("case", found, ids=[case.name for case in found])


@dataclass(frozen=True)
class QuirkQuery:
    heard: str
    written: str
    allowed: bool
    after: str | None = None


def quirks(table: QuirkTable | None) -> RecognizerQuirks:
    return RecognizerQuirks(
        {
            written: [entry if isinstance(entry, str) else RecognizerQuirks.Allowance(**entry) for entry in entries]
            for written, entries in (table or {}).items()
        }
    )


def elisions(table: dict[str, list[str]] | None) -> Elisions:
    return Elisions(table or {})
