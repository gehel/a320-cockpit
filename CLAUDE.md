# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

3D-printed panels and their backing PCBs for a home A320 cockpit simulator. The first panel is the overhead lights panel (anti-ice, ext/int lights, APU, cabin press, signs). A 3 mm OpenSCAD faceplate holds toggle switches, potentiometers and Korry pushbuttons, and a PCB fixed behind it carries them.

The goal is one abstract Python description per panel (a list of positioned components with labels, e.g. `panel/overhead/lights/__init__.py`) that generates as much as possible of both the faceplate and the KiCad schematic/PCB. Today faceplate generation works; KiCad generation is a first step; each panel's real PCB is still drawn by hand.

## Layout

The tree is organized by panel, following the cockpit's own grouping (`panel/<area>/<panel>/`). Everything for one panel lives in its directory:

- `__init__.py`: the abstract panel description and its generators.
- `<name>.scad`: the faceplate.
- `pcb/`: the KiCad project for the PCB mounted behind the faceplate.

Shared and standalone pieces:

- `panel/commons/`: shared generator code (`__init__.py`), the OpenSCAD module library (`panels.scad`, plus the BOSL2 submodule), the shared KiCad library (`kicad-lib/`), and the KiCad template schematic whose symbols get cloned (`kicad-template/`).
- `parts/`: printed parts that don't belong to a single panel: `korry-switch/` (drawsvg experiment for Korry cap faces, with its own `requirements.txt`, not part of the poetry env) and `support-mcdu-throttle.FCStd` (FreeCAD model of the MCDU/throttle support).

## Commands

```bash
make install      # BOSL2 submodule + poetry install (package-mode = false: dependencies only)
make check        # lint (ruff check + ruff format --check), typecheck (mypy), test (pytest with coverage)
make format       # ruff format + safe fixes
make generate     # run every panel generator: python -m panel.<area>.<panel>, from the repo root
make faceplates   # render every faceplate .scad to build/faceplates/**.stl (OpenSCAD in Docker)
make pcbs         # KiBot: ERC, DRC and all outputs for every panel/**/pcb/ into build/pcb/<area>/<panel>/
poetry run pytest --no-cov tests/test_commons.py::test_label_has_no_hole   # a single test
```

pytest turns warnings into errors, except the "invalid escape sequence" warnings from kicad-skip's own code. `tests/test_overhead_lights.py` checks that the overhead lights description reproduces the holes and lines of the hand-written `a320-overhead-lights.scad`. Change both together.

Ruff and mypy skip the BOSL2 submodule. Ruff's formatter removes blank lines inside a bracketed list, so the panel descriptions group their components with `# …` comments instead.

Each panel package has a `__main__.py` that writes `target/out.scad` and `target/out.kicad_sch` inside the panel's directory. Imports are absolute (`from panel.commons import …`), so run it from the repo root.

