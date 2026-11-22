.PHONY: mypy test cov pc ci migrate upgrade downgrade

migrate:
	uv run --env-file .env alembic revision --autogenerate -m "$(m)"

upgrade:
	uv run --env-file .env alembic upgrade head

downgrade:
	uv run --env-file .env alembic downgrade -1

mypy:
	uv run mypy src

test:
	uv run pytest

cov:
	uv run pytest --cov=src --cov-report=term-missing

pc:
	uv run pre-commit run --all-files

ci: pc mypy test
