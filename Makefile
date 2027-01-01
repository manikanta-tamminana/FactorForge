.PHONY: setup api frontend demo test lint typecheck frontend-test frontend-format frontend-build e2e security verify

setup:
	uv sync --all-groups
	@test -f .env || cp .env.example .env
	cd frontend && npm ci

api:
	FACTORFORGE_DATA_DIR=./backend/data FACTORFORGE_DATABASE_PATH=./factorforge.sqlite3 uv run uvicorn --env-file .env factorforge.api.main:app --app-dir backend --host 127.0.0.1 --port 8000

frontend:
	cd frontend && npm run dev

demo:
	@echo 'Synthetic fixture: backend/tests/fixtures/demo_synthetic.csv'
	@echo 'In the UI, identify it as synthetic. It is not market-performance data.'
	@$(MAKE) -j2 api frontend

test:
	uv run pytest --cov=factorforge --cov-report=term-missing --cov-fail-under=65

lint:
	uv run ruff check backend/factorforge backend/tests
	uv run ruff format --check backend/factorforge backend/tests

typecheck:
	uv run mypy backend/factorforge

frontend-test:
	cd frontend && npm test

frontend-format:
	cd frontend && npm run format:check

frontend-build:
	cd frontend && npm run build

e2e:
	cd frontend && npm run e2e

security:
	uv run pip-audit
	cd frontend && npm audit
	@if rg --hidden -n -e 'AKIA[0-9A-Z]{16}' -e 'gh[pousr]_[A-Za-z0-9_]{30,}' --glob '!**/.git/**' --glob '!**/.venv/**' --glob '!**/node_modules/**' --glob '!**/dist/**' .; then echo 'Potential secret pattern found'; exit 1; else echo 'No configured secret patterns found'; fi

verify: lint typecheck test frontend-test frontend-format frontend-build e2e security
