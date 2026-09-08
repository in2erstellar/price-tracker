.PHONY: install run test

install:
	python -m venv .venv
	.venv/bin/pip install -r requirements.txt

run:
	.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

test:
	.venv/bin/pytest -q
