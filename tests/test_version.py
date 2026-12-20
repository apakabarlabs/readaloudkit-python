import re
from importlib.metadata import version
from pathlib import Path

import readaloudkit


def test_distribution_and_module_report_the_same_version() -> None:
    assert version("readaloudkit") == readaloudkit.__version__


def test_the_module_reports_the_version_the_changelog_releases_last() -> None:
    changelog = (Path(__file__).parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")

    released = re.findall(r"^## (\d+\.\d+\.\d+)$", changelog, re.MULTILINE)

    assert readaloudkit.__version__ == released[0]


def test_the_readme_installs_the_version_the_module_reports() -> None:
    readme = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")

    assert f"readaloudkit-python@v{readaloudkit.__version__}\n" in readme