[BOSL2](https://github.com/BelfrySCAD/BOSL2) is a git submodule at `panel/commons/BOSL2`, pinned to a release tag. `panels.scad` includes it with a path relative to itself, so no OpenSCAD library path setup is needed. Clone with `--recurse-submodules`, or run `git submodule update --init`.

`make faceplates` runs OpenSCAD from a pinned Docker image (`OPENSCAD_IMAGE` in the Makefile), the same one CI uses. With a local OpenSCAD 2025 or later, use `make faceplates OPENSCAD=openscad`. The render command it runs is:

```bash
openscad --hardwarnings --backend=manifold -o lights.stl panel/overhead/lights/a320-overhead-lights.scad
```

- **`--hardwarnings`:** without it, a missing library is only a warning. OpenSCAD then silently drops every call into it and exports a blank plate.
- **Manifold backend:** needs OpenSCAD 2025 or later and renders in seconds. OpenSCAD 2021.01 (the Ubuntu package) has no `--backend` option and needs more than 10 minutes on CGAL.
- **`include`, not `use`:** BOSL2 only works when it is `include`d. With `use`, its special variables are undefined.

`make pcbs` runs [KiBot](https://github.com/INTI-CMNB/KiBot) from a pinned Docker image (`KIBOT_IMAGE` in the Makefile: KiBot 1.9.1, KiCad 9.0.7). It uses the shared config `kibot.yaml`:

- **Outputs:** schematic PDF, layer prints, top and bottom renders, BoM, interactive BoM, gerbers and drill files plus a zip of them, and an HTML index (`*-navigate.html`).
- **Checks:** ERC and DRC. Both run before the outputs. DRC has `dont_stop`, so the outputs are still built. `kibot -F` then makes the run fail at the end if a check found errors.

For a quick manual check, KiCad 9 is installed locally as a snap, so the CLI is `kicad.kicad-cli`. The snap has a private `/tmp`, so write its reports under the home directory, not `/tmp`:

```bash
kicad.kicad-cli sch erc -o erc.rpt panel/overhead/lights/pcb/a320-overhead-lights.kicad_sch
kicad.kicad-cli pcb drc -o drc.rpt panel/overhead/lights/pcb/a320-overhead-lights.kicad_pcb
```

KiCad review skills from [kicad-happy](https://github.com/aklofas/kicad-happy) are pinned in `skills-lock.json` and their install folder `.claude/skills/` is gitignored. Restore them with `npx skills experimental_install`.

## CI

GitHub Actions workflows in `.github/workflows/` run on every pull request and on pushes to `main`:

- `python.yml`: `make lint`, `make typecheck` and `make test` on Python 3.10 (the `requires-python` floor) and 3.14. Poetry is pinned to the version that wrote `poetry.lock`; bump both together.
- `faceplates.yml`: `make faceplates` with the BOSL2 submodule checked out, then uploads the STLs as the `faceplates` artifact.
- `pcbs.yml`: `make pcbs`, then uploads `build/pcb/` as the `pcbs` artifact, even when the checks fail. On pull requests it only runs when a PCB, the shared KiCad library, `kibot.yaml`, the Makefile or the workflow changes.

Lint workflow changes with `docker run --rm -v "$PWD:/repo:ro" -w /repo rhysd/actionlint:latest`.

## Faceplate generation

- Class hierarchy in `panel/commons/__init__.py`: `Component` → `PositionedComponent(id, x, y)` → `KorrySwitch`, `FlipSwitch`, `Potentiometer`, `Label`. `Line` takes start and end points instead of a position.
- Each component emits two OpenSCAD snippets: `hole()`, which is cut from the backplate, and `outline()`, which adds raised markings.
- The Python keyword arguments map one to one onto a module pair in `panels.scad`: `korry_hole`/`korry_outline`, `switch_hole`/`switch_outline`, `pot_hole`/`pot_outline`, plus `label` and `line`. A new component type, or a new label slot, needs changes on both sides.
- `write_scad` writes three parts: the `include` header, then `difference() { rounded plate; all holes }`, then all outlines. Outlines are 0.4 mm white text and strokes on top of the 3 mm grey plate.
- Physical dimensions all live at the top of `panels.scad`:
  - Korry: 10×10 mm cut-out.
  - Toggle switch: 12 mm through-hole, counterbored to 20 mm from 1 mm up. Only 1 mm of plate remains for the switch nut to clamp.
  - Potentiometer: 7 mm through-hole with a 12 mm counterbore, same idea.
  - `tolerance` is added to through-holes only.
- Coordinates are in millimetres, origin at the panel's bottom-left, Y up (OpenSCAD convention). KiCad uses Y down, so placing footprints from the same description needs a Y flip.
- `a320-overhead-lights.scad` is the hand-written reference design that the user is happy with. The component list in `__init__.py` reproduces its holes and lines exactly. Keep the two consistent.
- `write_scad` computes the `include` of `panels.scad` relative to the file it writes, because OpenSCAD resolves includes from the including file's directory. Template and library paths are resolved from `panel/commons/__init__.py` (`PANELS_SCAD`, `KICAD_TEMPLATE`), never from the working directory.

## KiCad generation

- `kicad_schematic()` lives in the panel's `__init__.py` and uses kicad-skip. It loads `panel/commons/kicad-template/kicad-template.kicad_sch`, which holds three template symbols:
  - `SW1`: `Switch:SW_SPDT`, for toggles.
  - `SW2`: `Switch:SW_Push`, intended for Korry switches.
  - `RV1`: `Device:R_Potentiometer`.
- For each component it clones the matching template, sets the reference to the component `id`, moves the symbol to the panel (x, y), then deletes the templates. Only `FlipSwitch` is handled so far.
- Component `id`s are meant to become KiCad references, so they need to be unique.

## KiCad schematic writer (`panel/commons/kicad/`)

Writes KiCad 9 schematics from a `Circuit`: a list of `Part`s (reference, library id, value, footprint, net per pin number).

- `sexpr.py`: a small S-expression parser and writer. Atoms stay text, so numbers round-trip exactly; quoted strings are `QStr`.
- `symbols.py`: loads `.kicad_sym` libraries, flattens derived symbols (`extends`), and gives pin positions and symbol extents. `Libraries()` loads `kicad-lib/stock/*.kicad_sym` (nickname = file name) and `kicad-lib/*.kicad_sym`.
- `schematic.py`: `write_schematic` lays parts out in titled sections, flowing left to right, on the smallest paper from A3 to A0 that fits.
  - Pins aren't wired to each other. Each connected pin gets a 2.54 mm wire stub ending in a net label, or a power symbol for `+5V`, `+12V` and `GND`. Unconnected pins get a no-connect flag, so ERC stays clean.
  - `Circuit.check` rejects unknown pins, duplicate references and signal nets with a single pin.
  - UUIDs are `uuid5` of the project and the element, so regenerating an unchanged circuit writes an identical file and KiCad keeps the schematic–PCB links. `root_uuid(project)` is the root sheet's.
  - Symbols are placed unrotated, on a 2.54 mm grid. Power symbols are rotated to point away from their pin.
- `project.py`: `write_project` points a project at the generated root sheet and writes `sym-lib-table`/`fp-lib-table` for the shared libraries. A new project starts from `empty.kicad_pro` and `empty.kicad_pcb`, saved by KiCad 9's `pcbnew`: KiBot crashes on minimal hand-written ones.
- `tests/schematic_nets.py` rebuilds connectivity from a written schematic's geometry, independently of the writer. Tests compare it to the `Circuit`. KiCad's own netlist export (`kicad.kicad-cli sch export netlist`) gives the same nets.

## KiCad libraries (`panel/commons/kicad-lib/`)

Shared by every board; `README.md` there lists sources and licenses.

- `a320`: project parts. The Korry switch symbol and footprint are original. The toggle (`ToggleSwitch_MTS-102_SPDT`) and pot (`Potentiometer_Bourns_PTV09A-1_Single_Vertical`) footprints were copied from the user's synth repo, with their 3D models (`a320.3dshapes/`). Footprints reference the models as `../a320.3dshapes/…`, a path KiCad resolves from the `.pretty` folder, so it works at any project depth.
- `arduino-library`: the Arduino Mega 2560 Pro socket, vendored from Alarm-Siren's arduino-kicad-library (CC-BY-SA 4.0). The symbol came from the user's old schematic, already in KiCad 8 format; upstream's file is KiCad 6.
- `stock/`: copies of the KiCad 9.0.7 stock symbols the generators place, flattened, so generation works without KiCad (CI). Generated schematics keep the stock library ids (`74xx:74HC165`), so KiCad links them to its own libraries. Refresh them, for instance for the KiCad 10 upgrade, with `python -m panel.commons.kicad.vendor <KiCad symbols dir>` (`/snap/kicad/current/usr/share/kicad/symbols` here); the list is `STOCK` in `vendor.py`.
- Project lib tables point to the libraries with `${KIPRJMOD}/<relative path>/…`.

## Overhead lights PCB (`panel/overhead/lights/pcb/`)

- Hierarchical schematic. The root sheet links these sub-sheets:
  - `microcontroller`: Arduino Mega 2560 Pro clone socket and 2×8 ribbon headers.
  - `switches`: MTS-102 SPDT toggles and Bourns PTV09A pots.
  - `korri-switches`: each Korry is a DPDT pushbutton plus 2 LEDs.
  - `led-drivers`: 3 cascaded LED1642GW drivers.
  - `backlight`: 3 mm LEDs, powered from a 12 V barrel jack.
- Logic runs at 5 V.
- Footprints are placed but **not routed**. The tracks of the board ordered in Feb 2025 were ripped up when the Korry switches were introduced. `kibot.yaml` sets `ignore_unconnected` until routing is done. The placement predates the 3D panel and does not follow its coordinates.
- DRC currently fails with 7 `copper_edge_clearance` errors. The board outline is 308.6 × 106.3 mm (y = 26 to 132.3), but the bottom row of switches sits at y = 135 to 141, across the bottom edge. The driver ICs, Arduino, resistors, capacitors and barrel jack are still parked outside the board, at negative y.
- The Korry footprint: LED on pads 1/2 and 9/10, DPDT on 3–8 at 2.5 mm pitch, plus two 1×10 mm Edge.Cuts slots at x = ±9.5. It is untested on hardware; check it against the panel's Korry cut-out before relying on it.
- The Arduino socket (`PCM_arduino-library:Clone_Mega2560_Pro_Socket`) comes from KiCad's Plugin and Content Manager and isn't vendored. ERC/DRC report it as one `footprint_link_issues` / `lib_footprint_issues` warning.
- File format: the PCB project is KiCad 8 and the KiCad template is KiCad 9. Saving from KiCad 9 upgrades the format.
