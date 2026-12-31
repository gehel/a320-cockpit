# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

3D-printed panels and their PCBs for a home A320 cockpit simulator. Each panel is one Python description, positioned components with their labels and electrical details (e.g. `panel/overhead/lights/__init__.py`), that generates its 3 mm OpenSCAD faceplate (cut in pieces that fit the printer), its KiCad schematic and its board's placement. Freerouting routes the boards. The overhead's forward lanes are described (see Panels); their boards are placed and routed.

The boards are built for [MobiFlight](https://www.mobiflight.com/): the controller's Arduino runs its firmware, so every chip must be one it supports (74HC165 inputs, TLC5917 LED drivers, MAX7219 displays), within its limits (see Panel electronics).

## Commands

```bash
make install      # BOSL2 submodule, uv, Python, Poetry (in .tools/) and the dependencies in .venv
make check        # ruff check + format --check, mypy, reuse lint (make licenses), pytest with coverage
make format       # ruff format + safe fixes
make generate     # every __main__.py: the panels, the overhead's overview, the controller
make faceplates   # render every print/*.scad, and the faceplates cut in pieces whole, to build/faceplates/, STL and 3MF, and a PNG of each faceplate (OpenSCAD in Docker)
make parts        # render the printed parts (the Korry's, the round pushbutton's, the knobs, the guards, the standoff, the digits' spacer) to build/parts/, STL and 3MF
make legends      # lay the Korrys' legends out to print on transparency film, A4 and 10 × 10 cm, plain and mirrored, into build/legends/ (generated, not committed)
make route        # Freerouting: route the boards (BOARDS=… for some), then make generate
make pcbs         # KiBot in Docker: ERC, DRC and outputs into build/pcb/<area>/<panel>/
make bom          # KiBot: every board's parts together, into build/pcb/bom/ (HTML, CSV)
make kit          # all of the above, then what it takes to build the panels into build/kit/ (panel/kit.py), and Printables' files into build/printables/
make release      # tag the version on main as pushed, and push the tag: CI's Release workflow publishes it
.venv/bin/python -m panel.release bump minor                              # the version: the last release's next minor
.venv/bin/pytest --no-cov tests/test_commons.py::test_label_has_no_hole   # one test
.venv/bin/python -m panel.overhead.lights                                 # one generator, from the repo root
```

## Rules

- After changing a description or a generator, run `make generate` and commit the generated files with it: the tests compare the committed faceplate, pieces, schematic, board and `io-map.md` with what the description generates. Never edit a generated `.scad` or `.kicad_sch`, nor a board's placement, by hand.
- Regenerating keeps a board's routing (setup, tracks, vias, zones), even when its parts move: after changing a panel's placement, route its board again (`make route BOARDS=…`). Tracks edited in KiCad 10 survive `make generate` the same way.
- The controller is generated from the panels' cables: `make generate` covers it, a single panel's generator doesn't.
- Imports are absolute (`from panel.commons import …`): run everything from the repo root.
- pytest turns warnings into errors. Ruff's formatter removes blank lines inside a bracketed list, so panel descriptions group their components with `# …` comments.
- `parts/korry-switch/previous/` is a bought model whose license forbids redistribution: it is gitignored, never commit it.
- `parts/guard/photos/` holds the user's photos of a toggle switch, gitignored: their EXIF data holds a GPS position, never commit them. Nor the build log's photos as taken (`doc/build-log/originals/`, gitignored): commit copies without metadata (see Layout).
- `Lights v2.stl`, in the repo root, is a lights panel the user bought: a reference for the markings' sizes, gitignored (`*.stl`), never commit or publish it.
- Keep new panels in the style of the lights faceplate: it was first written by hand, and the user is happy with it.
- The Korry footprint is tested on hardware, with 8 × 8 mm switches, self-locking and momentary (the LEDs stand on the switch's body): don't move its pads.
- Every file takes a license, which `REUSE.toml` gives it (the REUSE specification; `LICENSE.md` explains them, `LICENSES/` holds their texts): the panels' sources and drawings (`.scad`, `.FCStd`, the overview, the list of controls) CC0-1.0, the boards' (every `pcb/` folder, the KiCad libraries) CERN-OHL-P-2.0, the rest, the code and the documentation, Apache-2.0. What comes from elsewhere keeps its own, or `LicenseRef-NotLicensed` when it isn't ours to license (the screenshots, makers' 3D models): add its annotation. `make licenses` (in `make check`) fails on a file without one.
- The README says how the project uses AI, and so does the Printables page: keep them true as that changes.
- The project has one version, `pyproject.toml`'s, semantic (MAJOR.MINOR.PATCH): `VERSION` (`panel/commons/kicad/version.py`) reads it, every board's back prints it beside its barcode, with the commit it is built from, and the title blocks carry it as their revision. A test fails when the changes since the last release take a higher level than the version says (see Releases): bump it with `python -m panel.release bump <level>`, then `make generate`, in the commit that makes the change. Never edit `release.json`: the Release workflow writes it.

## Layout

The tree follows the cockpit's grouping, `panel/<area>/<panel>/`:

- `__init__.py`: the description, a `Panel` named `PANEL`; `__main__.py` calls `PANEL.generate()`.
- `<project>.scad`: the whole faceplate, to preview, and for a bed that takes it whole; `print/`: its pieces, what gets printed.
- `pcb/`: the KiCad project. The schematic, the board and `io-map.md` (the MobiFlight numbers and the cables' pinouts) are generated.

`panel/overhead/side.py` holds the side lanes' width and grid, `center.py` the center lane's names down the sides. `panel/overhead/lanes.py` holds each lane's stack of panels, built and planned; `python -m panel.overhead` draws them to `overview.svg`, each faceplate with its holes and markings (`panel/commons/drawing.py`), and lists their controls in `controls.md` (`panel/commons/controls.py`): each one's kind, positions, guard and lights, and how many of each. It also writes the Printables page's lists (`doc/printables.md`, see below). `make legends` (`python -m panel.overhead.legends`, on the kit's Python) lays their Korrys' legends out into `build/legends/`, generated for each build rather than committed: `legends-A4.svg` (`panel/commons/legends.py`), one A4 sheet to print on transparency film: a square for each Korry, cut to its button's recess (`korry.scad`'s `legend_rim` and `legend_fit`), black but for its legends over the button's windows, a pushbutton's lower one in a box as the A320's (`KorrySwitch.boxed`: OFF, ON, ALTN…; a `KorryLight`'s aren't), the same legends side by side, in a block with cut marks on every line, and notes that say which switches take each. Each FIRE pushbutton takes a wider piece, the other way round: clear, FIRE and PUSH black on it, in a column beside the notes. Its text takes Arial's metrics (`text_width`), which Liberation Sans shares, to fit the legends and wrap the notes; it raises if the sheet overflows. It lays the same pieces out for film cut in 10 cm squares too (`small_sheets`: `legends-10x10cm-1.svg`…, as many as they take, the squares five rows of six a sheet, then the FIRE pushbuttons' pieces), each sheet numbered, with a scale bar and a line on printing it, inside a margin the printer leaves (`SMALL_MARGIN`), without the notes: the A4 sheet says which switch takes each. Each sheet also comes mirrored (`legends-A4-mirrored.svg`, `legends-10x10cm-mirrored-1.svg`…), to print on the film's back face, glued printed side down: the same sheet seen from behind, its title and instructions saying so (the 10 cm ones reserve room for the longer instructions, so both lay their pieces out the same). `sheets` names them all.

`panel/kit.py` gathers the build kit from `build/` into `build/kit/`: a folder for each board (`overhead/<panel>/`, `controller/`) with its faceplate's pieces (STL and 3MF) and, when it takes several, the whole faceplate (`faceplate/whole/`, for a larger bed; the README gives each faceplate's size), its fabrication zip, assembly guide, BoM, schematic and renders (`BOARD_FILES`) and its MobiFlight map, then `bom/`, `printed-parts/` (with the legend sheets, A4 and 10 cm, plain and mirrored, from `build/legends/`), `mobiflight/` (MobiFlight's configuration, see below), `licenses/` (the boards', the panels' and the configuration's, `LICENSES`) and a README it writes, the build steps (the hardware list comes from README.md's). It needs only Python's standard library (`KIT_PYTHON`, `python3`): CI runs it without the project's environment. Its README gives the version and the commit, as the boards print them.

`panel/mobiflight/` holds the controller's MobiFlight configuration for the Fenix A320, generated (`python -m panel.mobiflight`, in `make generate`): the Arduino's devices (`a320-overhead.mfmc`) and the project that links them to the simulator (`a320-overhead-fenix.mfproj`), as MobiFlight 11.4 saves them. Only the panels in `LINKED` are in it, AIR COND and the lights so far; the kit holds both files, and its README says how to load them and which panels they cover. To add one, describe its links in a `fenix.py` beside its description (`BINDINGS`, by component id: `push`, `toggle`, `selector`, `knob`…, from `panel/commons/mobiflight.py`, which writes the files) and list it. The pins and the numbers come from the circuits, and a control without its link is an error. `panel/commons/mobiflight.py` says which way the toggles and the pots read (a pot's reading falls clockwise). The variables come from HubHop's Fenix presets; displays aren't handled yet. It hasn't been tried on hardware nor in the simulator.

`doc/` holds the documents for builders. `doc/build-guide.md` is the build in order, short: it links to the README's sections, the maps and the kit's `…-ibom.html` for the details, which stay there. List a new panel in its table (a test checks). `doc/printables.md` is the model's page on Printables: its settings, then its description, to paste. Printables has no API to upload to, so a release's files go on the page by hand. `panel/printables.py` gathers them into `build/printables/` (`make kit`), one folder deep: each faceplate in its panel's folder (`lights/`), its pieces and the whole one, every printed part in `parts/`, all as STL and 3MF under the same names, a picture of each faceplate in `images/` (`make faceplates` renders them, `IMAGE_VIEW`), the legend sheets, `controls.md` and the page. The page's blocks between `<!-- generated: <name> -->` and `<!-- end -->` (the version and its links, the faceplates by lane, the printed parts and their counts) come from the descriptions: `python -m panel.overhead` writes them, and a test checks; edit the rest by hand.

`doc/build-log/README.md` is the build log: an entry for each step of the build, newest first, with its date, what is on the board and what is still to come. Its photos are named `<date>-<panel>-<view>.jpg`: copies of the originals, 2000 px on their long side, in sRGB, the right way up, without any metadata. The README shows the latest of them.

`panel/compatibility.py` says what each level of the version covers, and fingerprints it; `panel/release.py` handles the version, the release's record (`release.json`) and its notes (see Releases).

`panel/commons/`:

- `__init__.py`: the components and the faceplate writer (`write_scad`);
- `panel.py`: `Panel`, and `all_panels()`, which finds every `PANEL`;
- `electronics.py`: a panel's circuit;
- `layout.py`: its board layout and faceplate cuts;
- `geometry.py`: `Box`;
- `font.py`: Arial's advance widths, which Liberation Sans shares (`text_width`), to measure the faceplates' and the legend sheet's text;
- `overview.py`: the lanes as SVG;
- `drawing.py`: a faceplate's holes and markings as SVG, as `panels.scad` makes them, for the overview;
- `controls.py`: their controls, as markdown;
- `legends.py`: their Korrys' legends, to print;
- `kicad/`: the schematic, board and project writers, the 3D models, the library vendoring and the routing (`route.py`);
- `panels.scad`: the OpenSCAD modules and every physical dimension, with BOSL2 as a submodule pinned to a release tag;
- `kicad-lib/`: the shared KiCad libraries;
- `controller/`: the controller board.

`parts/` holds printed parts that belong to no single panel:

- `korry-switch/korry.scad`: the Korry pushbutton, our own design; its header explains it. With `control="fire"`, the FIRE pushbutton: the same parts, two Korrys wide, over two of its switches and their four LEDs, the button printed in translucent red;
- `pushbutton/pushbutton.scad`: the round pushbutton's cap, on a tactile switch's 15 mm actuator (`tact_height`), in the same style, its base (`base_dia`) wider than the faceplate's hole, which holds it in;
- `knob/knob.scad`: the pots' knobs, after the A320's (`KNOBS`, and `SELECTOR_KNOB`): the temperature selectors' (a bar narrowing to a pointer past its skirt), LDG ELEV's (a straight bar) and the integral lighting dimmer's (fluted), each a `part`, its line a groove to paint. Each pushes onto the pot's D shaft, its bore's ceiling on the shaft's end, `knob_gap` over the faceplate's markings, a hub around the bore however narrow its grip. The bore also turns it: halfway through the PT01's travel its flat faces its terminals, above the shaft on every board, and a knob's pointer stands `<knob>_pointer` clockwise of the flat, so that the temperature and dimmer knobs point straight up halfway and LDG ELEV's at AUTO at its counterclockwise stop, where the MobiFlight configuration reads AUTO. The rotary selectors' (`selector`, the temperature knob's bar on a taller skirt, hollow around the switch's bushing) goes on an RS264's knurled shaft (`rotary_*`: 18 teeth, 6 mm over them, 12 mm past the bushing, both measured on its drawing, not on a switch), at any of 18 angles: `selector_pointer` corrects what is left;
- `guard/guard.scad`: the guards, in the same style: a flip-up cover over a Korry, a FIRE pushbutton or a guarded round pushbutton (on its outline), or a flat one over a toggle, hinged at its side, a V notch in its free edge closing around the lever (as the A320's CARGO SMOKE discharge switches'), its barrel on a 1.75 mm filament pin through two blocks beside it. Each block takes a short M3 heat-set insert, for an M3 × 6 countersunk screw from the faceplate's back, and a 3 × 2 mm magnet that faces one in the cover's cheek, a little lower, to hold it down closed. The overhead faces down, so gravity opens the covers;
- `standoff/standoff.scad`: the standoff between a board and its faceplate, one at each screw: a hexagon `board_gap` long, which the M3 screws cut their thread in, from each end. It is no wider than the room the boards keep around each screw (a test checks), so it has no foot: it prints lying on a flat side;
- `digit-spacer/digit-spacer.scad`: the spacer under a display's three digits, which raises them toward the faceplate, as tall as their leads allow: `lead_length` (6 mm) less `pcb_thickness` (1 mm, the user's boards) and `lead_protrusion` (1 mm, to solder). Tests check its slots against the footprint, and that every display has its `digits`;
- `support-mcdu-throttle.FCStd`: FreeCAD;
- `korry-switch/korry/`: a drawsvg experiment, with its own `requirements.txt` outside the Poetry env.

## Toolchain

- **Python:** the Makefile installs it in `.tools/`, whatever Python the system has (only `make`, `curl` and `tar` come from it):
  - uv at `UV_VERSION`, from its GitHub release;
  - Python at `.python-version` (3.11.18, the `requires-python` floor), a prebuilt one that uv installs (`--no-bin`: nothing in `~/.local/bin`) and checks against the checksums it ships with, linked as `.tools/python-<version>`; `make check PYTHON_VERSION=3.14.10` picks another. A Python newer than the pinned uv takes a newer `UV_VERSION`;
  - Poetry at `POETRY_VERSION` in `.tools/` (bump it together with `poetry.lock`);
  - the dependencies in `.venv`.

  `make kit`, `make legends` and `make route` run on the system's Python instead (`KIT_PYTHON`, `KICAD_PYTHON`), which must meet the floor too: Ubuntu 24.04's (3.12, CI's) or later, not 22.04's 3.10, though KiCad 10's PPA still builds for it. Check them before raising the floor.
- **OpenSCAD** runs from a pinned Docker image (`OPENSCAD_IMAGE`), as in CI; `make faceplates OPENSCAD=openscad` uses a local 2025+ one.
  - `--hardwarnings` always: otherwise a missing library is only a warning, and OpenSCAD exports a blank plate.
  - `--backend=manifold`: seconds instead of 10+ minutes on CGAL. Ubuntu's 2021.01 has no such option.
  - Models come as binary STL (`--export-format binstl`: ASCII is 5 times larger) and 3MF, which keeps the faceplate's colours. `--export-format` applies to every `-o` of a run, so the 3MF takes a render of its own (`render` in the Makefile).
  - `include` BOSL2, never `use`: with `use`, its special variables are undefined. `write_scad` writes the include relative to the written file, as OpenSCAD resolves it. Library paths come from the source files (`PANELS_SCAD`, `KICAD_LIB`), never from the working directory.
  - `korry.scad` is one file because a file that includes BOSL2 can't be `use`d under `--hardwarnings`. Its settings are overridden with `-D` (`-D 'part="button"'`).
  - Preview a faceplate: `openscad --render --backend=manifold --projection=ortho --camera=0,0,0,0,0,0,0 --viewall --autocenter --imgsize=2000,1300 -o top.png <project>.scad`, then compare it with the reference picture.
- **KiBot** (`KIBOT_IMAGE`: KiBot 1.9.1, KiCad 10.0.5, config `kibot.yaml`): ERC and DRC first, then schematic PDF, layer prints, renders, BoM, iBoM and gerbers.
  - `kibot-bom.yaml` (`make bom`) runs once, on the controller's project, and aggregates the panels' schematics: list a new panel there (a test checks). A filter blanks the value of the parts labelled with it (switches, pots, digits, connectors), so that they group by part, footprint, type and LED colours. It also writes `a320-cockpit-digikey.csv`, for DigiKey's BOM upload: the parts with an `MPN`, one line per part number, but those already ordered (`not_ordered`, by part number).
  - DRC's `dont_stop` and `kibot -D` keep building outputs after a failure; `-F` fails the run at the end.
  - The commit a board is built from is the KiCad text variable `COMMIT`. `make pcbs` passes it (`COMMIT`: `git describe --always --dirty --exclude='*'`, a short hash, `-dirty` with uncommitted changes) with `kibot -E COMMIT=…`, and `kibot.yaml`'s `set_text_variables` sets it in the project for the run. `restore_project` puts the project back afterwards (KiBot leaves a gitignored `.kicad_pro-bak`), and `invalidate_pcb_text_cache: 'no'` keeps KiBot from saving the board. The project's own value, written by the generator, is `unknown`.
- **KiCad 10** is installed from KiCad's PPA (`ppa:kicad/kicad-10.0-releases`), with `kicad-symbols`, `kicad-footprints` and `kicad-packages3d`: `kicad-cli`, its libraries in `/usr/share/kicad`. Write its outputs to the repo's `build/tmp/` (gitignored scratch), never `/tmp` nor the home directory: the rest of `build/` holds only the make targets' outputs. Its messages are in French here, its report summaries in English (`Errors 0  Warnings 0`).

  ```bash
  kicad-cli sch erc -o build/tmp/erc.rpt $P.kicad_sch                                   # P=panel/overhead/elec/pcb/a320-overhead-elec
  kicad-cli pcb drc --schematic-parity -o build/tmp/drc.rpt $P.kicad_pcb                   # parity: what KiBot checks
  kicad-cli sch export netlist --format kicadsexpr -o build/tmp/n.net $P.kicad_sch     # same nets as Circuit.nets(), less the power flags
  kicad-cli sch export pdf -o build/tmp/sch.pdf $P.kicad_sch                            # then crop: pdftoppm -png -r 300 -x … -y … -W … -H … -singlefile
  kicad-cli pcb render --perspective --rotate 310,0,20 -o build/tmp/board.png $P.kicad_pcb   # the CLI takes no negative angle
  ```

  ERC and DRC need KiCad's global library tables, which its GUI writes to `~/.config/kicad/10.0/` on first start: without them they warn about every stock part. To check in a clean environment, point `KICAD_CONFIG_HOME` at a folder in `build/tmp/` holding `/usr/share/kicad/template/{fp,sym}-lib-table` in a `10.0/` subfolder.
- **Freerouting** comes with its KiCad plugin (Plugin and Content Manager). `make route` runs the plugin's jar (`FREEROUTING_JAR`) as the plugin's DSN mode does, with Java: `route.py` rips up a board's tracks, exports a Specctra DSN, routes it headless and imports the session. It runs in KiCad's Python (`KICAD_PYTHON`, for `pcbnew`), so it is outside the project's environment and coverage. Freerouting reads the net classes' widths from the `.kicad_pro`, and clears a keepout or a board cut-out by the default clearance only: keep tracks further away with a rule area in the footprint (the Korry's), never by editing the DSN.
- **kicad-happy review skills** are pinned in `skills-lock.json`, installed in the gitignored `.agents/skills/`: `npx skills experimental_install`.
- **CI** (`.github/workflows/`, on pull requests and pushes to `main`):
  - `python.yml`: lint, typecheck and test on Python 3.11 and 3.14, `.tools` cached by `make toolchain-key`;
  - `faceplates.yml`: `make faceplates` and `make parts`, the STLs and 3MFs as artifacts;
  - `pcbs.yml`: `make pcbs` and `make bom`, `build/pcb/` as an artifact even on failure. On pull requests it runs only when PCB files change.
  - `kit.yml`, on pushes to `main` only: `make kit`, the kit as the `a320-cockpit-kit` artifact, Printables' files as `a320-cockpit-printables`;
  - `release.yml`, on a version's tag: see Releases. It calls `python.yml` and `kit.yml` (`workflow_call`), whose concurrency groups are named after them, not after the caller.

  Lint the workflows with `docker run --rm -v "$PWD:/repo:ro" -w /repo rhysd/actionlint:latest`.

## Tests

`tests/test_panels.py` runs on every panel `all_panels()` finds. It checks:

- that the committed files match the generators;
- the layout:
  - pieces fit the bed, with enough screws each;
  - no parts overlap;
  - resistors sit within `SUPPORT_GAP` of the part they support;
  - each pinout sits beside its connector. Those that don't fit are listed in `MISSING_PINOUTS`;
- the markings: each text stays off the other components' holes, markings and screws, and their lines `TEXT_CLEARANCE` (0.7 mm) off it, but a box's lines around its label; guards stay off everything but their own control's outline;
- that the faceplate lines up with the board, read back from the committed `.scad` and `.kicad_pcb`:
  - each hole has its footprint centered behind it (the center comes from the largest silkscreen or fab outline, else the pads);
  - each display window has its digits behind it;
  - each selector's pin hole matches the switch's stop;
  - each pot's knob points at its scale (`KNOB_POINTERS`), from where the footprint puts the pot's terminals, which its shaft's flat faces halfway.

`tests/schematic_nets.py` rebuilds connectivity from a written schematic's geometry, independently of the writer, to compare with the `Circuit`. Other tests check that the lanes, the overview, the control list, the controller and the 3D models are up to date, and that the overview draws every component with all its text.

## Faceplates (`panel/commons/__init__.py`, `panels.scad`)

- **Components:** `PositionedComponent(id, x, y)` → `KorrySwitch` (`KorryLight`), `FirePushButton`, `PushButton`, `FlipSwitch`, `Potentiometer(knob)`, `RotarySelector`, `SevenSegmentDisplay`, `Label` (`direction='ttb'` for vertical text). `Line`, `Polyline` (brackets; boxes when closed), `Arrow` and `Arc` (hops over crossing lines; full circles for valves) take points: separators and synoptics are raised lines.
- **Holes and markings:** each component emits `hole()`, cut from the plate, and `outline()`, its markings raised on the 3 mm plate. The faceplate prints in clear filament, painted grey, its markings sanded back for the backlight to shine through. Both call a module pair in `panels.scad` (`korry_hole`/`korry_outline`, …) whose parameters are its keyword arguments: a new component or label slot needs both sides, and its drawing in `drawing.py` for the overview (a test checks every component is drawn with all its text). `keepouts()` and `segments()` give the room its hole, text (measured with Arial Bold's widths, `panel/commons/font.py`, and vertical text's `TTB_PITCH`) and lines take: cuts stay out of keepouts, screws out of both.
- **Dimensions** live at the top of `panels.scad`:
  - `board_gap` = 15 mm, from the board's front to the faceplate's back. The rotary selectors set it (RS264 switches, Lorlin CK clones: 14.5 mm as measured; their drawing is in `panel/commons/kicad-lib/datasheets/`), with some play, at a length standoffs are sold in: it is the standoffs' length (`parts/standoff/`), and every front part must fit under it. The Korry's, the FIRE pushbutton's and the round pushbutton's printed parts follow it, and so do the knobs' heights.
  - Toggle and pot holes are counterbored to leave 1 mm of plate for the nut.
  - The Korry's cut-out is 15 × 15 mm, so the footprint's LEDs, 5 mm off center, shine through a hollow button. `KORRY_SIZE` and `OUTLINE_DISTANCE` repeat it in Python; a test checks they match. The button is 0.5 mm smaller each side (`korry.scad`'s `button_clearance`, the least the user wants), its shoulder closer in the housing (`shoulder_clearance`); its size sets the legends' and `guard.scad`'s `korry_button`.
  - The FIRE pushbutton's hole is `fire_width` × `fire_height` (40 × 20 mm), in a Korry's outline; `FIRE_SIZE` repeats it.
  - The round pushbutton's hole is `pushbutton_dia` (7 mm), for its printed cap, in a ring as wide as a Korry's outline (`pushbutton_ring`, 18 mm) or, `small`, 11 mm (the FIRE TESTs). `PUSHBUTTON_RING` and `PUSHBUTTON_RING_SMALL` repeat them. A guarded one stands in a square housing, as the A320's: `pushbutton_outline(guard=true)` draws a Korry's outline and labels, under a Korry's guard.
  - The rotary selector has a hole for the Lorlin CK's M10 bushing, and one for its anti-rotation pin, 9.5 mm right of center, between positions 1 and 12. Its position labels spread over `selector_span` (90°); past 160° they would reach the pin's hole.
  - A display's window is `digits` × 10.5 mm + 2 mm wide, for SC39-11 digits.
  - A guarded control's guard stands on the faceplate (`guard_block_*`, `guard_hinge_*`): `korry_hole(guard=true)`, `fire_hole(guard=true)`, `pushbutton_hole(guard=true)` and `switch_hole(guard=true)` also cut its blocks' screw holes (a FIRE pushbutton's further out, `guard_block_x_fire`), countersunk from the back (a toggle's on its left or right, `FlipSwitch(hinge=…)`: its cover hinges at its side), and `korry_outline(guard=true)` moves the label on the right past the block. `GUARD_*` repeat them in Python (a test checks); `guard_boxes()` gives the blocks and the cover, which the keepouts include, and a test keeps every other marking off them.
  - The markings are as wide, tall and bold as on a bought lights panel that came out readable once painted and sanded (`Lights v2.stl`, see Rules): lines `outline_width` (0.8 mm) wide and `outline_height` (0.8 mm) tall, text in Liberation Sans Bold. A control's labels are `text_size` (2.9, capitals 2.8 mm, strokes 0.55 mm), two stacked ones `text_pitch` apart; titles 4.3, the center lane's side names and FIRE's ENG 1, APU and ENG 2 5.8. `TEXT_SIZE` and `TEXT_PITCH` repeat them (a test checks).
  - `tolerance` is added to through-holes only.
- **Coordinates:** mm, origin at the bottom-left of the panel as drawn, y up. The faceplate adds a `RAIL_STRIP` (10 mm) down each side: a 310 mm panel has a 330 mm faceplate, from x = -10 to 320. KiCad is y down: `Layout.placements()` flips, putting the panel's top-left at `ORIGIN`.
- **Rails:** two 1515 aluminium profiles per lane, flush with the faceplates' sides. Countersunk M3 screws go into T-nuts in their front slots, 7.5 mm in from the side, at most `RAIL_PITCH` (120 mm) apart, moved to miss holes and markings. A lane's panels share its rails, so they are drawn as wide; boards stay `RAIL_CLEARANCE` (2 mm) clear of them.

## Panel electronics (`panel/commons/electronics.py`)

`panel_circuit(…)` turns a description into a `PanelCircuit`: its parts and nets, its MobiFlight assignments (`io_map` renders them) and its cables.

- **Supplies** (`RAILS`):
  - `+5V` is the Arduino's, from USB, on the ribbons: the 74HC165s, the TLC5917s' logic, the pull-ups and the pots. The Arduino's pins then only meet chips it powers itself, so neither side can power the other through them, and the pots share its ADC's reference (AVCC).
  - `+5VL` (from the controller's regulator) and `+12V` come on the power cable. `+5VL` feeds the Korry LEDs and the MAX7219s, which supply their segments' current; `+12V` feeds the backlight and the FIRE pushbuttons' LEDs. The TLC5917's outputs are open drain, rated 20 V whatever its supply.
  - The MAX7219s are the exception: their `DISP_*` inputs go through `DISPLAY_SERIES` (4.7k) resistors, by the first chip. With the 12 V off, the Arduino would otherwise feed them through their clamp diodes.
- **Cables** carry only the lines a panel uses:
  - an input ribbon: `+5V`, GND, the 74HC165 chains (`IN_A_*`, `IN_B_*`), the MAX7219 chain (`DISP_*`);
  - an output ribbon: `+5V`, GND, the TLC5917 chain (`LED_*`), the dimming lines (`ANNUN_OE`, `BACKLIGHT_OE`, active low, on PWM pins), the pots (`POT_A`–`POT_C`);
  - a 3-pin JST XH power cable: `+12V`, `+5VL`, GND.

  `ribbon()` picks the smallest 2×3, 2×4 or 2×5 IDC header, padded with GND: 8 signals at most.
- **Inputs:** each switch contact goes to a 74HC165 input, with its own 10k pull-up; the common goes to GND (MobiFlight reads a press as low). Unused inputs are tied to `+5V`.
  - Contacts are allocated in description order: chain A takes the first 4 chips, chain B the next 4. MobiFlight chains 4 at most: 64 inputs a panel.
  - Numbered `8 × module + bit`, module 0 at the cable.
- **Outputs:** the Korry LEDs' cathodes, then the backlight strings from a module of their own (dimmed separately), on TLC5917 constant-current outputs. `REXT` = 1.6k gives about 12 mA, so no LED resistors. The chain is one MobiFlight output shift register, numbered `8 × module + output`.
- **Components:**
  - `FlipSwitch(positions=2|3, momentary)`: ON-ON uses contact C; ON-OFF-ON uses A and C; B is the common. `momentary` springs back (MAN V/S CTL).
  - `KorrySwitch(legends=(upper, lower))`: the push contact is an input, each legend's LED an output named after it. A `None` legend leaves its LED off, so `(None, None)` is a plain pushbutton.
    - Each LED takes its legend's usual colour in the A320 (`LEGEND_COLOURS`, after Airbus's code: red warning, amber caution, green working, blue on for a while, white abnormal position), or its own: `(legend, colour)`, as DITCHING's white `ON`. An unknown legend is an error.
    - `momentary=True` in every panel, the user's choice, though most of the A320's stay in: MobiFlight toggles the simulator's switch at each push, so the two can't disagree, and the lights show how it stands. It takes an 8 × 8 mm momentary switch instead of the self-locking one, same footprint. The part's `Type` says which, and `io-map.md` gives each input's action: latching, momentary, or unused.
    - `KorryLight`: a light without a switch (ON BAT, SMOKE…), a Korry whose push contact is wired but unused (a momentary switch).
    - The part's `LEDs` field (upper / lower, a BoM column) and `io-map.md` give the colours, and the board's front silkscreen marks each beside its LED (`AMB`, `WHT`…: `Part.marks`, footprint texts).
  - `FirePushButton`: the A320's FIRE pushbutton, red-guarded, a wide Korry on `a320:Fire Switch`: two of the Korry's momentary switches side by side under one button (pads 1–10 as a Korry's, the right one's 11–20), the left one read; momentary as the Korrys, though the A320's stays in and its light doesn't show it; its four red LEDs in series from `+12V` (`FIRE_LEDS`, about 8 V, which leaves the TLC5917 its headroom) on one output, named FIRE as the Korry's legend it replaces.
  - `PushButton(small, guard)`: a round pushbutton without lights, a momentary input: a Same Sky TS02-66-150 tactile switch (6 × 6 mm, its actuator 15 mm above the board) on KiCad's `Button_Switch_THT:SW_PUSH_6mm_H13mm` (the 13 mm one's, the same holes; `ANCHORS` gives its center), under a printed cap pressed onto the actuator, which the faceplate's hole guides (`parts/pushbutton/`). A guarded one takes a Korry's outline, labels (`text_right` too) and guard.
  - `SevenSegmentDisplay`: SC39-11 digits on a MAX7219. Each chip takes 8 digits, a display never spans two chips, and MobiFlight chains 8 chips. MobiFlight writes from the highest digit line down, so digits are wired left to right on descending DIG lines.
  - `RotarySelector(positions)`: a Lorlin CK with as many ways as positions, so its stop allows no other (`ROTARY_SWITCHES`). 3 positions take a 4P3T (pole A), 12 a 1P12T; other counts are an error.
  - `Potentiometer`: MobiFlight reads pots on analog pins only, so a panel takes 3 at most. A Same Sky PT01-D130D-B103, on Bourns' PTV09A footprint (the same holes): the board holds it, without a nut, and its 30 mm shaft, measured from the board, stands 12 mm past the faceplate's front for its printed knob (`knob`, one of `KNOBS`: `parts/knob/`). A change to `board_gap` changes that.
  - `Backlight(pitch, leds_per_string=3)`: white LEDs in strings of three on `+12V`, leaving the TLC5917 headroom.
- **Layout hints:**
  - `Part.position` puts a front part at a faceplate position.
  - `Part.near` places a satellite next to its part: pull-ups, capacitors, `REXT`, `RSET`, the display resistors.
  - `Part.attached = (part, pin)` draws a resistor off that pin in the schematic.
- **Part numbers:** `PART_NUMBERS` gives each part DigiKey sells its `Manufacturer` and `MPN` fields, by symbol and value. The others are listed in the tests' `UNORDERED`: a new part needs one or the other. `DIGIKEY_PAGES` gives a part number its page on digikey.ch, the part's `DigiKey` field (the cables' parts', a column of `cables.csv`).
- **Names:** net names come from component ids (`ENG 1` → `ENG_1_PUSH`), and collisions are an error. `DATASHEETS` gives parts drawn with a generic symbol their own datasheet, by footprint.

## Board layout (`panel/commons/layout.py`)

`lay_out` places a board, in panel coordinates, in this order:

1. **Faceplate cuts:** vertical, outside every keepout grown by 1 mm, into pieces that fit `PRINT_BED` (Prusa MK3S) less `PRINT_MARGIN`.
2. **Rail screws.**
3. **Board size:** panels as wide share their columns (`board_columns(width)`): 290 mm in the center lane, 128 mm on the sides. Each board is as tall as its parts need, grown 5 mm at a time, and stays 3 mm inside the faceplate. Its corners are rounded (`CORNER_RADIUS`, 3 mm), less than the screws' 5 mm from the edges.
4. **Screws:** at least 3 per piece, near the board's corners and every `SCREW_PITCH`, clear of the faceplate's holes and markings and of the front parts. The board holds the pieces together.
   - A panel that carries a board behind its own (`Panel.carries`, the span of that board's holes: AIR COND carries the controller) gets its four holes too, nearest the board's center, clear of the front parts and the screws, `SCREW_INSET` from the edges. They are mounting holes on the board, not in the faceplate (`Layout.mounts`).
5. **Supports:** the parts `near` a front part go on the back, closest to it, before the backlight takes the room.
6. **Backlight:** one LED per `pitch` cell, chained into strings; LEDs past a whole number of strings are dropped.
7. **Back parts:** flipped as KiCad flips them, in circuit order, each at the free 1.27 mm grid point closest to its `near` part or to the parts it shares nets with.
8. **Pinouts:** each cable connector gets its pinout beside it, in 1 mm text on the back silkscreen, and the board grows to fit them. If they still don't all fit on a board as tall as the faceplate:
   - the smallest board takes those that fit together with their connector;
   - once the parts are placed, the others go within `LABEL_REACH` of their connector;
   - the rest are left out (`io-map.md` has them all).
9. **Title, barcode and version:** the board's title, bottom left on the back as it reads, then the square where JLCPCB prints its 2D barcode (`a320:JLCPCB_Barcode_5x5mm`: solid on the back silkscreen, which tracks may run under), placed as a back part as close to the title as it fits, with the boards' version and commit right after it as read (`v1 ${COMMIT}`, `version_beside`). When ordering at JLCPCB, ask for its 2D barcode at the specified position, 5 × 5 mm.

Keepouts are a footprint's courtyard, silkscreen and cutouts (`Footprint.keepout`). They block both sides, since every part is through-hole, and parts keep `CLEARANCE` (1 mm) apart. Back text avoids only what comes through (pads, cutouts, screw heads), the back parts and the edge (`BackSide`). `ANCHORS` gives the center of footprints whose origin isn't their center.

## KiCad writers (`panel/commons/kicad/`)

They write KiCad 10 files from a `Circuit` of `Part`s: reference, library id, value, footprint, the net on each pin, layout hints.

- `sexpr.py`: S-expressions. Atoms stay text, so numbers round-trip exactly.
- `schematic.py` lays the parts out in titled sections, on the smallest paper from A3 to A0 that fits, unrotated on a 2.54 mm grid.
  - Pins aren't wired to each other: each gets a stub ending in a net label or a power symbol (`POWER_NETS`), and unconnected pins a no-connect flag.
  - An `attached` part is drawn off its host's pin instead, with the net's label on the joint.
  - `Circuit.check` rejects unknown pins, duplicate references and single-pin signal nets.
- `board.py` embeds each footprint on the circuit's nets, named (KiCad 10 has no net numbers), and linked to its symbol, with the symbol's datasheet and description and the part's fields, as KiCad's update from the schematic copies them: KiCad 10's parity check compares them. Back footprints are flipped. A footprint's zones (the Korry's rule areas) and points (the stock DIPs' and LEDs') are moved to its place: KiCad keeps them in board coordinates. `routing=` keeps the replaced board's setup, tracks, vias and zones; a KiCad 9 board's numbered nets are named.
- UUIDs are `uuid5` of the project and the element, so an unchanged circuit regenerates identical files and KiCad keeps the schematic–board links.
- `version.py`: the boards' version, and the commit text variable.
- `project.py` starts a new project from `empty.kicad_pro` and `empty.kicad_pcb`, saved by KiCad (the board upgraded by KiCad 10's `kicad-cli pcb upgrade`): KiBot crashes on minimal hand-written ones. It lists the schematic in the project's `top_level_sheets`, as KiCad 10 does: KiBot maps the schematic to its UUID from there. It puts the power nets (`power`: the rails, and the controller's 12 V input) in a `Power` net class with 0.5 mm tracks, about 1.5 A for a 10 °C rise; the default class's 0.2 mm carries 0.75 A. The lib tables use `${KIPRJMOD}`-relative paths. It sets the `COMMIT` text variable to `unknown`, for KiBot to set (see Toolchain); the schematic's and the board's title blocks have the boards' version as their revision, and their license (`LICENSE`, `version.py`) as a comment.

## KiCad libraries (`panel/commons/kicad-lib/`)

Their sources and licenses are in its `README.md`.

- `a320`: the project's symbols and footprints (Korry, FIRE pushbutton, MTS-102 toggle, PTV09A pot, Lorlin CK rotary switch, SC39-11 digit, JLCPCB's barcode square), with models in `a320.3dshapes/`, referenced as `../a320.3dshapes/…`.
- `arduino-library`: the Mega 2560 Pro socket (CC-BY-SA 4.0).
- Both are in KiCad 10 format (`kicad-cli fp upgrade --force`, `kicad-cli sym upgrade --force`).
- The 3D models KiCad lacks are written by `python -m panel.commons.kicad.models` (not part of `make generate`): VRML from the datasheets' sizes, the Korry's and the FIRE pushbutton's from the settings of `korry.scad` and `panels.scad`. Run it after changing those; a test checks the models are current.
- `stock/`: copies of the KiCad 10.0.8 stock symbols and footprints the generators place (their 3D models are STEP files under `${KICAD10_3DMODEL_DIR}`), so generation runs without KiCad. Generated files keep the stock library ids, so KiCad links its own libraries. To add or refresh one:
  1. edit `STOCK` or `STOCK_FOOTPRINTS` in `vendor.py`;
  2. run `python -m panel.commons.kicad.vendor /usr/share/kicad`;
  3. `git rm` the files you dropped: the script doesn't delete them.

## Panels

Packages under `panel.overhead`; their sizes are in `overview.svg`.

The screenshots are in `panel/overhead/screenshots/`. `msfs-overhead.png`, one of Microsoft Flight Simulator's A320 overhead, is what the panels emulate: which small panels each lane holds and in what order, their controls, their labels and roughly where they sit. Where it is too blurry to read, the aviationhunt.com reference pictures (linked from `TODO.md`) fill in. `msfs-overhead-lights.png` is the same overhead with every light on, and `msfs-elec-lights.png` a closer look at ELEC: the lights' colours, and which legends are boxed. `msfs-overhead-covers-up.png` is the overhead with every guard open, and closer looks at FIRE to ELEC (`msfs-fire-elec-covers-up.png`), at the left lane from EMER ELEC PWR to CALLS (`msfs-left-covers-up.png`) and at CARGO SMOKE (`msfs-cargo-smoke-covers-up.png`; `msfs-cargo-smoke-guards.png`, its guards closed): what is under each guard, and the guards' shapes.

- **Center lane**, top to bottom, drawn 310 mm wide:
  - `fire_hyd_fuel`: FIRE, HYD and FUEL, stacked;
  - `elec`;
  - `air_cond`;
  - `lights`: ANTI ICE, CABIN PRESS; EXT LT, APU, INT LT, SIGNS.

  Their layouts follow the aviationhunt.com reference pictures (linked from `TODO.md`), scaled to 310 mm by an `at(px, py)` function. The synoptics, vertical names, and boxed and bracketed labels are copied from the pictures. Our Korrys are smaller than the real ones, so labels sit at the pictures' positions.
- **Side lanes**, drawn 150 mm wide (`side.WIDTH`, the narrowest that takes five Korrys 26 mm apart):
  - left: `adirs` (COCKPIT DOOR VIDEO, ADIRS, a blank strip), `gpws` (FLT CTL, EVAC, EMER ELEC PWR, GPWS), `calls` (RCDR, OXYGEN, CALLS; RAIN RPLNT, WIPER);
  - right: `cargo_smoke` (FLT CTL, CARGO HEAT, CARGO SMOKE), `ventilation` (VENTILATION, ENG MAN START; WIPER, RAIN RPLNT).

  Each panel stacks the A320's small panels as sections: a name, a row of controls on `side.GRID` (or `side.columns`), a line under it. The sections are as tall as the boards need to print their cables' pinouts.
- **Stand-ins:**
  - guarded controls are Korrys, round pushbuttons and toggles under printed guards (`parts/guard/guard.scad`), their `guard` red, black or clear, as the screenshot shows it;
  - CARGO SMOKE's guarded discharge controls (AGENT1, AGENT2) are momentary three-position toggles, under flat covers hinged at their outer side, notched around the lever (`msfs-cargo-smoke-guards.png`);
  - round pushbuttons (FIRE and CARGO SMOKE TEST, HORN SHUT OFF, CVR ERASE and TEST, CALLS, RAIN RPLNT; and guarded, in a square housing, RAT MAN ON, EMER GEN TEST, EMER ELEC MAN ON and MASK MAN ON, as `msfs-overhead-covers-up.png` shows them) are `PushButton`s: tall tactile switches under printed caps;
  - lights without a switch (ON BAT, …) are `KorryLight`s: Korrys whose push contact is unused;
  - the large FIRE pushbuttons are `FirePushButton`s: wide Korrys, two Korry switches under one button, under a Korry's guard as wide.
- **Planned** in `lanes.py`, each estimated from its rows by `planned(title, rows, controls, width)`:
  - CKPT DOOR BK UP, at the top of the center lane, above FIRE;
  - the 3rd audio control and radio management panels, at the top of the right lane (the screenshot's blank plate under them is left out: a planned panel has controls);
  - the aft overhead (MAINT; ELT, CKPT DOOR, DATA LOADING), above the center lane.

  To build one, describe it and replace its `planned` with its `PANEL`. Tests check each panel is in one lane, and that the overview is up to date. The circuit breaker panels are left out.

## Controller board (`panel/commons/controller/`)

A Mega 2560 Pro running MobiFlight, with a port for each panel in `PANELS`: the center lane's four (for the side lanes, see `TODO.md`). Each port mirrors its panel's cables. The generator writes its schematic, its board, `pin-map.md` and `cables.csv`.

- **Pins** (`port_pins`): only the lines a panel uses get one.
  - `ANNUN_OE` (D2) and `BACKLIGHT_OE` (D3), PWM, are shared by every port.
  - Each port's other lines take adjacent pins of one of the two long headers (`HEADERS`), the ports alternating between them (`port_header`).
  - Pots take analog pins from A0 up.
  - D0/D1 (USB serial) and D13 (the LED) stay unused.
- **Power:**
  - The Arduino runs from USB, and its 5V pins feed the ribbons' `+5V`. The center lane draws about 270 mA, 350 mA at worst, within a USB 2 port's 500 mA.
  - The 12 V jack goes through a resettable fuse, then a Schottky diode against a reversed plug, to `+12V`, with a TVS diode across it.
  - An OKI-78SR-5/1.5 regulator makes `+5VL`: the 84 Korry LEDs draw about 1 A, all lit (the FIRE pushbuttons' are on `+12V`).
  - The two 5 V supplies share only their ground. The port lines have no series resistors.
- **Board:** the Arduino in the middle, each port's connectors by its pins, the power parts on the left. On the back, each port's pin map and its panel's MobiFlight I/O map (`map_blocks`), then the title, the barcode's square and the version, as on the panels' boards. The vendored Arduino footprint has two mirrored-text DRC warnings of its own.
  - Its size is fixed (`SIZE`, 225 × 96 mm), with a hole in each corner (`HOLE_SPAN` apart), so that the AIR COND board can carry it. The generator raises if its parts or the text on its back no longer fit: then grow `SIZE`.
- **Cables** (`cables.py`): the controller sits behind the AIR COND board on 30 mm standoffs (`STANDOFF`, past the AIR COND's plugged ribbons), its parts to the rear, flipped top to bottom.
  - Each cable's length is estimated from both connectors' places in the lane: along the boards, square to their edges, out by the controller's nearest edge for one that starts under it, plus the step to the controller and `CABLE_SLACK`. Ribbons are cut to 10 mm, power cables take the next JST lead, or past the longest, 22 AWG wire cut to 10 mm with crimped contacts.
  - `pin-map.md` lists them. `cables.csv` lists their parts (IDC sockets, ribbon by the foot, XH housings and leads), one row per item, as KiBot aggregates a CSV file: `kibot-bom.yaml` adds it to the BoM.

## Releases (`panel/release.py`, `panel/compatibility.py`)

The version (`pyproject.toml`'s) tells a builder what they can mix, from one release to another. `panel/compatibility.py`'s docstring lists what each level covers:

- **major:** a faceplate or a board made from the last release can't be reused with this version: the faceplates' holes (a control moved, added or removed, a hole's shape, a guard, `panels.scad`'s modules that cut holes and the dimensions they use), what the board has behind each hole (its place, symbol and footprint), the board screws, the cables' connectors and pinouts, the MobiFlight numbers, the controller's Arduino, power input, holes and port pins, a panel removed;
- **minor:** the faceplates and the boards can be reused, though other printed parts may have to be printed again: a new panel, the markings, the boards' other parts, routing and silkscreen, the BoM (another part on the same footprint too: a momentary switch for a self-locking one), the LEDs' colours, the cables' lengths, the printed parts but the faceplates, and `board_gap`, which only they use, the KiCad libraries, MobiFlight's configuration, the kit's other documents, the Printables page but its version;
- **patch:** nothing a builder gets changes: code, tests, tooling, CI, developer docs.

`fingerprint()` digests what the major and the minor levels cover, as structured data from the descriptions (positions, footprints, fields, pinouts, MobiFlight numbers), not as the generated files' text, so a refactor stays a patch. A control is known by its place, so renaming it is minor; the version's text and the barcode's square, which move with the version's length, are left out. `release.json` holds the last release's version and fingerprint; `changes()` compares them with the tree's, a key new at the major level (a panel) being minor. `test_the_version_has_moved_as_far_as_the_changes_since_the_last_release` requires the version to be one of the last release's next versions at that level or above (no skipping); before the first release, `release.json` is absent and anything goes. The other tests in `tests/test_compatibility.py` change a small panel one way at a time to show each change's level: keep them in step with the docstring.

The process:

1. Commit and push to `main`, then `make release`: it checks `main` is clean and as pushed and the tag is new, then tags `v<version>` (annotated) and pushes the tag.
2. The tag starts `release.yml`: it checks the tag is the version's and on `main`, runs `python.yml` (both Pythons: lint, types, tests, the version's level among them) and `kit.yml` on it, zips the kit (`a320-cockpit-kit-v1.0.0.zip`, a folder of that name) and Printables' files (`a320-cockpit-printables-v1.0.0.zip`), and publishes a GitHub release with both. Put the Printables files on the model's page by hand, as `doc/printables.md` says. The notes (`python -m panel.release notes`) give the release's level, what changed since the last release, and the commits.
3. It then fingerprints the tag (`record`), checks out `main` (which may have moved on), writes the fingerprint as `release.json`, moves the version to the release's next patch unless `main` already moved it (`released`), runs `make generate` and `make check`, and pushes the commit as `github-actions[bot]`. Its push starts no workflow (GitHub's token).

Changing what `fingerprint()` digests, or how, changes the digests: `release.json` no longer compares. Record the last release again, its tag's tree with the new `compatibility.py` (`record`, then `released`), in the same change.

If a job fails before the release is published, `main` keeps its version: delete the tag (`git push --delete origin v…`, `git tag -d v…`), fix, and `make release` again. If the last job fails (`main` moved during it), re-run it.

## PCB status

Freerouting routed every board, power nets 0.5 mm wide. DRC finds no errors and no unconnected pads; the warnings are silkscreen overlaps (digits side by side, references over bodies). The Korry footprint has its LEDs on pads 1/2 and 9/10, the DPDT switch on 3–8 (2.5 mm pitch), and Edge.Cuts slots at x = ±9.5 for the housing's tabs (the FIRE pushbutton's, two Korrys' pads at x = ±10, at x = ±22), each in a rule area (the slot grown by the 0.5 mm edge clearance) that keeps tracks, vias and pours out.
