import regex

CHARACTER = regex.compile(r"\X")
BASE = regex.compile(r"\P{Grapheme_Cluster_Break=Prepend}")
ALPHABETIC = regex.compile(r"\p{Alphabetic}")
WHITE_SPACE = regex.compile(r"\p{White_Space}")


def characters(text: str) -> list[str]:
    return CHARACTER.findall(text)


def is_letter(character: str) -> bool:
    return ALPHABETIC.match(base(character)) is not None


def is_space(character: str) -> bool:
    return WHITE_SPACE.match(base(character)) is not None


def base(character: str) -> str:
    found = BASE.search(character)
    return found[0] if found else character[0]
