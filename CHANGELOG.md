# Changelog

ReadAloudKit for Python checks a reading aloud of a printed text against that text: given
the printed lines and what a speech recogniser heard, it says which written words were
said.

## 0.10.1

### Changed

- Requires readalign 0.34.0, so a project can take it together with this package. That
  release only adds `Framing`; nothing here changes.

### Upgrading

- No code changes. A project that also pins readalign itself moves that pin to
  `readalign @ git+https://github.com/apakabarlabs/readalign-python.git@v0.34.0`, or pip
  reports a conflict.

## 0.10.0

### Fixed

- A hearing table may vouch for a spelling with a figure that stands for two written
  words, such as `fall4` for "fall for": both words are now accepted. This needs
  readalign 0.33.0, which this version requires.

### Upgrading

- No code changes. Hearing tables need no change. A project that also pins readalign
  itself moves that pin to the same URL and tag,
  `readalign @ git+https://github.com/apakabarlabs/readalign-python.git@v0.33.0`, or pip
  reports a conflict.

## 0.9.0

### Added

- An allowance in a hearing table can hold only at the start of a check: give it an
  empty `after`. It accepts the first word of a take graded on its own, and not the
  same word after any other printed word. `allows` without `after` asks about that
  start.

### Upgrading

- Hearing tables need no change. A table that scopes an allowance this way is safe
  for older versions: they apply it nowhere, so a reading that needs it is refused
  there, but no other reading is accepted.

## 0.8.3

### Changed

- ReadAloudKit limits how much text it keeps when trying many ways to join
  words in a single reading. Matches and scores stay the same. You can keep
  your existing code and hearing tables.

## 0.8.2

### Changed

- When matching a transcript against printed text, ReadAloudKit now reuses each
  normalized spelling across candidate pairs in that reading. The cache lasts
  for one alignment. You can keep your existing code and hearing tables.

## 0.8.1

### Changed

- ReadAloudKit now uses readalign 0.32.0 to match spoken words to printed words.
  Projects that already use that version can install ReadAloudKit alongside it.
  If you pin readalign separately, use
  `git+https://github.com/apakabarlabs/readalign-python.git@v0.32.0`
  in your requirements file so pip sees the same Git URL and tag.
  The rules for judging a reading are unchanged.

## 0.8.0

The first release. It is numbered 0.8.0 because it gives the same answers as version
0.8.0 of [readaloudkit-swift](https://github.com/apakabarlabs/readaloudkit-swift), the
library it is ported from.

### Added

- `SpokenLineTracker` checks a whole transcript against one or more printed lines.
  `progress` gives each printed word a result: `correct`, `close` for a near miss, or
  `wrong`. `corrected` returns the transcript with the recogniser's known mishearings
  replaced by the printed words.
- `WordTokenizer` cuts a line into the words a reader says. You name the marks a word may
  hold, such as an apostrophe or a hyphen. Numbers with their signs, such as `$12` or
  `4.30`, are single words.
- `RecognizerQuirks` lists the spellings one build of a recogniser returns for particular
  words, anywhere or only after a given word, and the letters it confuses. `decode` reads
  a list of such spellings from JSON.
- `Elisions` lists the full forms of shortened spellings a text prints, such as `glimmered`
  for `glimmer’d`. Either form then counts as said.
- A number counts as said whether it is written in words or in figures, when you pass
  `Numerals("eng")`, or another language, from
  [readalign-python](https://github.com/apakabarlabs/readalign-python).
- `ReadingFallback` compares an incomplete reading a second time. It keeps every word
  already accepted. For each gap between them it calls your function with the printed and
  the heard words of the gap, and credits the printed words whose indices you return, so a
  word the recogniser split or several it joined can still count. A gap in which nothing
  was heard earns nothing.
- `SpokenWords.check` makes the same comparison on lists of words, without a tracker.

Following a recorded narration, drawing a waveform, laying lines out on a screen and
keeping how far a reader has come through an exercise are not part of this package. They
are in the Swift and Kotlin libraries.
