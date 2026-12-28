.DEFAULT_GOAL := help

# Standalone fallback: only when the shared utility include below is absent
# (its sectioned help owns the `help` target then).
ifeq ($(wildcard $(HOME)/.yoker/Makefile),)
help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-18s %s\n", $$1, $$2}' $(firstword $(MAKEFILE_LIST))
endif

-include ~/.yoker/Makefile

.PHONY: env-dev env-run install-pythons test test-cov test-all test-file test-one format lint typecheck check run cli build verify-wheel pre-publish upload publish publish-test clean clean-all docs docs-view help

## Environment

env-dev: ## Install all dependencies (dev + editable yoker-core)
	uv sync --all-extras --group dev

env-run: ## Install runtime dependencies only
	uv sync --no-dev --no-group dev

install-pythons: ## Install Python 3.11, 3.12, 3.13
	uv python install 3.11 3.12 3.13

## Testing

test: env-dev ## Run tests (usage: make test / optional: TEST=file|file:test_name)
	uv run pytest -v $(TEST)

test-cov: env-dev ## Run tests with coverage
	uv run pytest -v --cov=yoker_cli --cov-report=term-missing

test-all: env-dev ## Run tests on all Python versions
	uv run tox

## Code Quality

format: env-dev ## Format code and fix linting issues
	uv run ruff format src tests
	uv run ruff check --fix src tests

lint: env-dev ## Check code for linting issues
	uv run ruff check src tests

typecheck: env-dev ## Run type checking
	uv run mypy src

format-check: lint typecheck  ## Verify code quality (no fixes applied)

check: format-check test ## Run all quality checks and test

check-all: format-check test-all ## Run all quality checks and test all

## Documentation

docs: ## Build the documentation site (DEC-19 per-project RTD site)
	cd docs && uv run sphinx-build -M html . _build

docs-view: docs ## Build and open the documentation site
	open docs/_build/html/index.html

## Running

run cli: env-run ## Launch the interactive chat (uv run yoker-cli)
	uv run yoker-cli

## Build & Publish

build: ## Build distribution packages
	uv build

verify-wheel: ## Audit built wheel contents (yoker_cli/* + entry_points only)
	@for f in dist/*.whl; do \
		echo "=== $$f ==="; \
		unzip -l "$$f"; \
	done
	@echo "--- wheel audit: content check ---"
	@BADCOUNT=$$(unzip -l dist/*.whl | grep -c ' yoker/'); \
	if [ "$$BADCOUNT" != "0" ]; then \
		echo "ERROR: wheel contains $$BADCOUNT core-namespace 'yoker/' path(s) — not allowed"; \
		exit 1; \
	fi; \
	echo "OK: no 'yoker/' paths in wheel"; \
	if ! unzip -l dist/*.whl | grep -q '_yoker_cli_meta.py'; then \
		echo "ERROR: wheel is missing the top-level constants module _yoker_cli_meta.py"; \
		exit 1; \
	fi; \
	echo "OK: top-level constants module present"
	@SCRIPTS=$$(unzip -p dist/*.whl '*/entry_points.txt'); \
	echo "$$SCRIPTS"; \
	CONSOLE=$$(echo "$$SCRIPTS" | grep -c '^yoker-cli = ' || true); \
	if [ "$$CONSOLE" != "1" ]; then \
		echo "ERROR: expected exactly 1 console script 'yoker-cli = ...', found $$CONSOLE"; \
		exit 1; \
	fi; \
	echo "OK: exactly one console script: yoker-cli"; \
	SUMS=$$(echo "$$SCRIPTS" | grep -cE '^cli = _yoker_cli_meta:|^init = _yoker_cli_meta:' || true); \
	if [ "$$SUMS" != "2" ]; then \
		echo "ERROR: expected exactly 2 summary entries pointing at _yoker_cli_meta, found $$SUMS"; \
		exit 1; \
	fi; \
	echo "OK: summaries point at the top-level constants module"

pre-publish: check-all ## Pre-publication checks (run before publishing)
	@echo "Checking for relative image paths in README..."
	@grep -n '!\[.*](media/' README.md && (echo "ERROR: Relative image paths found - use raw GitHub URLs for PyPI"; exit 1) || echo "OK: No relative image paths"
	@echo "Checking version sync..."
	@VERSION_PY=$$(grep '^version =' pyproject.toml | cut -d'"' -f2); \
	VERSION_INIT=$$(grep '^__version__ = ' src/yoker_cli/__init__.py | cut -d'"' -f2); \
	if [ "$$VERSION_PY" != "$$VERSION_INIT" ]; then \
		echo "ERROR: Version mismatch - pyproject.toml ($$VERSION_PY) vs __init__.py ($$VERSION_INIT)"; \
		exit 1; \
	fi; \
	echo "OK: Versions match ($$VERSION_PY)"
	@echo "Pre-publication checks passed"

upload: ## Upload to PyPI (DON'T USE UNLESS NEEDED - USE: publish target)
	uv run twine upload dist/*

publish: clean build pre-publish upload ## Publish to PyPI (runs pre-publish checks)

publish-test: build ## Publish to TestPyPI
	uv run twine upload --repository testpypi dist/*

## Cleanup

clean: ## Remove build artifacts
	rm -rf dist/ build/ *.egg-info .pytest_cache .coverage .mypy_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

clean-all: clean ## Remove virtualenv and lock file
	rm -rf .venv uv.lock
