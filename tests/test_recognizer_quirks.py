from dataclasses import dataclass, field
from typing import Any

import pytest

from readaloudkit import MalformedDocumentError, NotUTF8Error, RecognizerQuirks
from tests.corpus import CASES, QuirkQuery, QuirkTable, each, load, quirks

UTF8_BYTE_ORDER_MARK = b"\xef\xbb\xbf"
UTF16_LITTLE_ENDIAN_BYTE_ORDER_MARK = b"\xff\xfe"
OPENINGS = {
    "utf-8": b"",
    "utf-8-bom": UTF8_BYTE_ORDER_MARK,
    "utf-8-bom-twice": UTF8_BYTE_ORDER_MARK * 2,
    "utf-16le-bom": UTF16_LITTLE_ENDIAN_BYTE_ORDER_MARK,
}
CODECS = {"utf-8": "utf-8", "utf-8-bom": "utf-8", "utf-8-bom-twice": "utf-8", "utf-16le-bom": "utf-16-le"}


@dataclass(frozen=True)
class QuirksCase:
    name: str
    served: str | None = None
    table: str | None = None
    encoding: str = "utf-8"
    build: str | None = None
    allowances: QuirkTable | None = None
    wrong_build: dict[str, str] | None = None
    malformed: bool = False
    not_utf8: bool = False
    empty: bool | None = None
    queries: list[dict[str, Any]] = field(default_factory=list)

    def quirks(self) -> RecognizerQuirks:
        if self.allowances is not None:
            return quirks(self.allowances)
        assert self.build is not None, f"{self.name}: a table is read for a build"
        return RecognizerQuirks.decode(self.document(), build=self.build)

    def document(self) -> bytes:
        if self.served is not None:
            return (CASES / self.served).read_bytes()
        assert self.table is not None, f"{self.name}: gives no table"
        return OPENINGS[self.encoding] + self.table.encode(CODECS[self.encoding])


@each(QuirksCase, load("quirks_tests.yaml", "tests")["tests"])
def test_allows_what_the_table_says(case: QuirksCase) -> None:
    if case.wrong_build is not None:
        with pytest.raises(RecognizerQuirks.WrongBuildError) as refusal:
            case.quirks()
        assert {"requested": refusal.value.requested, "published": refusal.value.published} == case.wrong_build
        return
    if case.malformed:
        with pytest.raises(MalformedDocumentError):
            case.quirks()
        return
    if case.not_utf8:
        with pytest.raises(NotUTF8Error):
            case.quirks()
        return

    table = case.quirks()

    assert case.empty is not None, f"{case.name}: a readable case pins emptiness"
    assert table.is_empty is case.empty
    queries = [QuirkQuery(**query) for query in case.queries]
    for query in queries:
        assert table.allows(query.heard, query.written, after=query.after) is query.allowed, query


def test_only_the_configured_letters_are_interchangeable() -> None:
    written = load("letter_tests.yaml", "replacements", "queries")
    table = RecognizerQuirks({}, letter_replacements=written["replacements"])

    assert not table.is_empty
    for entry in written["queries"]:
        query = QuirkQuery(**entry)
        assert table.allows(query.heard, query.written) is query.allowed, query
        assert not RecognizerQuirks.none.allows(query.heard, query.written), query


def test_a_letter_is_replaced_whichever_way_the_table_composes_it() -> None:
    decomposed = RecognizerQuirks({}, letter_replacements={"e\u0301": "e"})

    assert decomposed.allows("cafe", "café")


def test_a_marked_letter_with_no_composed_form_is_not_the_letter_under_its_mark() -> None:
    table = RecognizerQuirks({}, letter_replacements={"q": "k"})

    assert table.allows("k", "q")
    assert not table.allows("k\u0303", "q\u0303")


def test_the_table_says_nothing_of_a_word_heard_as_printed() -> None:
    table = RecognizerQuirks({"tú": ["su"]}, letter_replacements={"ú": "u"})

    assert not table.allows("tú", "tú")


def test_an_allowance_is_kept_as_it_is_compared() -> None:
    allowance = RecognizerQuirks.Allowance(heard="Incense,", after="Bring")

    assert allowance == RecognizerQuirks.Allowance(heard="incense", after="bring")
    assert (allowance.heard, allowance.after) == ("incense", "bring")


def test_the_word_before_is_compared_as_every_spelling_is() -> None:
    table = RecognizerQuirks({"pier": [RecognizerQuirks.Allowance("peer", after="wooden")]})

    assert table.allows("peer", "pier", after="Wooden,")
    assert not table.allows("peer", "pier", after="stone")


def table(heard: str = "key", version: str = '"v1"', more: str = "") -> str:
    return f'{{"build": "b", "version": {version}, {more}"words": {{"quay": [{{"heard": {heard}}}]}}}}'


@pytest.mark.parametrize(
    "document",
    [
        pytest.param(table('"quai"').encode("utf-16-le"), id="UTF-16 without a byte order mark, little end first"),
        pytest.param(table('"quai"').encode("utf-16-be"), id="UTF-16 without a byte order mark, big end first"),
        pytest.param(table('"café"').encode("latin-1"), id="Latin-1"),
    ],
)
def test_a_table_in_another_encoding_is_refused_as_not_utf8(document: bytes) -> None:
    with pytest.raises(NotUTF8Error):
        RecognizerQuirks.decode(document, build="b")


@pytest.mark.parametrize(
    "document",
    [
        pytest.param("", id="nothing"),
        pytest.param(table('"key"', more='"size": NaN, '), id="a number JSON does not have"),
        pytest.param(table('"key"', more='"note": "\\udc00", '), id="a lone surrogate in a field nobody reads"),
        pytest.param(table('"key"', more='"note": ["\\ud83d\\u0041"], '), id="a lone high surrogate in a list"),
        pytest.param(table('"k\tey"'), id="a tab written raw inside a string"),
        pytest.param(table('"key"', version="1"), id="a version written as a number"),
        pytest.param(table("null"), id="a heard spelling written as null"),
        pytest.param('{"build": "b", "version": "v1"}', id="a table without its words"),
    ],
)
def test_a_document_that_is_no_hearing_table_is_refused(document: str) -> None:
    with pytest.raises(MalformedDocumentError):
        RecognizerQuirks.decode(document.encode(), build="b")


@pytest.mark.parametrize(
    ("document", "heard"),
    [
        pytest.param(table('"\\ud835\\udd1e"'), "\U0001d51e", id="a surrogate pair is one character"),
        pytest.param(table('"key"', more='"note": "\\\\ud800", '), "key", id="an escaped backslash escapes no more"),
        pytest.param(table('"key"').replace(" ", "\t\n"), "key", id="tabs and line breaks between tokens"),
        pytest.param(table('"key"', more='"speaker": {"name": "A"}, '), "key", id="an added field of another type"),
    ],
)
def test_what_json_allows_is_read(document: str, heard: str) -> None:
    assert RecognizerQuirks.decode(document.encode(), build="b").allows(heard, "quay")


def test_nesting_too_deep_to_read_is_refused_as_any_other_text_that_cannot_be() -> None:
    depth = 1_000_000

    with pytest.raises(MalformedDocumentError):
        RecognizerQuirks.decode(b"[" * depth + b"]" * depth, build="b")
