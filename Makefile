# Python toolchain. Only pyenv (and what it needs to build Python) comes from the system:
# - pyenv builds the Python in .python-version (override PYTHON_VERSION for another one);
# - Poetry, pinned to the version that wrote poetry.lock, runs from that Python, in .tools/;
# - Poetry installs the dependencies in .venv, with the same Python.
# Every Python target depends on the toolchain, so a fresh clone only needs `make check`.
PYENV ?= pyenv
PYTHON_VERSION ?= $(shell cat .python-version)
POETRY_VERSION ?= 2.3.2
PYENV_ROOT := $(shell $(PYENV) root 2>/dev/null)
PYTHON := $(PYENV_ROOT)/versions/$(PYTHON_VERSION)/bin/python
TOOLS := $(CURDIR)/.tools
POETRY_HOME := $(TOOLS)/poetry-$(POETRY_VERSION)-python-$(PYTHON_VERSION)
POETRY := $(POETRY_HOME)/bin/poetry
VENV_STAMP := .venv/.installed-$(PYTHON_VERSION)
# Poetry keeps the environment in .venv. The pinned Python comes first on the PATH, so that no
# other `python` is used.
export POETRY_VIRTUALENVS_IN_PROJECT := true
export PYENV_VERSION := $(PYTHON_VERSION)
export PATH := $(dir $(PYTHON)):$(PATH)

RUN ?= $(POETRY) run

# Panels with a generator: every panel/**/__main__.py, as module names (panel.overhead.lights)
PANEL_MODULES := $(subst /,.,$(patsubst %/__main__.py,%,$(shell find panel -name __main__.py -not -path '*/BOSL2/*')))

# OpenSCAD 2025+ for the Manifold backend: the Ubuntu package (2021.01) takes minutes per panel.
# Defaults to a pinned Docker image, the one CI uses. Override with OPENSCAD=openscad for a local install.
OPENSCAD_IMAGE ?= openscad/openscad:dev.2026-11-23
OPENSCAD ?= docker run --rm --user $$(id -u):$$(id -g) -e HOME=/tmp -v "$(CURDIR):/src" -w /src \
	--entrypoint openscad $(OPENSCAD_IMAGE)

