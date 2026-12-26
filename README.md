[![Tests](https://github.com/apakabarlabs/readaloudkit-python/actions/workflows/tests.yml/badge.svg)](https://github.com/apakabarlabs/readaloudkit-python/actions/workflows/tests.yml)
[![Documentation](https://github.com/apakabarlabs/readaloudkit-python/actions/workflows/documentation.yml/badge.svg)](https://apakabarlabs.github.io/readaloudkit-python/readaloudkit.html)
# readaloudkit-python

Decides whether a person reading a printed text aloud said what is written.

```python
from readalign import Numerals
from readaloudkit import Elisions, RecognizerQuirks, SpokenLineTracker, WordTokenizer

tracker = SpokenLineTracker(
    lines=["The lantern glimmer’d on the quay,", "and twelve boats came home."],
    quirks=RecognizerQuirks({"quay": ["key"]}),
    elisions=Elisions({"glimmer’d": ["glimmered"]}),
    tokenizer=WordTokenizer("'’-"),
    numerals=Numerals("eng"),
)

progress = tracker.progress("the lantern glimmered on the key and 12 boats came home")
assert progress.is_complete

progress = tracker.progress("the lantern glimmered on the key and 12 goats came")
assert [attempt.word for attempt in tracker.attempts(progress) if attempt.check != "correct"] == ["boats", "home"]
```

A recogniser does not return the text that was read. It writes an old spelling in today's
form, puts a word boundary in the wrong place, writes a number in figures, and now and
then returns a different word for the same sound. What counts as having said a word is
therefore a rule, not a comparison, and a rule kept in two places drifts apart.

This is a Python port of [readaloudkit-swift](https://github.com/apakabarlabs/readaloudkit-swift),
which leads, and it answers as that library does for every case both are tested on. It is
built on [readalign-python](https://github.com/apakabarlabs/readalign-python), which lines
the heard words up with the printed ones.

## What it decides

- **Whether a word was said.** `SpokenLineTracker.progress` gives every printed word one of
  three results: `correct`, `close` for a near miss, and `wrong` where nothing was heard for
  the word or only something unlike it. Case and punctuation do not count.
- **What a recogniser is allowed to mishear.** `RecognizerQuirks` holds the spellings one
  build of a recogniser is known to return for particular words.
- **What an elided spelling stands for.** `Elisions` lists the full forms of spellings such
  as `glimmer’d`.
- **What to do with an incomplete reading.** `ReadingFallback` compares it once more and
  asks you about each gap between the words already accepted.

Nothing here knows a language or picks one for you. The marks a word may hold, the
elisions, the hearing table and the numerals come from you, and none of them has a default.
Pass `RecognizerQuirks.none`, `Elisions.none` or `numerals=None` where you have nothing to
give. `Numerals` comes from readalign, and `readalign.language_codes()` lists the languages
it describes.

## Recogniser quirks

A heard spelling can be allowed anywhere, or only after one printed word:

```python
from readaloudkit import RecognizerQuirks

quirks = RecognizerQuirks(
    {
        "quay": ["key"],
        "pier": [RecognizerQuirks.Allowance(heard="peer", after="wooden")],
    }
)

assert quirks.allows("key", "quay")
assert quirks.allows("peer", "pier", after="wooden")
assert not quirks.allows("peer", "pier", after="stone")
```

`letter_replacements` makes letters interchangeable in every word, for a recogniser that
drops accents:

```python
from readaloudkit import RecognizerQuirks

quirks = RecognizerQuirks({}, letter_replacements={"é": "e", "ú": "u"})

assert quirks.allows("cafe", "café")
assert not quirks.allows("ano", "año")
```

`RecognizerQuirks.decode` reads a table published as JSON for one build, and refuses a
table published for another:

```python
from readaloudkit import RecognizerQuirks

published = b'{"build": "small-v2", "version": "1", "words": {"quay": [{"heard": "key"}]}}'

assert RecognizerQuirks.decode(published, build="small-v2").allows("key", "quay")
```

It reads past a field it does not know, so a table may gain fields later. It cannot tell
such a field from a misspelt one: an allowance whose `after` is misspelt is allowed after
any word.

An empty `after` limits an allowance to the start of a check, where no printed word comes
before: the first word of a take graded on its own, wherever the take stands in the work.

```python
from readaloudkit import RecognizerQuirks

quirks = RecognizerQuirks({"to": [RecognizerQuirks.Allowance(heard="into", after="")]})

assert quirks.allows("into", "To")
assert not quirks.allows("into", "to", after="given")
```

A version older than 0.9 reads it as a word, compares it with the word before and never
finds it, so it loses the allowance rather than widening it to every occurrence of the
word.

## A transcript with the table applied

`corrected` puts the printed spelling back wherever the quirks let another one stand for it
and leaves the rest of the transcript as heard. A reader of the result then needs no table:

```python
from readaloudkit import Elisions, RecognizerQuirks, SpokenLineTracker, WordTokenizer

tracker = SpokenLineTracker(
    lines=["Meet me on the quay."],
    quirks=RecognizerQuirks({"quay": ["key"]}),
    elisions=Elisions.none,
    tokenizer=WordTokenizer("'’-"),
    numerals=None,
)

assert tracker.corrected("Meet me, on the key!") == "Meet me, on the quay!"
```

## A second pass over an incomplete reading

With a `ReadingFallback`, a reading that is not complete is compared again. The words
accepted at first stay, and the gaps between them are lined up anew with the fallback's own
quirks and numerals. Each gap that still has both printed and heard words in it is then
given to `accepted`, once, and the printed words whose indices it returns are credited. It
sees the whole gap, so it can judge a word the recogniser split or several it ran together:

```python
from readalign import letter_similarity
from readaloudkit import Elisions, ReadingFallback, RecognizerQuirks, SpokenLineTracker, WordTokenizer


def alike_when_joined(gap: ReadingFallback.Gap) -> set[int]:
    printed = "".join(gap.expected.values())
    heard = "".join(gap.heard.values())
    return set(gap.expected) if letter_similarity(printed, heard) > 0.8 else set()


tracker = SpokenLineTracker(
    lines=["One blue sea bird came home"],
    quirks=RecognizerQuirks.none,
    elisions=Elisions.none,
    tokenizer=WordTokenizer("'’-"),
    numerals=None,
    fallback=ReadingFallback(
        quirks=RecognizerQuirks.none,
        numerals=None,
        accepted=alike_when_joined,
    ),
)

assert tracker.progress("one blue seaburd came home").is_complete
assert not tracker.progress("one blue came home").is_complete
```

`gap.expected` and `gap.heard` map the index of each word to its spelling, counted from zero
over all the printed lines and over the whole transcript. `gap.matches` holds the pairs the
aligner suggests, by the same indices. An index outside the gap is ignored, and a gap in
which nothing was heard is never offered, so a word left out cannot be credited. The
fallback changes `progress` only; `corrected` stays as it was.

## What differs from the Swift version

Only the part that decides whether a text was read is here. These stay on phones, in
[readaloudkit-swift](https://github.com/apakabarlabs/readaloudkit-swift) and
[readaloudkit-kotlin](https://github.com/apakabarlabs/readaloudkit-kotlin):

- following a recording: `NarrationAlignment`, `PublishedAlignment`, `NarrationTimeline`,
  `PlaybackEnvelope` and the word times of `TranscriptAligner`;
- drawing on a screen: `WaveformEnvelope` and `VerseLayoutPlanner`;
- keeping how far a reader has come through an exercise: `PieceProgress` and `StageState`.

What is here has the same names in snake case, except where Python needs another:

- Offsets into a line are a `range` over the string, and `interior_marks` is a string of the
  marks. The words of a `ReadingFallback.Gap` are mappings from index to spelling, where
  Swift has array slices.
- `SpokenLineTracker` always takes `lines`; one line is a list of one.
- `WordTokenizer.segments` takes a passage, and `line_segments` takes one line.
- `SpokenLineTracker.word_states` belongs to a tracker, and `line_word_states` is the form
  that needs none.
- Errors end in `Error`: `NotUTF8Error`, `RecognizerQuirks.WrongBuildError`, and
  `MalformedDocumentError` in place of Swift's `DecodingError`.
- Where a character ends and whether it is a letter follow the Unicode data of the
  installed [regex](https://pypi.org/project/regex/) package. Two sides with Unicode data of
  different ages can cut a character Unicode has since changed in different places.

The shared cases are YAML files under
[tests/cases](https://github.com/apakabarlabs/readaloudkit-python/tree/main/tests/cases),
copied from readaloudkit-swift. A test compares each copy with the `main` branch there, and
names every case file left out with the reason.

## Install

```
pip install git+https://github.com/apakabarlabs/readaloudkit-python@v0.10.0
```

Not on PyPI, so it is installed from the tag. It needs Python 3.10 or later.

The API is not settled before 1.0 and may change between minor versions.

## Develop

```bash
make install-tools   # commentcensor, which checks the comments
make install
make build           # lint, types, tests, the API reference and the wheel
make format
make -C ../readaloudkit-swift sync-yaml   # after the cases change there
```

## Documentation

The [API reference](https://apakabarlabs.github.io/readaloudkit-python/readaloudkit.html)
is generated from the public API on every push to `main`.

## Lines of Code

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/apakabarlabs/readaloudkit-python/main/.github/loc-history-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/apakabarlabs/readaloudkit-python/main/.github/loc-history-light.svg">
  <img alt="Lines of Code graph" src="https://raw.githubusercontent.com/apakabarlabs/readaloudkit-python/main/.github/loc-history-light.svg">
</picture>
