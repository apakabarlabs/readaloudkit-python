from pathlib import Path

from setuptools import setup

setup(
    name="readaloudkit",
    version="0.10.0",
    packages=["readaloudkit"],
    package_data={"readaloudkit": ["py.typed"]},
    install_requires=[
        "readalign @ git+https://github.com/apakabarlabs/readalign-python.git@v0.33.0",
        "regex>=2024.11.6",
    ],
    python_requires=">=3.10",
    author="Apakabarlabs",
    description="Decides whether a person reading a printed text aloud said what is written",
    long_description=Path("README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    license="MIT",
    url="https://github.com/apakabarlabs/readaloudkit-python",
    project_urls={
        "Source": "https://github.com/apakabarlabs/readaloudkit-python",
        "Changelog": "https://github.com/apakabarlabs/readaloudkit-python/blob/main/CHANGELOG.md",
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
        "Topic :: Text Processing :: Linguistic",
    ],
)