# Faceplates to print: the pieces in each panel's print/, each one fitting the printer's bed, and the faceplates cut in
# pieces whole too (<project>.scad, beside print/), for a bed that takes them
FACEPLATES := $(shell find panel -path '*/print/*.scad')
PANEL_DIRS := $(sort $(dir $(patsubst %/,%,$(dir $(FACEPLATES)))))
WHOLE_FACEPLATES := $(foreach d,$(PANEL_DIRS),$(if $(word 2,$(wildcard $(d)print/*.scad)),$(wildcard $(d)*.scad)))
STLS := $(patsubst panel/%.scad,build/faceplates/%.stl,$(FACEPLATES) $(WHOLE_FACEPLATES))
# Each printed model comes as binary STL (ASCII is 5 times larger) and as 3MF, which keeps its colours (a faceplate's
# grey plate and white markings). OpenSCAD's --export-format, which binary STL needs, applies to every output of a
# run, so each takes its own render. $(1): more options, as the part to render
render = $(OPENSCAD) --hardwarnings --backend=manifold $(1) --export-format binstl -o $(basename $@).stl $< \
	&& $(OPENSCAD) --hardwarnings --backend=manifold $(1) -o $(basename $@).3mf $<

# Printed parts that don't belong to a panel, each a `part` of its file: the Korry's button, housing and spacer, and
# the FIRE pushbutton's (korry.scad's control="fire"), the round pushbutton's cap, and the guards' covers (over a
# Korry, a FIRE pushbutton, a toggle) and blocks
KORRY_PARTS := button housing spacer
PUSHBUTTON_PARTS := cap
GUARD_PARTS := korry fire switch blocks
PART_STLS := $(patsubst %,build/parts/korry-%.stl,$(KORRY_PARTS)) $(patsubst %,build/parts/fire-%.stl,$(KORRY_PARTS)) \
	$(patsubst %,build/parts/pushbutton-%.stl,$(PUSHBUTTON_PARTS)) $(patsubst %,build/parts/guard-%.stl,$(GUARD_PARTS))

# KiBot with KiCad 10, from a pinned Docker image (the one CI uses)
KIBOT_IMAGE ?= ghcr.io/inti-cmnb/kicad10_auto_full:1.9.1-2_k10.0.5_d13.2_b4.2.4LTS
KIBOT ?= docker run --rm --user $$(id -u):$$(id -g) -e HOME=/tmp -v "$(CURDIR):/work" -w /work $(KIBOT_IMAGE) kibot
# The commit the boards are built from, which KiBot prints on their back (kibot.yaml): its short hash, -dirty
# with uncommitted changes, never a tag
COMMIT ?= $(shell git describe --always --dirty --exclude='*' 2>/dev/null || echo unknown)

# PCB projects: panel/<area>/<panel>/pcb/<name>.kicad_pro
PCB_PROJECTS := $(shell find panel -path '*/pcb/*.kicad_pro')
# The BoM of every board runs on the controller's project, and adds the panels' (kibot-bom.yaml)
CONTROLLER_PCB := panel/commons/controller/pcb/a320-controller

# Freerouting, from its KiCad plugin, routes the boards: run with Java and KiCad's Python, which has pcbnew
FREEROUTING_JAR ?= $(lastword $(sort $(wildcard \
	$(HOME)/.local/share/kicad/10.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-*.jar)))
KICAD_PYTHON ?= /usr/bin/python3
BOARDS ?= $(PCB_PROJECTS:.kicad_pro=.kicad_pcb)

# The build kit needs only Python's standard library: CI runs it without the project's environment
KIT_PYTHON ?= python3

.PHONY: help install python toolchain-key check lint format typecheck test generate faceplates parts route pcbs bom kit clean distclean

help:  ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

install: $(VENV_STAMP)  ## Install the Python toolchain and dependencies, and the BOSL2 submodule
	git submodule update --init

python: $(VENV_STAMP)  ## Install Python with pyenv, Poetry in .tools/ and the dependencies in .venv/

toolchain-key:  ## Print the toolchain versions, as a cache key
	@echo python-$(PYTHON_VERSION)-poetry-$(POETRY_VERSION)

$(PYTHON):
	@command -v $(PYENV) >/dev/null || { echo 'pyenv not found: install it, see https://github.com/pyenv/pyenv#installation' >&2; exit 1; }
	$(PYENV) install --skip-existing $(PYTHON_VERSION)

# Poetry and the environment are made again when their Python is (re)installed
$(POETRY): $(PYTHON)
	rm -rf $(POETRY_HOME)
	$(PYTHON) -m venv $(POETRY_HOME)
	$(POETRY_HOME)/bin/pip install --quiet --disable-pip-version-check poetry==$(POETRY_VERSION)

$(VENV_STAMP): pyproject.toml poetry.lock $(POETRY)
	rm -rf .venv
	$(POETRY) env use --quiet $(PYTHON)
	$(POETRY) install
	touch $@

check: lint typecheck test  ## Run every Python check: lint, typecheck, test

lint: $(VENV_STAMP)  ## Lint and check formatting with ruff
	$(RUN) ruff check
	$(RUN) ruff format --check

format: $(VENV_STAMP)  ## Format the code and apply ruff's safe fixes
	$(RUN) ruff format
	$(RUN) ruff check --fix

typecheck: $(VENV_STAMP)  ## Type check with mypy
	$(RUN) mypy

test: $(VENV_STAMP)  ## Run the tests with coverage
	$(RUN) pytest

generate: $(VENV_STAMP)  ## Run every generator: faceplates, boards, schematics, MobiFlight maps
	@for module in $(PANEL_MODULES); do echo "$$module"; $(RUN) python -m $$module || exit 1; done

faceplates: $(STLS) $(STLS:.stl=.3mf)  ## Render every faceplate piece, and those cut in pieces whole, to build/faceplates/ (STL and 3MF)

build/faceplates/%.stl build/faceplates/%.3mf: panel/%.scad panel/commons/panels.scad
	@mkdir -p $(@D)
	$(call render)

parts: $(PART_STLS) $(PART_STLS:.stl=.3mf)  ## Render the printed parts (the Korry's, the FIRE pushbutton's, the round pushbutton's, the guards) to build/parts/

build/parts/korry-%.stl build/parts/korry-%.3mf: parts/korry-switch/korry.scad panel/commons/panels.scad
	@mkdir -p $(@D)
	$(call render,-D 'part="$*"')

build/parts/fire-%.stl build/parts/fire-%.3mf: parts/korry-switch/korry.scad panel/commons/panels.scad
	@mkdir -p $(@D)
	$(call render,-D 'part="$*"' -D 'control="fire"')

build/parts/pushbutton-%.stl build/parts/pushbutton-%.3mf: parts/pushbutton/pushbutton.scad panel/commons/panels.scad
	@mkdir -p $(@D)
	$(call render,-D 'part="$*"')

build/parts/guard-%.stl build/parts/guard-%.3mf: parts/guard/guard.scad panel/commons/panels.scad
	@mkdir -p $(@D)
	$(call render,-D 'part="$*"')

# Routing replaces a board's tracks: commit or stash them first. Regenerating then writes the boards as the tests expect.
route:  ## Route the boards with Freerouting (BOARDS=… for some), then regenerate them
	@test -n "$(FREEROUTING_JAR)" || { echo 'Freerouting not found: install its KiCad plugin, or set FREEROUTING_JAR' >&2; exit 1; }
	$(KICAD_PYTHON) panel/commons/kicad/route.py $(FREEROUTING_JAR) build/route $(BOARDS)
	$(MAKE) generate

# -D: keep going when an output fails; -F: then fail at the end, as for a check (DRC with dont_stop)
# that found errors. Every project is built even if an earlier one fails.
pcbs:  ## Check (ERC, DRC) and build every PCB with KiBot into build/pcb/
	@status=0; for project in $(PCB_PROJECTS); do \
		base=$${project%.kicad_pro}; panel=$${project#panel/}; panel=$${panel%/pcb/*}; \
		echo "== $$panel"; \
		$(KIBOT) -D -F -c kibot.yaml -E COMMIT=$(COMMIT) -e $$base.kicad_sch -b $$base.kicad_pcb \
			-d build/pcb/$$panel || status=1; \
	done; exit $$status

bom:  ## Bill of materials of every board together (HTML and CSV), with KiBot, into build/pcb/bom/
	$(KIBOT) -c kibot-bom.yaml -e $(CONTROLLER_PCB).kicad_sch -b $(CONTROLLER_PCB).kicad_pcb -d build/pcb/bom

kit: faceplates parts pcbs bom  ## Gather what it takes to build the panels into build/kit/: STL and 3MF, gerbers, BoM, guides
	$(KIT_PYTHON) -m panel.kit

clean:  ## Remove build outputs and caches
	rm -rf build .coverage .pytest_cache .mypy_cache .ruff_cache

distclean: clean  ## Also remove Poetry (.tools) and the environment (.venv)
	rm -rf .tools .venv
