import json
import os
from urllib.request import Request, urlopen

import pytest

from tests.corpus import CASES

LEAD = "apakabarlabs/readaloudkit-swift"
RESOURCES = "Tests/ReadAloudKitTests/Resources"
FILES = f"https://raw.githubusercontent.com/{LEAD}/main/{RESOURCES}"
DIRECTORY = f"https://api.github.com/repos/{LEAD}/contents/{RESOURCES}?ref=main"
TIMEOUT = 10
SYNC = "run `make sync-yaml` in readaloudkit-swift"

SHARED = [
    "letter_tests.yaml",
    "quirks_tests.yaml",
    "served_hearing.json",
    "spoken_words_tests.yaml",
    "tokenizer_tests.yaml",
    "tracker_tests.yaml",
]
LEFT_OUT = {
    "alignment_tests.yaml": (
        "reads and matches word times published for a recording, which only a player follows; what its "
        "decode cases say of encodings, escapes and types is tested on a hearing table in test_recognizer_quirks.py"
    ),
    "audio_tests.yaml": "draws a waveform and sets the loudness of playback, which stay on the phones",
    "layout_tests.yaml": "breaks lines to fit a screen, which stays on the phones",
    "progress_tests.yaml": "keeps where the pieces and stages of a drill stand, which stays on the phones",
    "served_alignment.json": "is the published document alignment_tests.yaml reads",
    "timeline_tests.yaml": "adjusts the word times of a recording to its sound, which stays on the phones",
}


def fetch(address: str) -> bytes:
    token = os.environ.get("GITHUB_TOKEN")
    request = Request(address, headers={"Authorization": f"Bearer {token}"} if token else {})
    with urlopen(request, timeout=TIMEOUT) as answer:
        body: bytes = answer.read()
    return body


@pytest.mark.parametrize("name", SHARED)
def test_the_shared_file_is_the_leading_port_s_own_byte_for_byte(name: str) -> None:
    assert (CASES / name).read_bytes() == fetch(f"{FILES}/{name}"), f"{name} differs from the leading port: {SYNC}"


def test_every_case_file_of_the_leading_port_is_run_here_or_left_out_with_a_reason() -> None:
    lead = {entry["name"] for entry in json.loads(fetch(DIRECTORY))}

    assert lead == set(SHARED) | set(LEFT_OUT)


def test_every_case_file_here_is_one_of_the_shared_ones() -> None:
    assert {path.name for path in CASES.iterdir()} == set(SHARED)
