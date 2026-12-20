from dataclasses import dataclass
from typing import Any

from readaloudkit import LineSegment, Passage, WordTokenizer
from tests.corpus import each, load

WRITTEN = load("tokenizer_tests.yaml", "words", "segments", "passage")


@dataclass(frozen=True)
class WordsCase:
    name: str
    line: str
    interior_marks: str
    words: list[str]


@dataclass(frozen=True)
class SegmentsCase:
    name: str
    line: str
    interior_marks: str
    segments: list[dict[str, Any]]


@dataclass(frozen=True)
class PassageCase:
    name: str
    lines: list[str]
    interior_marks: str
    words: list[str]
    line_of_each: list[int]
    index_in_line: list[int]


def segment(
    index: int | None = None, opening: str = "", word: str = "", closing: str = "", space: str = ""
) -> LineSegment:
    return LineSegment(word_index=index, opening_marks=opening, word=word, closing_marks=closing, space=space)


@each(WordsCase, WRITTEN["words"])
def test_finds_the_words(case: WordsCase) -> None:
    ranges = WordTokenizer(case.interior_marks).word_ranges(case.line)

    assert [case.line[found.start : found.stop] for found in ranges] == case.words


@each(SegmentsCase, WRITTEN["segments"])
def test_cuts_the_segments(case: SegmentsCase) -> None:
    segments = WordTokenizer(case.interior_marks).line_segments(case.line)

    assert segments == [segment(**expected) for expected in case.segments]
    assert "".join(found.text for found in segments) == case.line


@each(PassageCase, WRITTEN["passage"])
def test_numbers_the_passage(case: PassageCase) -> None:
    passage = Passage(case.lines)

    spoken = WordTokenizer(case.interior_marks).words(passage)

    assert [word.text for word in spoken] == case.words
    assert [word.index_in_passage for word in spoken] == list(range(len(case.words)))
    assert [word.line_index for word in spoken] == case.line_of_each
    assert [word.index_in_line for word in spoken] == case.index_in_line
    assert [passage.lines[word.line_index][word.range.start : word.range.stop] for word in spoken] == case.words


def test_cuts_a_passage_line_by_line() -> None:
    tokenizer = WordTokenizer("")
    lines = ["Come in,", "", "sit down."]

    assert tokenizer.segments(Passage(lines)) == [tokenizer.line_segments(line) for line in lines]


def test_an_interior_mark_of_several_code_points_needs_every_one_of_them_listed() -> None:
    line = "sea-\u0308bird"

    def spellings(interior_marks: str) -> list[str]:
        return [line[found.start : found.stop] for found in WordTokenizer(interior_marks).word_ranges(line)]

    assert spellings("\u0308-") == [line]
    assert spellings("-") == ["sea", "bird"]


def test_a_letter_by_unicode_is_a_letter_though_python_calls_it_a_symbol() -> None:
    line = "Ⓐ plan"

    assert [line[found.start : found.stop] for found in WordTokenizer("").word_ranges(line)] == ["Ⓐ", "plan"]
