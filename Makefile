RUN ?= poetry run

# Panels with a generator: every panel/**/__main__.py, as module names (panel.overhead.lights)
PANEL_MODULES := $(subst /,.,$(patsubst %/__main__.py,%,$(shell find panel -name __main__.py -not -path '*/BOSL2/*')))

.PHONY: help install check lint format typecheck test generate clean

help:  ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

install:  ## Install the Python dependencies and the BOSL2 submodule
	git submodule update --init
	poetry install

check: lint typecheck test  ## Run every Python check: lint, typecheck, test

lint:  ## Lint and check formatting with ruff
	$(RUN) ruff check
	$(RUN) ruff format --check

format:  ## Format the code and apply ruff's safe fixes
	$(RUN) ruff format
	$(RUN) ruff check --fix

typecheck:  ## Type check with mypy
	$(RUN) mypy

test:  ## Run the tests with coverage
	$(RUN) pytest

generate:  ## Run every panel generator (writes panel/**/target/)
	@for module in $(PANEL_MODULES); do echo "$$module"; $(RUN) python -m $$module || exit 1; done

clean:  ## Remove build outputs and caches
	rm -rf build .coverage .pytest_cache .mypy_cache .ruff_cache
	find panel -type d -name target -prune -exec rm -rf {} +
