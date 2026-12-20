from collections.abc import Iterable
from typing import TypeVar

Item = TypeVar("Item")


def refuse_bare_string(values: Iterable[Item], name: str) -> Iterable[Item]:
    if isinstance(values, str):
        raise TypeError(f"{name} takes a list, and one string was given: put it in a list, as [{values!r}]")
    return values
