# a320-cockpit

[![Built with AI: Claude Code](https://img.shields.io/badge/built_with_AI-Claude_Code-D97757?logo=claude&logoColor=white)](#how-this-project-uses-ai)

3D-printed panels and their PCBs for a home A320 cockpit simulator, driven by [MobiFlight](https://www.mobiflight.com/).

Each panel is described once, in Python, as a list of positioned components. Its faceplate (OpenSCAD), its schematic and its board's placement (KiCad) are generated from that description; [Freerouting](https://freerouting.app/) then routes the boards.

## How this project uses AI

The panels aren't invented: they reproduce the A320's overhead, its controls, labels, lights and layout, after screenshots of Microsoft Flight Simulator's A320 and reference pictures of the aircraft. AI writes the code that builds them.

- [Claude Code](https://claude.com/claude-code), Anthropic's AI coding assistant, writes the code, as the author directs it: the Python that describes each panel and generates its faceplate, schematic and board, the OpenSCAD models of the printed parts, the tests and the documentation. Nearly every commit says so, `Co-Authored-By: Claude`.
- The author decides what to build and how, reviews the changes, and checks the results: the renders against the references, and the parts on hardware as they get built. The Korry's footprint is tested; [`TODO.md`](TODO.md) lists what is still to check.
- No AI model makes the geometry or the boards: OpenSCAD makes the faceplates and the printed parts from their sources, the generators the schematics and the boards, Freerouting routes them, and KiCad's ERC and DRC check them.

## Status

The overhead panel's forward lanes are described: their faceplates, schematics and boards are generated, and the boards routed. They emulate Microsoft Flight Simulator's A320 overhead, in [a screenshot](panel/overhead/screenshots/msfs-overhead.png).

- The center lane has four panels: FIRE, HYD and FUEL stacked; ELEC; AIR COND; and the lights panel (ANTI ICE, CABIN PRESS, EXT LT, APU, INT LT, SIGNS).
- The side lanes, narrower, have the rest of the forward overhead in five panels. On the left: COCKPIT DOOR VIDEO and ADIRS; FLT CTL, EVAC, EMER ELEC PWR and GPWS; RCDR, OXYGEN, CALLS, RAIN RPLNT and WIPER. On the right: FLT CTL, CARGO HEAT and CARGO SMOKE; VENTILATION, ENG MAN START, WIPER and RAIN RPLNT.
- The CKPT DOOR BK UP panel above FIRE, the 3rd audio control and radio management panels, and the aft overhead are planned, their sizes only estimated so far. `TODO.md` lists what's left.

[`controls.md`](panel/overhead/controls.md) lists every control, as the A320 has it (the panels mostly fly the Fenix A320): what it is, how it moves (latching or momentary, its positions), its guard and its lights' colours.

Each lane's faceplates (330 mm wide in the center, 170 mm on each side) screw onto two 1515 aluminium profiles, one down each side:

![The overhead's lanes to scale: each built panel's faceplate with its markings and the board behind it, and the planned panels](panel/overhead/overview.svg)

## How it works

Each panel board reads its switches through 74HC165 shift registers, and drives its Korry LEDs and backlight through TLC5917 LED drivers and its 7-segment displays through MAX7219s, all chips that MobiFlight supports. Its pots go straight to the Arduino's analog inputs.

The controller board, an Arduino Mega 2560 Pro fixed behind the AIR COND board, has a port for each of the center lane's panels; the side lanes' aren't wired yet. Each panel connects to its port with up to three cables: an input ribbon and an output ribbon, each sized to the lines the panel uses, and a power cable.

The Arduino runs from the PC's USB and powers the panels' logic and pots: the Arduino's pins only meet chips it powers itself, and the pots share its ADC's reference. A 12 V supply on the controller powers the backlight and, through a regulator, the Korry LEDs and displays, on each panel's power cable.

## Layout

Each panel lives in `panel/<area>/<panel>/`, for example `panel/overhead/lights/`:

- `__init__.py`: the panel described as positioned components (toggle switches, Korry pushbuttons, potentiometers, rotary selectors, displays, labels, lines) and its backlight.
- `<name>.scad`: the faceplate, in OpenSCAD, and `print/`, what gets printed: the center lane's panels are wider than the Prusa MK3S bed, so each is printed in two pieces, held together by the board they are screwed to, or whole on a bed that takes 330 mm; the side lanes' print whole. They print in clear PLA or PETG, painted grey, their raised lines and text (0.8 mm wide and tall, the text bold) then sanded back to the clear plastic, for the backlight to shine through.
- `pcb/`: the KiCad project for the board mounted behind the faceplate: the schematic, the board with its parts placed (switches behind the faceplate's holes, backlight LEDs spread over the board, chips on the back, mounting holes), and `io-map.md`, the panel's MobiFlight input and output numbers and its cables' pinouts. The numbers are also printed on the controller board's back, and each pinout on this board's back, beside its connector. Every board's back also prints its title, the project's version (`pyproject.toml`'s) and the commit it is built from, beside a square where JLCPCB prints a 2D barcode when asked to.

`panel/commons/` holds what the panels share: the generator code, the OpenSCAD module library (with [BOSL2](https://github.com/BelfrySCAD/BOSL2) as a submodule), the KiCad libraries (`kicad-lib/README.md` lists their sources and licenses), and the controller board (`controller/`, with `pcb/pin-map.md` listing the Arduino pin behind each cable line).

`parts/` holds the printed parts that don't belong to a single panel: the Korry pushbutton (`korry-switch/korry.scad`, our own design: a button, a housing and a spacer around an 8 × 8 mm switch, self-locking or momentary as the A320's pushbutton, and two 3 mm LEDs), and the FIRE pushbutton, the same two Korrys wide, over two switches and four red LEDs, the round pushbutton without lights, as the A320's TEST and CALLS buttons (`pushbutton/pushbutton.scad`: a cap on a 6 × 6 mm tactile switch's 13 mm actuator), the guards over the guarded controls (`guard/guard.scad`: a flip-up cover over a Korry, a FIRE pushbutton, a round pushbutton or a toggle, hinged on two blocks screwed to the faceplate's front, and held closed by magnets), and the MCDU and throttle support (FreeCAD).

## Hardware

`make bom` lists every board's parts together, how many of each and on which boards, in `build/pcb/bom/` (HTML and CSV), with `a320-cockpit-digikey.csv` to upload to DigiKey's BOM Manager: every part DigiKey sells, by part number, but those already ordered (the `not_ordered` filter in `kibot-bom.yaml`: empty it for a new order). The Korry and toggle switches, the rotary selectors, the pots and the Arduino come from elsewhere. `make pcbs` also gives each board's own BoM. Besides those parts, you need:

- for each lane, two 1515 aluminium profiles, with M3 T-nuts and countersunk screws for the faceplates' rail holes;
- for each board, 12 mm M3 standoffs: a countersunk screw through the faceplate, a screw through the board;
- for each round pushbutton, its printed cap;
- for each FIRE pushbutton, its three printed parts, the button in translucent red, and its legend, clear with black letters, from the same sheet as the Korrys' (its two self-locking switches and four red LEDs are on the board's BoM as one part);
- for each guard (`panel/overhead/controls.md` lists the guarded controls, with their colours), its printed cover and pair of blocks, two M3 × 6 mm countersunk screws (ISO 10642), two short M3 heat-set inserts (3 mm long, in a 4 mm hole), four 3 × 2 mm neodymium magnets and a piece of 1.75 mm filament for its pin;
- for each Korry, its three printed parts, and its legend printed on transparency film, glued in the button's face: `panel/overhead/legends.svg` has every Korry's on one A4 sheet, with cut marks, and says which switch takes each (the switch and its 3 mm LEDs are on the board's BoM as one part, with the LEDs' colours as the A320's lights: the board marks each beside its LED);
- for the controller, four 30 mm M3 standoffs and eight M3 screws, to fix it behind the AIR COND board, and a 12 V supply with a barrel plug.

The cables from the controller to the panels are in the BoM: ribbons to press, and power cables to assemble from pre-crimped leads, or to crimp from wire where they are longer than the longest lead. The controller's `pcb/pin-map.md` lists each, with its length.

## Building

You need make, curl and Docker: whatever Python the system has, the Makefile installs its own. It downloads a pinned [uv](https://docs.astral.sh/uv/) into `.tools/`, which installs the Python in `.python-version` there, a prebuilt one; a pinned [Poetry](https://python-poetry.org/) goes in `.tools/` too, and the dependencies in `.venv/`. OpenSCAD and [KiBot](https://github.com/INTI-CMNB/KiBot) run from pinned Docker images.

```bash
git clone --recurse-submodules git@github.com:gehel/a320-cockpit.git
cd a320-cockpit
make install     # Python toolchain and dependencies, and the BOSL2 submodule
make check       # ruff, mypy and pytest
make generate    # generate the faceplates, schematics, boards and the overhead's overview
make faceplates  # render the faceplates to build/faceplates/, in pieces and whole (STL and 3MF)
make parts       # render the printed parts (the Korry's, the round pushbutton's, the guards) to build/parts/ (STL and 3MF)
make pcbs        # ERC, DRC and fabrication outputs to build/pcb/
make bom         # every board's parts together, to build/pcb/bom/
make kit         # all of the above, then what it takes to build the panels, to build/kit/, and Printables' files
make route       # route the boards with Freerouting, then regenerate them
make release     # tag the version and push the tag: CI publishes the release
```

`make kit` gathers, into `build/kit/`, only what it takes to build the panels: a folder for each board, with its faceplate's pieces (STL, and 3MF with their colours) and, for a larger bed, the whole faceplate, its fabrication zip for a PCB maker, its assembly guide, BoM and schematic and its MobiFlight map; the printed parts every panel shares; every board's parts together; and a README with the build steps. CI builds it on every push to `main`: download the `a320-cockpit-kit` artifact from the Kit workflow's run.

It also gathers, into `build/printables/`, what the model's page on Printables publishes: the faceplates and the printed parts, as STL and 3MF, the legend sheet, the list of controls, and the page, [`doc/printables.md`](doc/printables.md): its settings and its description, which `make generate` keeps up to date.

`make route` needs KiCad 10, with the Freerouting plugin from its Plugin and Content Manager, and Java.

`make kit` and `make route` run on the system's Python (KiCad's, for its `pcbnew` module), not the Makefile's: it must be 3.11 or later, as on Ubuntu 24.04 and later.

`make help` lists every target.

## Changing a panel

Edit its `__init__.py`, run `make generate` (or `.venv/bin/python -m panel.overhead.lights`, from the repo root, for one panel), and commit the generated files with it. The tests check that the committed faceplate, schematic, board and `io-map.md` match the description, and that the faceplate's holes line up with the board's parts.

Regenerating keeps a board's routing, even if its parts moved: after changing a panel's layout, route its board again with `make route BOARDS=panel/overhead/lights/pcb/a320-overhead-lights.kicad_pcb`. To edit the routing by hand, open the `pcb/` project in KiCad 10, save, and run `make generate` before committing: it keeps the tracks, and writes the file as the tests expect it.

## Versions and releases

The version, in `pyproject.toml`, is semantic: it says what you can mix, what you built or ordered from one release with what you make from another. Every board prints it on its back, with the commit it is built from.

- **Major** (2.0.0): what was built from the last release no longer works with this one. A control moved or its hole changed, another part behind a hole, the screws between a board and its faceplate, a cable's pinout, a MobiFlight number (a profile set up for the last release no longer works), the controller's pins.
- **Minor** (1.1.0): what was built still works. A new panel, the markings, a board's other parts, routing or silkscreen, the BoM but the parts behind the holes, the LEDs' colours, the printed parts.
- **Patch** (1.0.1): nothing to build changes: code, tests, tooling.

`panel/compatibility.py` lists what each level covers. A test compares what each level covers with the last release's (`release.json`) and fails until the version has gone as far as the changes: `python -m panel.release bump minor` (or `major`, `patch`) sets it, then `make generate` prints it on the boards.

To release, push `main` and run `make release`: it tags the version and pushes the tag. CI's Release workflow then runs the checks and builds the kit from the tag, publishes it as a GitHub release (`a320-cockpit-kit-v1.0.0.zip`, with notes on what changed, and `a320-cockpit-printables-v1.0.0.zip`), records the release in `release.json` on `main` and moves the version to the next patch. If it fails before publishing, delete the tag (`git push --delete origin v1.0.0` and `git tag -d v1.0.0`), fix, and run `make release` again. Printables has no API to upload to: put the release's Printables files on its page by hand, as `doc/printables.md` says.

## CI

Every pull request and every push to `main` runs the Python checks, renders the faceplates and the printed parts, and checks and builds the PCBs and the BoM with KiBot. Each run keeps its STLs and PCB outputs (gerbers, PDFs, BoM) as artifacts. A version's tag runs the checks and builds the kit on it, then publishes the release (see Versions and releases).

## License

The panels, the faceplates and the printed parts, are in the public domain (CC0 1.0). The boards are under the CERN Open Hardware Licence version 2, Permissive (CERN-OHL-P-2.0), and the code under the Apache License 2.0. [`LICENSE.md`](LICENSE.md) says which files take which, and what comes from others with its own license; [`REUSE.toml`](REUSE.toml) gives each file's, and `make licenses` checks every file has one.
