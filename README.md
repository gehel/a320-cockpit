# a320-cockpit

[![Built with AI: Claude Code](https://img.shields.io/badge/built_with_AI-Claude_Code-D97757?logo=claude&logoColor=white)](#how-this-project-uses-ai)

Panels for a home-built A320 cockpit, for your flight simulator: the overhead panel, 3D printed, lit from behind, with working toggles, Korry pushbuttons, guarded switches, knobs and displays.

Each panel is a printed faceplate on a board that carries its controls, their lights and the backlight. A controller board, an Arduino running [MobiFlight](https://www.mobiflight.com/), connects the boards to the simulator over USB: MobiFlight reads the switches and lights the lights. The panels reproduce the A320's overhead as Microsoft Flight Simulator shows it, and their controls behave as the real aircraft's, as the Fenix A320 simulates them.

![The overhead's lanes to scale: each panel's faceplate with its markings and the board behind it, and the planned panels](panel/overhead/overview.svg)

## What you can build

The overhead's forward part, in three lanes of panels, top to bottom:

- the center lane, 330 mm wide: FIRE, HYD and FUEL; ELEC; AIR COND; and the lights panel (ANTI ICE, CABIN PRESS, EXT LT, APU, INT LT, SIGNS);
- the left lane, 170 mm wide: COCKPIT DOOR VIDEO and ADIRS; FLT CTL, EVAC, EMER ELEC PWR and GPWS; RCDR, OXYGEN, CALLS, RAIN RPLNT and WIPER;
- the right lane, 170 mm wide: FLT CTL, CARGO HEAT and CARGO SMOKE; VENTILATION, ENG MAN START, WIPER and RAIN RPLNT.

Each lane's faceplates screw onto two 1515 aluminium profiles, one down each side. [`controls.md`](panel/overhead/controls.md) lists every control: what it is, how it moves (latching or momentary, its positions), its guard and its lights' colours.

This is a work in progress:

- every panel's faceplate and board is designed, and the boards are routed and pass KiCad's checks. The Korry pushbutton and the toggles' mounting are tested on hardware; [`TODO.md`](TODO.md) lists what is still to check;
- the center lane's four panels are being built, the lights and AIR COND the furthest along: the [build log](doc/build-log/README.md) follows them;
- the controller has a port for each of the center lane's four panels; the side lanes' aren't wired yet;
- the CKPT DOOR BK UP panel above FIRE, the 3rd audio control and radio management panels, and the aft overhead are planned.

![The center lane being built, on its rails: the lights and AIR COND panels with their controls, ELEC and FIRE, HYD and FUEL still bare faceplates](doc/build-log/2026-12-30-center-lane-front.jpg)

## Download

Each [release](https://github.com/gehel/a320-cockpit/releases) has two zips:

- `a320-cockpit-kit-v<version>.zip`, the build kit: everything it takes to build the panels. Start from its README, which lists the panels, their faceplates' sizes, how many of each printed part they take, and the steps below. It holds:
  - a folder for each board (`overhead/<panel>/`, `controller/`), with:
    - `faceplate/`: the faceplate, in pieces that fit a Prusa MK3S bed, as STL and as 3MF (the 3MF keeps the markings' colours), and whole in `whole/`, for a bed that takes it;
    - `pcb/`: the fabrication zip to order the board, its interactive assembly guide (`…-ibom.html`), its parts list, its schematic and renders;
    - `io-map.md`: its MobiFlight inputs and outputs, and its cables' pinouts;
  - `bom/`: every board's parts together, and a file to order them from DigiKey;
  - `printed-parts/`: the Korry and FIRE pushbuttons' parts, the round pushbuttons' caps, the pots' and rotary selectors' knobs and the guards, as STL and 3MF, and the legend sheet;
  - `overhead/`: the list of controls and the overview;
  - `licenses/`.
- `a320-cockpit-printables-v<version>.zip`: only what you print: each panel's faceplate in a folder of its own, in pieces and whole, and the printed parts in `parts/`, as STL and 3MF, the legend sheet and the list of controls, with a picture of each faceplate. They are what the project's Printables page publishes, once it is up.

What's on `main`, before it is released, is in the latest run of the [Kit workflow](https://github.com/gehel/a320-cockpit/actions/workflows/kit.yml): its `a320-cockpit-kit` and `a320-cockpit-printables` artifacts (downloading them takes a GitHub account).

Every board prints its version on its back. Within a major version, the faceplates and the boards fit together: a faceplate printed from 1.0 fits a board from 1.3, and a MobiFlight setup made for 1.0 still works. The other printed parts and the standoffs may change from one minor version to the next: take them all from the same one. A new major version (2.0) changes a hole, the footprint behind one, a cable's pinout or a MobiFlight number. The release notes say what changed.

## What to buy

- **The boards:** upload each board's `pcb/…-fabrication.zip` to a PCB maker: two layers, 1.6 mm thick. At JLCPCB, ask for a 2D barcode where the solid square on the board's back marks it: Mark on PCB, 2D barcode, Specify position, 5 mm square.
- **Their parts:** `bom/a320-cockpit-bom.html` (and `.csv`) lists every board's parts together, how many of each and on which boards, with the LEDs' colours and the switches' types; each board's `pcb/…-bom.csv` lists its own. Upload `bom/a320-cockpit-digikey.csv` to DigiKey's BOM Manager for every part DigiKey sells. The Korry and toggle switches, the rotary selectors and the Arduino Mega 2560 Pro come from elsewhere: the BoM lists them.
- **The cables** from the controller to the panels are in the BoM too: ribbons with IDC sockets to press, and power cables to assemble from pre-crimped JST XH leads, or to crimp from wire where they are longer than the longest lead. The controller's `pin-map.md` lists each, with its length.

## Hardware

Besides the BoM, you need:

- for printing: clear PLA or PETG for the faceplates, and grey paint; opaque, black and translucent red filament for the Korrys and the FIRE pushbuttons; light grey filament for the knobs, and black paint for their lines; red, black or clear PETG for the guards; transparency film for the legends;
- for each lane, two 1515 aluminium profiles, with M3 T-nuts and countersunk screws for the faceplates' rail holes;
- for each board, a 15 mm M3 standoff at each of its screws, female at both ends, or a printed one (`standoff`), which the screws cut their thread in; into each, an M3 × 8 mm countersunk screw (ISO 10642) through the faceplate and an M3 × 8 mm pan head screw through the board;
- for each Korry, its three printed parts, and its legend, printed on transparency film and glued in the button's face (the switch and its two 3 mm LEDs are on the board's BoM as one part, the LEDs in the A320's lights' colours: the board marks each beside its LED);
- for each FIRE pushbutton, its three printed parts, the button in translucent red, and its legend, clear with black letters, from the same sheet as the Korrys' (its two momentary switches and four red LEDs are on the board's BoM as one part);
- for each round pushbutton, its printed cap;
- for each display, its printed spacer (`digit-spacer`), which raises its three digits toward the faceplate: it is made for digits with 6 mm leads on a 1 mm thick board (for another, set `lead_length` and `pcb_thickness` in `parts/digit-spacer/digit-spacer.scad`: a 1.6 mm board takes a 3.4 mm spacer rather than 4 mm);
- for each pot, its printed knob, which pushes onto the shaft (a bought knob takes a 6 mm D shaft, at most 10.5 mm deep: the shaft stands 12 mm out of the faceplate);
- for each rotary selector, its printed knob, which pushes onto the switch's knurled shaft (6 mm, 18 teeth, 12 mm long past its bushing; for another, set its sizes in `parts/knob/knob.scad`);
- for each guard (the list of controls gives the guarded controls, with their colours), its printed cover and pair of blocks, two M3 × 6 mm countersunk screws (ISO 10642), two short M3 heat-set inserts (3 mm long, in a 4 mm hole), four 3 × 2 mm neodymium magnets and a piece of 1.75 mm filament for its pin;
- for the controller, four 30 mm M3 standoffs and eight M3 screws, to fix it behind the AIR COND board, and a 12 V supply with a barrel plug.

## Printing

**The faceplates** print face up in clear PLA or PETG. Paint their faces grey, then sand the paint off the markings, their lines and text raised 0.8 mm on the 3 mm plate: the backlight shines through them. The center lane's faceplates, 330 mm wide, come in two pieces for a Prusa MK3S's bed, which the board behind them holds together, and whole for a bed that takes them. The side lanes' print whole.

**The printed parts** need no supports. The kit's README says how many of each the panels take.

| Part | For | Print it |
| --- | --- | --- |
| `korry-button`, `korry-housing`, `korry-spacer` | each Korry pushbutton | the button opaque, face up; the housing black, top down; the spacer as it stands on the board |
| `fire-button`, `fire-housing`, `fire-spacer` | each FIRE pushbutton | the button translucent red, face up; the housing black, top down; the spacer as it stands on the board |
| `pushbutton-cap` | each round pushbutton (TEST, CALLS…) | standing on its base |
| `knob-temperature`, `knob-ldg-elev`, `knob-integ-lt` | each pot: the temperature selectors (COCKPIT, FWD CABIN, AFT CABIN, CARGO HEAT AFT), LDG ELEV, OVHD INTEG LT | light grey, on its skirt; paint its line black |
| `knob-selector` | each rotary selector (PACK FLOW, X BLEED, WIPER, IR MODE) | light grey, on its skirt; paint its line black |
| `guard-korry` | each guarded Korry or round pushbutton | face up, in its guard's colour |
| `guard-fire` | each FIRE pushbutton | face up, in its guard's colour |
| `guard-switch` | each guarded toggle | on its plate's top, in its guard's colour |
| `guard-blocks` | each guard, a pair | on their bottoms |
| `standoff` | each screw between a board and its faceplate | on a flat side, solid (4 perimeters, or 100 % infill) |
| `digit-spacer` | each display (BAT 1, BAT 2) | as it stands on the board |

**The legends:** print `printed-parts/korry-legends-A4.svg` at its actual size on transparency film, and cut the legends out along their marks. The sheet's notes say which switch takes each. For film cut in 10 × 10 cm squares, print the same legends on the 4 sheets `printed-parts/korry-legends-10x10cm-1.svg` to `-4.svg` instead, and the A4 sheet on paper for its notes. To print on the film's back face, glued printed side down against the button, print the mirrored sheets instead: `korry-legends-A4-mirrored.svg`, `korry-legends-10x10cm-mirrored-1.svg`…

## Assembling

The [build guide](doc/build-guide.md) gives the whole build in order; these are the details of its assembly steps.

1. **Solder each board** with its interactive assembly guide, `pcb/…-ibom.html`: where each part goes, to tick off as you go. The silkscreen marks each Korry LED with its colour (RED, AMB, GRN, BLU, WHT).
   - **A Korry:** put its spacer on the board, around the switch; stand its LEDs on the switch and the spacer, their legs through the spacer's slots and the board; solder the LEDs and the switch. Put the housing on, its tabs in the board's slots, and the button in it, on the switch's stem. Glue the legend in the button's face, the upper legend toward the top of the panel. A FIRE pushbutton is the same, over two switches and four red LEDs.
   - **A round pushbutton:** solder its tactile switch, and press the cap onto its actuator before the faceplate goes on: the cap's base, wider than the faceplate's hole, keeps it from coming out.
   - **A display:** stand its spacer on the board, put its digits' leads through the spacer and the board, press the digits down flat, and solder them from the back.
2. **Fit the guards** to the faceplate: press an insert into each block's bottom with a soldering iron, and glue a magnet into each block's and each cover cheek's pocket, a cheek's facing its block's (mind their poles). Screw the blocks on from the faceplate's back, put the cover between them, push the pin through all three, and cut it flush.
3. **Mount the faceplate**, or its pieces, on the board's standoffs: screw the standoffs on the board's front from its back, then the faceplate on them, through its face. In a printed standoff, the screws cut their own thread: drive them in straight, and stop once they are snug. Then mount the faceplate on its lane's rails, with countersunk M3 screws into T-nuts, and push each pot's knob onto its shaft until it stops on the shaft's end: its bore turns it the right way. Turn each rotary selector to its middle position, and push its knob on with its pointer straight up.
4. **Mount the controller** behind the AIR COND board, on its four 30 mm standoffs. It takes the 12 V supply on its jack, for the lights, and the PC's USB.
5. **Connect each panel** to its port on the controller with the cables the controller's `pin-map.md` lists: an input ribbon, an output ribbon and a power cable at most. Each board's back prints its connectors' pinouts.

## Setting up MobiFlight

Flash MobiFlight's firmware onto the Arduino Mega with MobiFlight's connector, then add its devices: each board's `io-map.md` says which, and the controller's `pin-map.md` the Arduino pins behind them:

- each panel's inputs, on one or two input shift registers (74HC165): `io-map.md` numbers each one, the control and contact it reads, and whether it latches or springs back;
- its lights, on an output shift register (TLC5917): each Korry light, and the backlight strings;
- its 7-segment displays, on MAX7219s;
- its pots, on the Arduino's analog inputs;
- the two dimming lines, shared by every panel, each a PWM output: one for the Korrys' lights, one for the backlight.

Then link each input and output to your simulator's aircraft, the Fenix A320's events and variables, in MobiFlight.

For the AIR COND and lights panels (the latter ANTI ICE, CABIN PRESS, EXT LT, APU, INT LT and SIGNS), with the Fenix A320, `panel/mobiflight/` (the build kit's `mobiflight/`) has both done, in the files MobiFlight 11.4 takes. They haven't been tried on the hardware nor in the simulator yet:

1. In MobiFlight's settings, open [`a320-overhead.mfmc`](panel/mobiflight/a320-overhead.mfmc), the devices, on the Arduino, and upload it. It replaces the devices already there, and names the board `A320 overhead`.
2. Open [`a320-overhead-fenix.mfproj`](panel/mobiflight/a320-overhead-fenix.mfproj), the project. It finds the board by that name; if it doesn't, bind its controller to your board by hand.
3. Turn LDG ELEV's knob fully counterclockwise: it points at AUTO, where the configuration reads AUTO. Its bore puts it there, within the pot's tolerance (10°); a bought knob needs a set screw, to set it there. The pot turns 280°, so the pointer stops a little past 12, short of 14.

## License

The faceplates and the printed parts are in the public domain (CC0 1.0): print them, change them, share them or sell them, without asking. The boards are under the CERN Open Hardware Licence version 2, Permissive (CERN-OHL-P-2.0): make them, change them, sell them, keeping their license's notice. The code is under the Apache License 2.0. [`LICENSE.md`](LICENSE.md) says which files take which, and what comes from others with its own license.

---

# How it's made

## How this project uses AI

The panels aren't invented: they reproduce the A320's overhead, its controls, labels, lights and layout, after screenshots of Microsoft Flight Simulator's A320 and reference pictures of the aircraft. AI writes the code that builds them.

- [Claude Code](https://claude.com/claude-code), Anthropic's AI coding assistant, writes the code, as the author directs it: the Python that describes each panel and generates its faceplate, schematic and board, the OpenSCAD models of the printed parts, the tests and the documentation. Nearly every commit says so, `Co-Authored-By: Claude`.
- The author decides what to build and how, reviews the changes, and checks the results: the renders against the references, and the parts on hardware as they get built. The Korry's footprint is tested; [`TODO.md`](TODO.md) lists what is still to check.
- No AI model makes the geometry or the boards: OpenSCAD makes the faceplates and the printed parts from their sources, the generators the schematics and the boards, Freerouting routes them, and KiCad's ERC and DRC check them.

## From a description to the files

Each panel is described once, in Python, as a list of positioned components. Its faceplate (OpenSCAD), its schematic and its board's placement (KiCad) are generated from that description; [Freerouting](https://freerouting.app/) then routes the boards.

## The electronics

Each panel's board reads its switches through 74HC165 shift registers, and drives its Korry LEDs and backlight through TLC5917 LED drivers and its 7-segment displays through MAX7219s, all chips that MobiFlight supports. Its pots go straight to the Arduino's analog inputs.

The controller board, an Arduino Mega 2560 Pro fixed behind the AIR COND board, has a port for each of the center lane's panels. Each panel connects to its port with up to three cables: an input ribbon and an output ribbon, each sized to the lines the panel uses, and a power cable.

The Arduino runs from the PC's USB and powers the panels' logic and pots: the Arduino's pins only meet chips it powers itself, and the pots share its ADC's reference. A 12 V supply on the controller powers the backlight and, through a regulator, the Korry LEDs and displays, on each panel's power cable.

## Layout

Each panel lives in `panel/<area>/<panel>/`, for example `panel/overhead/lights/`:

- `__init__.py`: the panel described as positioned components (toggle switches, Korry pushbuttons, potentiometers, rotary selectors, displays, labels, lines) and its backlight.
- `<name>.scad`: the faceplate, in OpenSCAD, and `print/`, what gets printed: the faceplate, or where it is wider than a Prusa MK3S's bed, its pieces, which the board they are screwed to holds together.
- `pcb/`: the KiCad project for the board mounted behind the faceplate: the schematic, the board with its parts placed (switches behind the faceplate's holes, backlight LEDs spread over the board, chips on the back, mounting holes), and `io-map.md`, the panel's MobiFlight input and output numbers and its cables' pinouts. The numbers are also printed on the controller board's back, and each pinout on this board's back, beside its connector. Every board's back also prints its title, the project's version (`pyproject.toml`'s) and the commit it is built from, beside a square where JLCPCB prints a 2D barcode when asked to.

`panel/commons/` holds what the panels share: the generator code, the OpenSCAD module library (with [BOSL2](https://github.com/BelfrySCAD/BOSL2) as a submodule), the KiCad libraries (`kicad-lib/README.md` lists their sources and licenses), and the controller board (`controller/`, with `pcb/pin-map.md` listing the Arduino pin behind each cable line).

`parts/` holds the printed parts that don't belong to a single panel, each in OpenSCAD, its header explaining its design: the Korry pushbutton (`korry-switch/korry.scad`, our own design: a button, a housing and a spacer around an 8 × 8 mm momentary switch and two 3 mm LEDs), and the FIRE pushbutton, the same two Korrys wide, over two switches and four red LEDs; the round pushbutton without lights, as the A320's TEST and CALLS buttons (`pushbutton/pushbutton.scad`: a cap on a 6 × 6 mm tactile switch's 15 mm actuator); the guards over the guarded controls (`guard/guard.scad`: a flip-up cover over a Korry, a FIRE pushbutton, a round pushbutton or a toggle, hinged on two blocks screwed to the faceplate's front, and held closed by magnets); and the MCDU and throttle support (FreeCAD).

`doc/` holds the documents for builders: [`build-guide.md`](doc/build-guide.md) takes them through the build, step by step; [`printables.md`](doc/printables.md) is the project's page on Printables, its settings and its description. [`build-log/`](doc/build-log/README.md) shows the panels as they get built, in dated photos.

## Building from source

You need make, curl and Docker: whatever Python the system has, the Makefile installs its own. It downloads a pinned [uv](https://docs.astral.sh/uv/) into `.tools/`, which installs the Python in `.python-version` there, a prebuilt one; a pinned [Poetry](https://python-poetry.org/) goes in `.tools/` too, and the dependencies in `.venv/`. OpenSCAD and [KiBot](https://github.com/INTI-CMNB/KiBot) run from pinned Docker images.

```bash
git clone --recurse-submodules git@github.com:gehel/a320-cockpit.git
cd a320-cockpit
make install     # Python toolchain and dependencies, and the BOSL2 submodule
make check       # ruff, mypy, reuse (every file's license) and pytest
make generate    # generate the faceplates, schematics, boards and the overhead's overview
make faceplates  # render the faceplates to build/faceplates/, in pieces and whole (STL and 3MF), and a picture of each (PNG)
make parts       # render the printed parts (the Korry's, the round pushbutton's, the guards) to build/parts/ (STL and 3MF)
make legends     # lay the Korrys' legends out to print on transparency film, A4 and 10 × 10 cm, plain and mirrored, to build/legends/
make pcbs        # ERC, DRC and fabrication outputs to build/pcb/
make bom         # every board's parts together, to build/pcb/bom/
make kit         # all of the above, then the build kit, to build/kit/, and Printables' files, to build/printables/
make route       # route the boards with Freerouting, then regenerate them
make release     # tag the version and push the tag: CI publishes the release
```

`make bom` writes `a320-cockpit-digikey.csv` without the parts already ordered: the `not_ordered` filter in `kibot-bom.yaml`, to empty for a new order.

`make kit` writes the build kit, and the Printables files with their page, [`doc/printables.md`](doc/printables.md), whose lists `make generate` keeps up to date. CI builds both on every push to `main`.

`make route` needs KiCad 10, with the Freerouting plugin from its Plugin and Content Manager, and Java.

`make kit`, `make legends` and `make route` run on the system's Python (KiCad's, for its `pcbnew` module), not the Makefile's: it must be 3.11 or later, as on Ubuntu 24.04 and later.

`make help` lists every target.

## Changing a panel

Edit its `__init__.py`, run `make generate` (or `.venv/bin/python -m panel.overhead.lights`, from the repo root, for one panel), and commit the generated files with it. The tests check that the committed faceplate, schematic, board and `io-map.md` match the description, and that the faceplate's holes line up with the board's parts.

Regenerating keeps a board's routing, even if its parts moved: after changing a panel's layout, route its board again with `make route BOARDS=panel/overhead/lights/pcb/a320-overhead-lights.kicad_pcb`. To edit the routing by hand, open the `pcb/` project in KiCad 10, save, and run `make generate` before committing: it keeps the tracks, and writes the file as the tests expect it.

Every file takes a license: `REUSE.toml` gives each its own, after the [REUSE](https://reuse.software) specification, and `make licenses`, in `make check`, fails on a file without one. A file from elsewhere keeps its license: add its annotation.

## Versions and releases

The version, in `pyproject.toml`, is semantic: it says what a builder can mix, what they built or ordered from one release with what they make from another.

- **Major** (2.0.0): a faceplate or a board made from the last release can't be reused with this one. A control moved or its hole changed, another footprint behind a hole, the screws between a board and its faceplate, a cable's pinout, a MobiFlight number (a profile set up for the last release no longer works), the controller's pins.
- **Minor** (1.1.0): the faceplates and the boards can be reused. A new panel, the markings, a board's other parts, routing or silkscreen, the BoM, the LEDs' colours, the standoffs' length and the printed parts other than the faceplates (which may have to be printed again), the documents in the kit.
- **Patch** (1.0.1): nothing to build changes: code, tests, tooling.

`panel/compatibility.py` lists what each level covers. A test compares what each level covers with the last release's (`release.json`) and fails until the version has gone as far as the changes: `python -m panel.release bump minor` (or `major`, `patch`) sets it, then `make generate` prints it on the boards.

To release, push `main` and run `make release`: it tags the version and pushes the tag. CI's Release workflow then runs the checks and builds the kit from the tag, publishes it as a GitHub release (`a320-cockpit-kit-v1.0.0.zip`, with notes on what changed, and `a320-cockpit-printables-v1.0.0.zip`), records the release in `release.json` on `main` and moves the version to the next patch. If it fails before publishing, delete the tag (`git push --delete origin v1.0.0` and `git tag -d v1.0.0`), fix, and run `make release` again. Printables has no API to upload to: put the release's Printables files on its page by hand, as `doc/printables.md` says.

## CI

Every pull request and every push to `main` runs the Python checks, renders the faceplates and the printed parts, and checks and builds the PCBs and the BoM with KiBot. Each run keeps its STLs and PCB outputs (gerbers, PDFs, BoM) as artifacts. A version's tag runs the checks and builds the kit on it, then publishes the release (see Versions and releases).
