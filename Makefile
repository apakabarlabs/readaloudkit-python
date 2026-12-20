.DEFAULT_GOAL := build

.PHONY: install install-tools build test-build test comments lint types format docs

install:
	python3 -m venv venv
	venv/bin/pip install -q -r requirements.txt
	venv/bin/pip install -q -e .

install-tools:
	python3 -m pip install --quiet --upgrade git+https://github.com/botforge-pro/commentcensor.git

build: lint types test-build test docs
	venv/bin/python3 -m build --wheel

test-build:
	venv/bin/python3 -m compileall -q readaloudkit tests

test:
	venv/bin/pytest tests/ -q
	venv/bin/pytest test_readme.py -q

comments:
	commentcensor .

lint: comments
	venv/bin/ruff check .
	venv/bin/ruff format --check .

types:
	venv/bin/mypy

format:
	venv/bin/ruff check --fix .
	venv/bin/ruff format .

docs:
	venv/bin/pdoc readaloudkit -o build/docs
