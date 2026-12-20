import json
import re
from typing import NoReturn, TypeVar

UTF8_BYTE_ORDER_MARK = b"\xef\xbb\xbf"
NUL_WHICH_NO_JSON_TEXT_HOLDS = b"\0"
ESCAPES = re.compile(
    r"\\(?:ud[89ab][0-9a-f]{2}\\ud[c-f][0-9a-f]{2}|(?P<lone_surrogate>ud[89a-f])|.)",
    re.IGNORECASE | re.DOTALL,
)

Value = TypeVar("Value")


class NotUTF8Error(ValueError):
    """A served document is not UTF-8 text, with or without a byte order mark."""

    def __init__(self) -> None:
        super().__init__("the document is not UTF-8")


class MalformedDocumentError(ValueError):
    """A served document is not JSON, lacks a field or holds a value of another type."""


def parsed(data: bytes) -> object:
    text = data.removeprefix(UTF8_BYTE_ORDER_MARK)
    if NUL_WHICH_NO_JSON_TEXT_HOLDS in text:
        raise NotUTF8Error
    try:
        written = text.decode("utf-8")
    except UnicodeDecodeError as failure:
        raise NotUTF8Error from failure
    try:
        document: object = json.loads(written, parse_constant=_refuse_constant)
    except (ValueError, RecursionError) as failure:
        raise MalformedDocumentError(f"the document is not JSON: {failure}") from failure
    if any(escape["lone_surrogate"] for escape in ESCAPES.finditer(written)):
        raise MalformedDocumentError("a lone surrogate is escaped inside a string")
    return document


def member(record: object, name: str, kind: type[Value]) -> Value:
    value = optional_member(record, name, kind)
    if value is None:
        raise MalformedDocumentError(f"{name!r} is missing")
    return value


def optional_member(record: object, name: str, kind: type[Value]) -> Value | None:
    if not isinstance(record, dict):
        raise MalformedDocumentError(f"{name!r} is looked for in something that is not an object")
    value = record.get(name)
    if value is not None and not isinstance(value, kind):
        raise MalformedDocumentError(f"{name!r} holds a value of another type")
    return value


def _refuse_constant(name: str) -> NoReturn:
    raise MalformedDocumentError(f"{name} is not a JSON value")
