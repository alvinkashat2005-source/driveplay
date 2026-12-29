.PHONY: run test lint install

install:
	pip install -e ".[dev]"

run:
	python -m driveplay

test:
	python -m pytest tests/

lint:
	python -m ruff check driveplay/ tests/
