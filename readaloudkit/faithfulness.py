from readalign import Numerals, normalize

from .elisions import Elisions

CLOSE_SIMILARITY_THRESHOLD = 0.6


def is_faithful(heard: str, written: str, *, elisions: Elisions, numerals: Numerals | None) -> bool:
    said = normalize(heard)
    if said == normalize(written) or said in elisions.full_forms(written):
        return True
    return numerals is not None and numerals.agree(written, heard)
