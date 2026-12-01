# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

3D-printed panels and their backing PCBs for a home A320 cockpit simulator. The overhead panel's forward lanes are described: the center lane and the two side lanes (see Panels below). A 3 mm OpenSCAD faceplate holds toggle switches, potentiometers, rotary selectors and Korry pushbuttons, and a PCB fixed behind it carries them. The panels stack on two rails, aluminium profiles behind their sides.

The goal is one abstract Python description per panel (a list of positioned components with labels, e.g. `panel/overhead/lights/__init__.py`) that generates as much as possible of both the faceplate and the KiCad project. Today the faceplate (cut in pieces that fit the printer), the schematic and the board's placement are generated; the board is routed by hand in KiCad.

The boards are built for [MobiFlight](https://www.mobiflight.com/): the Arduino runs MobiFlight's firmware, so every chip must be one MobiFlight supports (74HC165 inputs, TLC5917 LED drivers).

## Layout

The tree is organized by panel, following the cockpit's own grouping (`panel/<area>/<panel>/`). Everything for one panel lives in its directory:

- `__init__.py`: the panel description, a `Panel` named `PANEL`: size, components with their electrical details, backlight.
- `__main__.py`: `PANEL.generate()`, run as `python -m panel.<area>.<panel>`.
- `<project>.scad`: the whole faceplate, generated, to preview it.
- `print/`: the faceplate's pieces (`<project>-left.scad`, `-right.scad`), generated, each fitting the Prusa MK3S bed: what gets printed.
- `pcb/`: the KiCad project for the PCB mounted behind the faceplate. The schematic, the board (parts placed, not routed) and `io-map.md` (the MobiFlight input and output numbers, also printed on the controller board) are generated; routing is done in KiCad.

The side lanes' panels share `panel/overhead/side.py`: their width and the grid their small panels are laid out on.

An area's package can describe how its panels stack: `panel/overhead/lanes.py` gives the overhead's lanes, left, center and right, each a stack of panels on its own two rails, top to bottom: the built panels (their `PANEL`s) and the planned ones (see Panels). `python -m panel.overhead` draws them side by side, to scale, to `panel/overhead/overview.svg`, with a table of every panel's faceplate size; the planned ones are hatched and marked as estimated.

Shared and standalone pieces:

- `panel/commons/`: shared code and libraries:
  - `__init__.py`: the components and the faceplate generator;
  - `panel.py`: `Panel`, which generates a panel's files, and `all_panels()`, which finds every `PANEL`;
  - `electronics.py`: the panel board's electronics;
  - `layout.py`: the board layout and the faceplate cuts;
  - `geometry.py`: `Box` and other plane geometry;
  - `overview.py`: an `Overview` of `Stack`s side by side, each a lane of panels on its own rails, built and planned (`PlannedPanel`), drawn as SVG;
  - `kicad/`: the KiCad schematic and board writers;
  - `panels.scad` and the BOSL2 submodule: the OpenSCAD module library;
  - `kicad-lib/`: the shared KiCad libraries;
  - `controller/`: the controller board, the Arduino that every panel connects to.
- `parts/`: printed parts that don't belong to a single panel: `korry-switch/` and `support-mcdu-throttle.FCStd` (FreeCAD model of the MCDU/throttle support).
  - `korry-switch/korry.scad`: the Korry pushbutton the boards' footprint takes, our own design, parametric, for an 8 × 8 mm self-locking switch (as measured: an 8 mm tall body, a 3 × 2 mm stem, its top 13.3 mm up, 11 mm at the end of the stroke) and two 3 mm LEDs. A solid button on the switch's stem: each LED reaches into its own hole in the button's bottom, counterbored for its flange, which widens into a window under its half of the legend (printed on a transparent sheet, glued in a recess on its face); a shoulder at its bottom stops against the faceplate, which holds it down. A housing, a frame held between the board and the faceplate, its tabs in the footprint's slots (they locate it, they don't hold it); its walls guide the button's shoulder. The LEDs overlap the switch's body, so they stand on it: each one's flange rests on the switch's top and on the spacer, a frame around the switch as tall as it, inside the housing; their legs go through slots open into its hole, and they and the switch's body locate it. All three print without supports: the button face up, the housing top down (its tabs last), the spacer as it stands on the board (a straight extrusion). It includes `panels.scad` for the hole's size and `board_gap`. Opened, it shows the Korry assembled (a section, at rest or `pushed`); its `part`, a Customizer choice, gives the button, the housing or the spacer as printed. `make parts` renders each one (`-D 'part="button"'`) to `build/parts/korry-button.stl`, `korry-housing.stl` and `korry-spacer.stl`. Written by hand, not generated. It is one file because a file that includes BOSL2 can't be `use`d under `--hardwarnings` (BOSL2's top level then warns), and an included file's settings can't be reassigned without a warning: `-D` reassigns them without one. Asserts check its clearances when it renders.
  - `korry-switch/previous/`: a bought Korry model (RDDesigns) whose license forbids redistribution, kept locally for reference and gitignored: never commit it.
  - `korry-switch/korry/`: a drawsvg experiment for the caps' faces, with its own `requirements.txt`, not part of the poetry env.

## Commands

```bash
make install      # BOSL2 submodule + the Python toolchain and dependencies (see Python toolchain below)
make check        # lint (ruff check + ruff format --check), typecheck (mypy), test (pytest with coverage)
make format       # ruff format + safe fixes
make generate     # run every generator: python -m panel.<area>.<panel>, and the overhead's overview, from the repo root
make faceplates   # render every faceplate piece (print/*.scad) to build/faceplates/**.stl (OpenSCAD in Docker)
make parts        # render the printed parts (the Korry's button, housing and spacer) to build/parts/*.stl, the same way
make pcbs         # KiBot: ERC, DRC and all outputs for every panel/**/pcb/ into build/pcb/<area>/<panel>/
.venv/bin/pytest --no-cov tests/test_commons.py::test_label_has_no_hole   # a single test, once the toolchain is installed
```

### Python toolchain

The Makefile sets up Python itself; only pyenv, and what it needs to build Python, comes from the system. Every Python target (`lint`, `typecheck`, `test`, `generate`, `format`) depends on the toolchain, so a fresh clone runs `make check` directly:

- **Python** at the exact version in `.python-version` (3.10.22, the `requires-python` floor), installed by the system's pyenv (`PYENV`, found on the `PATH`). `make check PYTHON_VERSION=3.14.10` uses another one. The pinned Python comes first on the recipes' `PATH`, and `PYENV_VERSION` is exported, so no other `python` is picked up.
- **Poetry** at `POETRY_VERSION`, the version that wrote `poetry.lock` (bump both together), in its own venv in `.tools/`. A Poetry on the system isn't used.
- **Dependencies** in `.venv` (`POETRY_VIRTUALENVS_IN_PROJECT`), installed again when `pyproject.toml`, `poetry.lock` or the Python changes (stamp `.venv/.installed-<version>`). Poetry's venv is made again when its Python is.
- `make distclean` removes `.tools` and `.venv`. Ruff skips `.tools` because it is gitignored.

pytest turns warnings into errors. `tests/test_panels.py` runs on every panel `all_panels()` finds. It checks that the committed faceplate and its pieces, schematic, board and `io-map.md` match what the description generates, the layout rules (pieces fit the bed, screws per piece, no overlapping parts), and that the faceplate's holes line up with the board: read back from the committed `.scad` and `.kicad_pcb`, each Korry, toggle, pot, selector and screw hole has its footprint centered behind it (the center from the footprint's largest silkscreen or fab outline, else its pads), each display window its digits, and each selector's pin hole the switch's stop: after changing a description or the generator, run `make generate` and commit the result. Never edit a generated `.scad` or `.kicad_sch` by hand, nor a board's placement (see Board layout).

Ruff and mypy skip the BOSL2 submodule. Ruff's formatter removes blank lines inside a bracketed list, so the panel descriptions group their components with `# …` comments instead.

`Panel.generate()` writes the faceplate next to the description, its pieces to `print/`, and the schematic, board, `io-map.md` and project files to `pcb/`. Imports are absolute (`from panel.commons import …`), so run it from the repo root.

[BOSL2](https://github.com/BelfrySCAD/BOSL2) is a git submodule at `panel/commons/BOSL2`, pinned to a release tag. `panels.scad` includes it with a path relative to itself, so no OpenSCAD library path setup is needed. Clone with `--recurse-submodules`, or run `git submodule update --init`.

`make faceplates` runs OpenSCAD from a pinned Docker image (`OPENSCAD_IMAGE` in the Makefile), the same one CI uses. With a local OpenSCAD 2025 or later, use `make faceplates OPENSCAD=openscad`. The render command it runs is:

```bash
openscad --hardwarnings --backend=manifold -o lights-left.stl panel/overhead/lights/print/a320-overhead-lights-left.scad
```

- **`--hardwarnings`:** without it, a missing library is only a warning. OpenSCAD then silently drops every call into it and exports a blank plate.
- **Manifold backend:** needs OpenSCAD 2025 or later and renders in seconds. OpenSCAD 2021.01 (the Ubuntu package) has no `--backend` option and needs more than 10 minutes on CGAL.
- **`include`, not `use`:** BOSL2 only works when it is `include`d. With `use`, its special variables are undefined.

`make pcbs` runs [KiBot](https://github.com/INTI-CMNB/KiBot) from a pinned Docker image (`KIBOT_IMAGE` in the Makefile: KiBot 1.9.1, KiCad 9.0.7). It uses the shared config `kibot.yaml`:

- **Outputs:** schematic PDF, layer prints, top and bottom renders, BoM, interactive BoM, gerbers and drill files plus a zip of them, and an HTML index (`*-navigate.html`).
- **Checks:** ERC and DRC. Both run before the outputs. DRC has `dont_stop`, so the outputs are still built, and `kibot -D` keeps going when an output fails (an empty board has no interactive BoM, for instance). `kibot -F` then makes the run fail at the end.

For a quick manual check, KiCad 9 is installed locally as a snap, so the CLI is `kicad.kicad-cli`. The snap has a private `/tmp`, so write its reports to the repo's `build/` (gitignored), never to `/tmp` nor loose in the home directory:

```bash
kicad.kicad-cli sch erc -o build/erc.rpt panel/overhead/lights/pcb/a320-overhead-lights.kicad_sch
kicad.kicad-cli pcb drc -o build/drc.rpt panel/overhead/lights/pcb/a320-overhead-lights.kicad_pcb
```

KiCad review skills from [kicad-happy](https://github.com/aklofas/kicad-happy) are pinned in `skills-lock.json` and their install folder `.agents/skills/` is gitignored (so ruff skips it). Restore them with `npx skills experimental_install`.

## CI

GitHub Actions workflows in `.github/workflows/` run on every pull request and on pushes to `main`:

- `python.yml`: `make lint`, `make typecheck` and `make test` on Python 3.10 (the `requires-python` floor) and 3.14. Each job installs a pinned pyenv (`PYENV_TAG` in the workflow), then lets the Makefile build `PYTHON_VERSION` from the matrix; pyenv's Pythons and `.tools/` are cached by pyenv tag and `make toolchain-key`, and the Python build libraries are installed only when the cache misses.
- `faceplates.yml`: `make faceplates` with the BOSL2 submodule checked out, then uploads the STLs as the `faceplates` artifact; then `make parts`, uploaded as the `parts` artifact.
- `pcbs.yml`: `make pcbs`, then uploads `build/pcb/` as the `pcbs` artifact, even when the checks fail. On pull requests it only runs when a PCB, the shared KiCad library, `kibot.yaml`, the Makefile or the workflow changes.

Lint workflow changes with `docker run --rm -v "$PWD:/repo:ro" -w /repo rhysd/actionlint:latest`.

## Faceplate generation

- Class hierarchy in `panel/commons/__init__.py`: `Component` → `PositionedComponent(id, x, y)` → `KorrySwitch`, `FlipSwitch`, `Potentiometer`, `RotarySelector`, `SevenSegmentDisplay`, `Label`. `Line`, `Polyline`, `Arrow` and `Arc` take points instead of a position.
- Each component emits two OpenSCAD snippets: `hole()`, which is cut from the backplate, and `outline()`, which adds raised markings.
- The Python keyword arguments map one to one onto a module pair in `panels.scad`: `korry_hole`/`korry_outline`, `switch_hole`/`switch_outline`, `pot_hole`/`pot_outline`, `selector_hole`/`selector_outline`, `display_hole`/`display_outline`, plus `label`, `line`, `polyline`, `arrow` and `arc_line`. A new component type, or a new label slot, needs changes on both sides.
- Synoptics, the flow diagrams some panels print in green, are drawn as raised lines like the separators: `Polyline` (brackets, and boxes when closed), `Arrow` (arrowhead at the end point), `Arc` (hops over crossing lines, and full circles for valves). `Label(direction='ttb')` writes vertical text, like the panel names down both sides.
- `write_scad` writes three parts: the `include` header, then `difference() { rounded plate; all holes }` (the plate is `Panel.plate`, strips included), then all outlines. Outlines are 0.4 mm white text and strokes on top of the 3 mm grey plate. With a `region`, it writes a piece: the same plate, intersected with the region.
- Each component also gives `keepouts()`, the boxes its hole and markings take (text sizes estimated with `CHAR_WIDTH` and `LINE_HEIGHT`; boxed labels count, open lines don't), and `segments()`, the lines it draws. Cuts stay out of keepouts; screws stay out of both.
- `ScrewHole`: a countersunk M3 hole (`screw_hole()`, for a flat head screw into the board's standoff). `Panel.faceplate_components()` adds one at each of the layout's screws, and a `RailHole` (`rail_hole()`, the same hole) at each of its rail screws.
- Rails: the panels are mounted on two 1515 aluminium profiles (15 × 15 mm, M3 slots, `RAIL` in `layout.py`), flush with the faceplates' sides; each faceplate is screwed into both, M3 countersunk screws into T-nuts in the profiles' front slots. The faceplate is the panel as drawn plus a `RAIL_STRIP` (10 mm) strip down each side: 330 mm wide for a panel drawn 310 mm wide. Its rail holes sit on the slots, 7.5 mm in from the side, near each corner and at most `RAIL_PITCH` (120 mm) apart, moved up or down to miss holes, labels and lines (`rail_screws`). The boards stay `RAIL_CLEARANCE` (2 mm) clear of the rails (`board_area`). The panels of a lane share its rails, so they are all drawn as wide (a test checks the lanes in `panel/overhead/lanes.py`).
- Physical dimensions all live at the top of `panels.scad`:
  - `board_gap`: 12 mm from the board's front to the faceplate's back, set by the toggle switches (MobiFlight's 12 mm panel-mount toggle): the standoffs' length, and the height every front part must fit under.
  - Korry: 15×15 mm cut-out, wide enough for a hollow button: the footprint's LEDs, 5 mm off center, shine straight through it. `KORRY_SIZE` and `OUTLINE_DISTANCE` in `panel/commons/__init__.py` repeat it for the keepouts, and a test checks they match.
  - Toggle switch: 12 mm through-hole, counterbored to 20 mm from 1 mm up. Only 1 mm of plate remains for the switch nut to clamp.
  - Potentiometer: 7 mm through-hole with a 12 mm counterbore, same idea.
  - Rotary selector: the Lorlin CK series the board's footprint matches. A 10.3 mm through-hole for its M10 × 0.75 bushing, with a 16 mm counterbore, and a 3.2 mm hole for its anti-rotation pin, 9.5 mm right of the center (`selector_pin_angle`): the pin sits in the gap between positions 1 and 12, which the footprint puts on the right. Position labels spread over `selector_span` = 90°, with a tick each; spans past 160° would reach the pin's hole.
  - 7-segment display: a window through the plate, `digits` × 10.5 mm + 2 mm wide and 12 mm high, for Kingbright SC39-11 digits (10.5 × 13.5 mm bodies) behind it. The label goes above, the unit to the right.
  - `tolerance` is added to through-holes only.
- Coordinates are in millimetres, origin at the bottom-left corner of the panel as drawn, Y up (OpenSCAD convention): the strips over the rails reach past it, the faceplate spans x = -10 to 320. KiCad uses Y down, so placing footprints from the same description needs a Y flip.
- The overhead lights faceplate was first written by hand, and the user is happy with it; keep new panels in the same style.
- `write_scad` computes the `include` of `panels.scad` relative to the file it writes, because OpenSCAD resolves includes from the including file's directory. Library paths are resolved from the source files (`PANELS_SCAD`, `KICAD_LIB`), never from the working directory.

## Panel electronics (`panel/commons/electronics.py`)

`panel_circuit(project, title, components, backlight, generator, leds, screws)` turns a panel description into a `PanelCircuit`: parts, nets and the MobiFlight assignments. `leds` and `screws` are the backlight LEDs' and mounting holes' positions, from the layout. `io_map` renders the assignments as Markdown. `io_blocks` renders them for the board's back silkscreen, in blocks of at most `SILK_LINES` entries (`SilkBlock`: a title, the entries, the connector to sit next to): inputs per chain, outputs (the backlight strings on one line), displays, pots and cable pinouts.

- **Supplies** (`RAILS`). `+5V` is the Arduino's, from the PC's USB, on the ribbons: the 74HC165s, the TLC5917s' logic, the pull-ups, the unused inputs and the pots. The Arduino's pins then only meet chips it powers itself, so neither side can power the other through them, and the pots share its ADC's reference (AVCC, 5 V): their readings don't move with the USB voltage. `+5VL` is the controller's regulator's, on the power cable: the Korry LEDs, and the MAX7219s, which feed their segments' current. `+12V`, on the power cable too, the backlight. The TLC5917's outputs are open drain, rated 20 V whatever its supply, so the LEDs can't power its logic.
- **Cables to the controller.** Each panel has up to three cables, carrying only the lines it uses (`PanelCircuit.cables`, `Cable`):
  - Input ribbon: +5 V, ground, then each used 74HC165 chain's clock, latch and data (`IN_A_*`, `IN_B_*`), then the MAX7219 chain's (`DISP_DIN`, `DISP_CLK`, `DISP_CS`) if the panel has displays.
  - Output ribbon: +5 V, ground, the TLC5917 chain (`LED_CLK`, `LED_LATCH`, `LED_DATA`), its dimming lines (`ANNUN_OE` for the Korry LEDs, `BACKLIGHT_OE` for the backlight; active low, on PWM pins), and up to three pots (`POT_A`, `POT_B`, `POT_C`).
  - Power: a 3-pin JST XH, `+12V`, `+5VL` and ground, if the panel has a backlight, Korry LEDs or displays.
  - `ribbon()` picks the smallest 2-row IDC header that fits (2×3, 2×4 or 2×5) and pads it with ground; more than 8 signals on one ribbon is an error. The cables are straight, and `io-map.md` lists their pinouts. On the board's back, each cable's pinout is printed beside its connector (`cable_blocks`); the MobiFlight numbers (`map_blocks`) are printed on the controller board, under the panel's port.
- **Inputs.** Each switch contact goes to a 74HC165 input, pulled up by its own 10k 1/4 W axial resistor (`PULL_UP`), next to the switch and attached to its contact (see Layout hints); the switch common goes to GND (MobiFlight reads a press as low). Unused inputs are tied to +5 V, with no resistor.
  - Contacts are allocated in description order: chain A takes the first 4 chips, chain B the next 4. MobiFlight chains at most 4, so a panel has at most 64 inputs.
  - In a chain, module 0 drives the cable's data line and each chip's serial input comes from the next chip. MobiFlight numbers the inputs `8 × module + bit`.
- **Outputs.** Each Korry LED cathode, and each backlight string, goes to a TLC5917 output. The drivers are constant current (`REXT` = 1.6k, about 12 mA), so the LEDs need no resistors.
  - The Korry LEDs come first; the backlight starts on its own module, so the two groups can be dimmed separately.
  - The whole chain is one MobiFlight output shift register, numbered `8 × module + output` with module 0 at the cable.
- **Components.**
  - `FlipSwitch(positions=2|3, momentary=False)`: an ON-ON switch uses contact C; an ON-OFF-ON switch uses A and C; B is the common.
  - `KorrySwitch(legends=(upper, lower))`: the push contact (NO1) is an input. The upper (pin 1) and lower (pin 9) LEDs are outputs named after their legends, with anodes on `+5VL`. A `None` legend leaves that LED off the board, so `legends=(None, None)` is a plain pushbutton (TEST, RAT MAN ON). The default `('UPPER', 'LOWER')` names the lights by position when the legends aren't known.
  - `SevenSegmentDisplay(digits, text, unit)`: on the input ribbon's `DISP_*` lines; one SC39-11 digit (0.39", common cathode) per digit, on a MAX7219 (DIP-24, on `+5VL`, RSET 27k to it, about 20 mA a segment). The cable's `DISP_*` lines reach the chain through a 4.7k resistor each (`DISPLAY_SERIES`), by its first chip: the Arduino's lines are powered from USB, so with the 12 V off they would feed the chips through their inputs' clamp diodes; under 1 mA then. A MAX7219 drives 8 digits; a display never spans two, and MobiFlight chains up to 8. MobiFlight writes a display's text from the highest digit line it uses down, so digits are wired left to right on descending DIG lines; `io-map.md` lists them in that order.
  - `RotarySelector(positions=[...])`: a Lorlin CK rotary switch with as many ways as positions, so its fixed stop allows no other position (`ROTARY_SWITCHES`): 3 positions take a 4P3T (`a320:SW_Rotary_4x3`, pole A only), 12 a 1P12T (`Switch:SW_Rotary_1x12`). Other counts are an error (`SELECTOR_WAYS`). The 2P6T would fit the footprint (pole A: ways 1 to 6, common 13); the 3P4T puts its commons elsewhere. Each position (pins 1 to n) is an input; pole A's common (pin 13) goes to GND. Both use the `a320:rotary_switch_Lorlin_CK` footprint.
  - `Potentiometer`: the wiper goes to a cable analog line; MobiFlight only reads pots on the Arduino's analog pins, so there are at most 3 per panel.
  - `Backlight(pitch=30, leds_per_string=3)`: LEDs spread over the board about `pitch` mm apart (the layout places them), in strings on +12 V. Three white LEDs (about 3 V each) leave the TLC5917 enough headroom.
  - Mounting holes: a `Mechanical:MountingHole` (M3, `H` references, not in the BoM) at each screw.
- **Datasheets.** `DATASHEETS` gives the parts drawn with a generic symbol their own (`Part.datasheet`), by footprint: the PTV09A pot, the JST XH and the GCT barrel jack. The MTS-102 toggle, sold under many brands, has no manufacturer's datasheet; generic resistors, capacitors, LEDs and headers have none. The others come from their symbols.
- **Layout hints.** `Part.position` puts a part on the board's front at a faceplate position: switches, Korrys, pots, selectors, display digits (centered behind the window, 10.5 mm apart), LEDs, mounting holes. `Part.near` keeps a satellite next to the part it supports: a pull-up next to its switch, decoupling and bulk capacitors, `REXT`, `RSET` and the display lines' resistors next to their chip, the power cable's capacitors next to its connector. `Part.attached` (part, pin) draws a resistor off the pin it supports in the schematic, wired to it: a pull-up off its switch's contact, `REXT` off the TLC5917's R-EXT (15), `RSET` off the MAX7219's ISET (18), the display lines' resistors off its DIN, CLK and LOAD (1, 13, 12).
- **Names.** Net names come from component ids (`ENG 1` → `ENG_1_PUSH`), and colliding names are an error. References are conventional (`SW`, `RV`, `U`, `R`, `C`, `D`, `J`); the value is the component id.
- **Footprints.** All parts are through-hole, from `FOOTPRINTS`: DIP-16 chips, and the `a320` footprints for switches, Korrys and pots. Resistors lie down (10.16 mm pitch).
- **Workflow.** Change the description and run `make generate`: it rewrites the board's placement and keeps its routing. Route in KiCad, save, then run `make generate` again before committing: KiCad saves the file its own way, and the tests compare it with the generator's.

## Board layout (`panel/commons/layout.py`)

`lay_out` places a panel's board, in panel coordinates (mm, y up), in this order:

1. **Faceplate cuts** (`faceplate_cuts`): straight vertical cuts through the whole plate, strips included, as close to equal pieces as possible, outside every keepout grown by 1 mm. Each piece fits `PRINT_BED` (Prusa MK3S, 250 × 210 mm) less `PRINT_MARGIN`: every panel is cut once.
2. **Rail screws** (`rail_screws`): down each side, on the rails' slots (see Faceplate generation). Each piece is screwed to the rail behind its outer side.
3. **Board size.** The boards of panels as wide span the same columns (`board_columns(width)` in `panel.py`: the union of those panels' front parts), so the center lane's boards are all 290 mm wide and the side lanes' 128 mm; they must stay clear of the rails. Each is as tall as its front parts need, grown 5 mm at a time while the rest doesn't fit, and stays 3 mm inside the faceplate's top and bottom.
4. **Screws** (`_screws`): at least 3 per faceplate piece, near the corners of the board behind it (and every `SCREW_PITCH` along long edges), moved to the nearest spot clear of the faceplate's holes, labels and lines and of the board's front parts. The board holds the pieces together. The standoffs are `board_gap` (12 mm) long.
5. **Supports** (`_place_supports`): the parts `near` a front part, such as a switch's pull-ups, on the back, each at the free spot closest to it, before the backlight takes the room.
6. **Backlight** (`_leds`): one LED per `pitch` cell, moved to the nearest free spot of its cell, clear of the supports too, chained into strings snaking through the rows. LEDs past a whole number of strings are dropped.
7. **Back parts** (`_place_back`): everything without a position, flipped onto the back as KiCad flips footprints. In circuit order, each goes to the free 1.27 mm grid point closest to its `near` part, or to the centroid of the parts it shares signal nets with.
8. **Pinouts**: each cable connector is placed with its pinout (`cable_blocks`, 1 mm text on the back silkscreen) right beside it, on its right as read from the back (`BackSide.find`'s `label`). The text only avoids what comes through from the front (pads, cutouts and screw heads: `silk_keepouts`), the back parts and the board edge, so it can sit behind a front part's body. The board is first sized for its parts alone, then grown for the pinouts; if they still don't all fit on a board as tall as the faceplate, the smallest board takes those that fit with their connector, then, once the parts are placed, the others at the free spot closest to their connector within `LABEL_REACH` (5 mm); the rest are left out (`io-map.md` has them all): OXYGEN, CALLS and WIPER's outputs and power pinouts. If a pinout placed with its connector takes the room a later part needs, the parts go first, then every pinout that way. Then the board's title, if it fits.

- Keepouts are a footprint's courtyard plus its silkscreen and board cutouts (`Footprint.keepout`: the Korry's 22 × 20 mm body and slots are larger than its courtyard). All parts are through-hole, so every keepout blocks both sides. Parts keep 1 mm (`CLEARANCE`) from each other and from the board edge.
- `ANCHORS` gives the center of footprints whose origin isn't (digits, LEDs), so that a `position` is the part's center.
- `Layout.placements()` converts to KiCad coordinates: y down, the top-left corner of the panel as drawn at `ORIGIN` = (50, 40) on the A3 page. `Layout.pieces()` gives the pieces' regions for `write_scad`.

## KiCad writers (`panel/commons/kicad/`)

Write KiCad 9 schematics and boards from a `Circuit`: a list of `Part`s (reference, library id, value, footprint, net per pin number, layout hints).

- `sexpr.py`: a small S-expression parser and writer. Atoms stay text, so numbers round-trip exactly; quoted strings are `QStr`.
- `symbols.py`: loads `.kicad_sym` libraries, flattens derived symbols (`extends`), and gives pin positions and symbol extents. `Libraries()` loads `kicad-lib/stock/*.kicad_sym` (nickname = file name) and `kicad-lib/*.kicad_sym`.
- `schematic.py`: `write_schematic` lays parts out in titled sections, flowing left to right, on the smallest paper from A3 to A0 that fits.
  - Pins aren't wired to each other. Each connected pin gets a 2.54 mm wire stub ending in a net label, or a power symbol for `+5V`, `+5VL`, `+12V` and `GND`. Unconnected pins get a no-connect flag, so ERC stays clean.
  - Except a part `attached` to another's pin (a two-pin part, one pin on that pin's net), drawn off that pin and wired to it, as the WING ANTI ICE pull-up was first drawn by hand: a wire out to a joint (`ATTACH_REACH`, 11.43 mm), which carries the net's label (it names the net as the board does, and joins it to the other parts on it), the part standing up or down from the joint (upright, turned 180° to stand down), and its far stub's power symbol or label. A part alone on its side of its host stands where its joint is closest; several on one side stand clear of each other: the top one up, the bottom one down, those between up, their joints past the labels above. Attached parts aren't laid out in the sections: they come with their host, whose extents include them.
  - `Circuit.check` rejects unknown pins, duplicate references and signal nets with a single pin.
  - UUIDs are `uuid5` of the project and the element, so regenerating an unchanged circuit writes an identical file and KiCad keeps the schematic–PCB links. `root_uuid(project)` is the root sheet's.
  - Symbols are placed unrotated, on a 2.54 mm grid. Power symbols are rotated to point away from their pin.
  - Symbol instances take `in_bom` and `on_board` from the library symbol: mounting holes stay out of the BoM, as their footprints do.
  - The `Datasheet` field is the part's own (`Part.datasheet`) or else the symbol's.
- `footprints.py`: loads footprints from `kicad-lib/stock/*.pretty` and the project `.pretty` libraries: pads, courtyard, keepout.
- `board.py`: `write_board(circuit, Board(placements, outline, texts), path, routing=)` writes a board from the empty board's header.
  - Each footprint is embedded with its pads on the circuit's nets: local labels as `/NAME`, power nets as they are, unconnected pins named as KiCad names them (`unconnected-(U1-~{Q7}-Pad7)`, the pin name left out when it is the number). Its `path` links it to its symbol (`symbol_uuid`), so KiCad's parity check passes.
  - Back footprints are flipped top to bottom, as KiCad does: then they match their library copy.
  - Each footprint gets the part's datasheet, added as a hidden field when the library footprint has none, as KiCad's update from the schematic does.
  - UUIDs are `uuid5` of the project and the element: an unchanged board is written identically.
  - The outline is an Edge.Cuts rectangle.
  - `Text`s go on the silkscreen, centered, or as `block`s anchored at the start of their first line as read. The back is read mirrored, so a back block (KiCad's `justify left top mirror`) grows left of its anchor and down. `text_extent` estimates a block's size from KiCad's stroke font as measured: 1.0 × size per character, 1.62 × size per line.
  - `routing`, the board being replaced: its `setup`, tracks, vias and zones are kept, their net codes renumbered by net name.
- `project.py`: `write_project` points a project at the generated root sheet and writes `sym-lib-table`/`fp-lib-table` for the shared libraries. A new project starts from `empty.kicad_pro` and `empty.kicad_pcb`, saved by KiCad 9's `pcbnew`: KiBot crashes on minimal hand-written ones.
- `tests/schematic_nets.py` rebuilds connectivity from a written schematic's geometry, independently of the writer, turned symbols included. Tests compare it to the `Circuit`. KiCad's own netlist export (`kicad.kicad-cli sch export netlist`) gives the same nets, but for the power flags it leaves out.

## KiCad libraries (`panel/commons/kicad-lib/`)

Shared by every board; `README.md` there lists sources and licenses.

- `a320`: project parts. The Korry switch symbol and footprint are original. The toggle (`ToggleSwitch_MTS-102_SPDT`) and pot (`Potentiometer_Bourns_PTV09A-1_Single_Vertical`) footprints were copied from the user's synth repo, with their 3D models (`a320.3dshapes/`). The rotary footprint (`rotary_switch_Lorlin_CK`), also from there, matches the Lorlin CK series (CK-1049: positions on a 22.2 mm circle, commons on 7.7 mm). The `SW_Rotary_4x3` symbol is original, after Lorlin's CKS datasheet (same form, fit and function as the CK): pole A's common on pin 13, its ways on 1 to 3; B on 14, 4 to 6; C on 15, 7 to 9; D on 16, 10 to 12. `Sx39-1xxxxx`, the display digit, is KiCad's footprint with a model of its own: KiCad 9.0.7 ships none for it. Footprints reference the models as `../a320.3dshapes/…`, a path KiCad resolves from the `.pretty` folder, so it works at any project depth.
- 3D models: every footprint placed has one except the mounting holes. `python -m panel.commons.kicad.models` writes the ones KiCad and the synth repo don't have, as VRML boxes and cylinders after the parts' datasheets: the SC39-11 digit, the Lorlin CK rotary switch (its 50 mm shaft uncut) and the Mega 2560 Pro on its female headers. The Korry's comes from our own design instead: its housing with its tabs, button and legend at rest, sized from the settings of `parts/korry-switch/korry.scad` and `panels.scad` (`scad_settings` reads their numbers; the derived sizes repeat `korry.scad`'s formulas). Run the generator again after changing them. A test checks they're up to date, and that every model a footprint references exists (KiCad's own only where KiCad is installed). Check them with `kicad.kicad-cli pcb render --perspective --rotate 310,0,20 -o build/board.png <board>` (the CLI takes no negative angle).
- `arduino-library`: the Arduino Mega 2560 Pro socket, vendored from Alarm-Siren's arduino-kicad-library (CC-BY-SA 4.0), with a generated 3D model in `arduino-library.3dshapes/`. The symbol came from the user's old schematic, already in KiCad 8 format; upstream's file is KiCad 6.
- The `a320` and `arduino-library` footprints are in KiCad 9 format (upgraded with `kicad.kicad-cli fp upgrade --force`), so they embed as they are in KiCad 9 boards.
- `stock/`: copies of the KiCad 9.0.7 stock symbols (`<Lib>.kicad_sym`, flattened) and footprints (`<Lib>.pretty/`) the generators place, so generation works without KiCad (CI). Generated files keep the stock library ids (`74xx:74HC165`, `LED_THT:LED_D3.0mm`), so KiCad links them to its own libraries. Refresh them, for instance for the KiCad 10 upgrade, with `python -m panel.commons.kicad.vendor <KiCad share dir>` (`/snap/kicad/current/usr/share/kicad` here); the lists are `STOCK` and `STOCK_FOOTPRINTS` in `vendor.py`.
- Project lib tables point to the libraries with `${KIPRJMOD}/<relative path>/…`.

## Panels

The overhead's center lane, top to bottom, every panel drawn 310 mm wide, on a 330 mm faceplate (the strips over the rails):

| Package | Panels | Size (mm) |
| --- | --- | --- |
| `panel.overhead.fire_hyd_fuel` | FIRE, HYD and FUEL, stacked | 310 × 203 |
| `panel.overhead.elec` | ELEC | 310 × 99 |
| `panel.overhead.air_cond` | AIR COND | 310 × 112 |
| `panel.overhead.lights` | ANTI ICE and CABIN PRESS; EXT LT, APU, INT LT and SIGNS | 310 × 130 |

The side lanes, beside it, each on its own rails, every panel drawn 150 mm wide, on a 170 mm faceplate:

| Package | Lane | Panels | Size (mm) |
| --- | --- | --- | --- |
| `panel.overhead.adirs` | left | ADIRS, a blank strip, FLT CTL (ELAC 1, SEC 1, FAC 1) | 150 × 187 |
| `panel.overhead.gpws` | left | EVAC, EMER ELEC PWR, GPWS, RCDR | 150 × 160 |
| `panel.overhead.calls` | left | OXYGEN, CALLS; RAIN RPLNT and WIPER | 150 × 116 |
| `panel.overhead.cargo_smoke` | right | FLT CTL (ELAC 2, SEC 2, SEC 3, FAC 2), CARGO SMOKE, VENTILATION, ENG MAN START; WIPER and RAIN RPLNT | 150 × 196 |

- In the cockpit, FIRE, HYD, FUEL, ELEC and AIR COND each span the column; ANTI ICE and CABIN PRESS sit side by side, merged in the lights panel. FIRE, HYD and FUEL are stacked into one panel, so the column takes four panels.
- The side lanes are a little less than half as wide as the center one in the A320 (the aviationhunt.com cockpit picture). Ours are 150 mm as drawn (`side.WIDTH`): the narrowest that takes GPWS's and CARGO SMOKE's five Korrys in a row, 26 mm apart (`side.PITCH`; a Korry's footprint is 22 mm wide), close to the A320's proportions. Each side panel stacks the A320's small panels top to bottom, as in the lane, each a section: its name on top, a row of controls (`side.columns`), a line under it. ADIRS has the A320's blank strip under it; the sections of the GPWS and right lane panels are 2 mm taller than the grid's: these narrow boards are dense, and the room was left for the printed I/O map, which the controller board now prints instead.
- On the side panels, guarded pushbuttons are plain Korrys (guards aren't modeled), round pushbuttons (tests, CVR ERASE, CALLS, RAIN RPLNT) Korrys without lights (`legends=(None, None)`), and the lights without a switch (ON BAT, PASSENGER SYS ON, the cargo SMOKE lights) Korrys, their push contact unused.
- Still planned, in `panel/overhead/lanes.py`: the 3rd audio control panel, at the top of the right lane, and the aft overhead's panels (MAINT; ELT, CKPT DOOR, DATA LOADING), above the center lane, on its rails. Each `planned(title, rows, controls, width)` lists what its rows hold (counted on the reference pages) and is estimated as tall as as many rows of the lights panel (130 mm for 3). The circuit breaker panels are left out. Describe one, then replace its `planned` with its `PANEL`: tests check every overhead panel is in a lane once, and that the overview is up to date.
- The center lane's layouts follow the reference pictures on the aviationhunt.com A320 panel pages linked from `TODO.md`, scaled to 310 mm: positions are picture pixels converted by an `at(px, py)` function (AIR COND lists the converted millimetres). Synoptics, vertical panel names, boxed and bracketed labels are copied from the pictures. Our Korry switches are smaller than the real ones, so labels sit at the pictures' positions rather than against the switches.
- Not modeled yet: guards (ENG and APU FIRE, RAT MAN ON, BLUE ELEC PUMP, IDG, RAM AIR), the large FIRE pushbuttons and the round TEST pushbuttons (all Korry switches here).
- Boards: the center lane's 290 mm wide (x = 8 to 298), the side lanes' 128 mm (x = 11 to 139), placed but not routed. Each center faceplate is cut in two near its middle, between holes and labels; the side faceplates print whole.
- Preview a faceplate without a slicer: `openscad --render --projection=ortho --camera=0,0,0,0,0,0,0 --viewall --autocenter --imgsize=2000,1300 -o top.png <project>.scad`, with the same Docker image and `--backend=manifold`. Compare it with the reference picture.

## Controller board (`panel/commons/controller/`)

An Arduino Mega 2560 Pro (socket footprint) that MobiFlight runs on, with a port for each panel in `PANELS`: the center lane's four. The side lanes' panels aren't on it yet; with the dimming lines shared, the Arduino has the pins for them (check MobiFlight's limits on shift register devices first). Each port mirrors its panel's cables: same connectors, same pinouts. `python -m panel.commons.controller` writes its schematic, its board and `pin-map.md`, the Arduino pin behind each cable line, to `pcb/`. Generating it imports the panels, so regenerate it after changing a panel's cables.

- Port pins (`port_pins`): only the lines a panel uses get a pin. The dimming lines are shared by every port (`DIMMING_PINS`): `ANNUN_OE` on D2 dims every panel's Korry annunciators (the A320's ANN LT switch), `BACKLIGHT_OE` on D3 every backlight (OVHD INTEG LT), each one MobiFlight PWM output. Each port's other lines take a run of adjacent pins of one of the module's two long headers (`HEADERS`: D4–D31 along its power pins, D32–D53 along its analog pins and around its end), the ports alternating between them (`port_header`), its pots adjacent analog pins from A0 up. D0/D1 (USB serial) and D13 (the module's LED) aren't used. `pin-map.md` lists the pins left free, for inputs MobiFlight can't read through shift registers, such as encoders.
- Power: the Arduino runs from the PC's USB, and its 5V pins power the ribbons' `+5V`, the panels' logic (see Panel electronics: Supplies): the center lane's 21 TLC5917s draw about 170 mA (250 mA at most), the pull-ups up to 45 mA, the module about 50 mA, within a USB 2 port's 500 mA. A 12 V barrel jack feeds the power cables' `+12V` and a Murata OKI-78SR-5/1.5 switching regulator, which powers their `+5VL`: the center lane's 87 Korry LEDs draw about 1 A, all lit, more than a USB port supplies. The two 5 V supplies never meet, only their grounds. The lines between the Arduino and the ports have no resistors: every chip on them runs from the Arduino, but the MAX7219s, which have theirs on the panel board.
- Protections: the 12 V input goes through a resettable fuse (Bel Fuse 0ZRE0150FF, 1.5 A), then a 1N5822 Schottky diode against a reversed plug; a P6KE18CA TVS diode across the rail clamps spikes, and an overvoltage trips the fuse.
- Board (`board()`): the Arduino in the middle; each port's connectors on its pins' side, above the module for the top header and below it for the bottom one, centered on its pins, `P1` to `P4` on the silkscreen between them; the power parts in a column on the left, the 12 V jack opening on the bottom edge; an M3 hole in each corner. On the back, each port's pin map (`pin_blocks`) and its panel's MobiFlight I/O map, by its connectors, clear of the pads (`BackSide`); the board widens until they fit. The vendored Arduino footprint has two mirrored-text DRC warnings of its own.

## PCB notes

- The boards are placed, not routed: `kibot.yaml` sets `ignore_unconnected` until routing is done. DRC is otherwise clean of errors; the warnings left are silkscreen overlaps (display digits side by side, references over bodies).
- The lights board replaces the earlier hand-drawn design (Arduino on board, LED1642 drivers, no tracks).
- The Korry footprint: LED on pads 1/2 and 9/10, DPDT on 3–8 at 2.5 mm pitch, plus two 1×10 mm Edge.Cuts slots at x = ±9.5, for the housing's locating tabs. It is tested on hardware, with 8 × 8 mm self-locking switches (the inner square on its silkscreen): the LEDs overlap the switch's body, so they stand on its top, their legs clear of it.
