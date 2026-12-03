.PHONY: test api web

PY := .venv/bin/python

test:
	cd backend && ../$(PY) -m pytest

api:
	cd backend && ../$(PY) manage.py runserver 127.0.0.1:8000

web:
	cd frontend && npm run dev
