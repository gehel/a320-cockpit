RUN ?= poetry run

# Panels with a generator: every panel/**/__main__.py, as module names (panel.overhead.lights)
PANEL_MODULES := $(subst /,.,$(patsubst %/__main__.py,%,$(shell find panel -name __main__.py -not -path '*/BOSL2/*')))

# OpenSCAD 2025+ for the Manifold backend: the Ubuntu package (2021.01) takes minutes per panel.
# Defaults to a pinned Docker image, the one CI uses. Override with OPENSCAD=openscad for a local install.
OPENSCAD_IMAGE ?= openscad/openscad:dev.2026-11-23
OPENSCAD ?= docker run --rm --user $$(id -u):$$(id -g) -e HOME=/tmp -v "$(CURDIR):/src" -w /src \
	--entrypoint openscad $(OPENSCAD_IMAGE)

# Hand-written faceplates: every .scad under panel/ except the shared library and generator output
FACEPLATES := $(shell find panel -name '*.scad' -not -path 'panel/commons/*' -not -path '*/target/*')
STLS := $(patsubst panel/%.scad,build/faceplates/%.stl,$(FACEPLATES))

.PHONY: help install check lint format typecheck test generate faceplates clean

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

faceplates: $(STLS)  ## Render every faceplate to build/faceplates/**.stl

build/faceplates/%.stl: panel/%.scad panel/commons/panels.scad
	@mkdir -p $(@D)
	$(OPENSCAD) --hardwarnings --backend=manifold -o $@ $<

clean:  ## Remove build outputs and caches
	rm -rf build .coverage .pytest_cache .mypy_cache .ruff_cache
	find panel -type d -name target -prune -exec rm -rf {} +
