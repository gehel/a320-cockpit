# a320-cockpit

3D-printed panels and their PCBs for a home A320 cockpit simulator, driven by [MobiFlight](https://www.mobiflight.com/).

Each panel board reads its switches through 74HC165 shift registers and lights its Korry LEDs and backlight through TLC5917 LED drivers, both supported by MobiFlight. Two ribbon cables, sized to the lines each panel uses, and a power cable connect it to the controller board, an Arduino Mega 2560 Pro with a port for each panel. The Arduino runs from the PC's USB and powers the panels' logic, so neither can power the other through the lines between them; a regulator on the controller's 12 V input powers their Korry LEDs and displays, on the power cable with the backlight's 12 V.

The overhead panel's forward lanes are done. The center lane has four panels: FIRE, HYD and FUEL stacked, ELEC, AIR COND, and the lights panel (ANTI ICE, CABIN PRESS, EXT LT, APU, INT LT, SIGNS). The side lanes, narrower, have the rest of the forward overhead in four panels: ADIRS and FLT CTL; EVAC, EMER ELEC PWR, GPWS and RCDR; OXYGEN, CALLS and WIPER on the left; FLT CTL, CARGO SMOKE, VENTILATION, ENG and WIPER on the right. Each lane's faceplates (330 mm wide in the center, 170 mm each side) screw onto two 1515 aluminium profiles, one down each side. The aft overhead and the 3rd audio control panel are planned, their sizes only estimated so far:

![The overhead's lanes: the built panels and the planned ones, to scale](panel/overhead/overview.svg)

Each panel lives in `panel/<area>/<panel>/`, for example `panel/overhead/lights/`:

- `__init__.py`: the panel described as positioned components (toggle switches, Korry pushbuttons, potentiometers, rotary selectors, displays, labels, lines) and its backlight. The faceplate and the board are generated from it.
- `<name>.scad`: the faceplate, in OpenSCAD, and `print/`, what gets printed: the center lane's panels are wider than the Prusa MK3S bed, so each is printed in two pieces, held together by the board they are screwed to; the side lanes' print whole.
- `pcb/`: the KiCad project for the board mounted behind the faceplate: the schematic, the board with its parts placed (switches at the faceplate's holes, backlight LEDs spread over the board, chips on the back, mounting holes), and `io-map.md`, the MobiFlight input and output numbers of the panel, also printed on the controller board's back; each cable's pinout is printed beside its connector. The boards are routed by hand in KiCad; regenerating them keeps the routing.

`panel/commons/` holds what the panels share: the generator code, the OpenSCAD module library (with [BOSL2](https://github.com/BelfrySCAD/BOSL2) as a submodule), the KiCad libraries, and the controller board (`controller/`, with `pcb/pin-map.md` listing the Arduino pin behind each cable line). `parts/` holds printed parts that don't belong to a single panel.

## Building

You need make, Docker and [pyenv](https://github.com/pyenv/pyenv#installation), with [what it needs to build Python](https://github.com/pyenv/pyenv/wiki#suggested-build-environment). The Makefile does the rest: pyenv installs the Python in `.python-version`, a pinned [Poetry](https://python-poetry.org/) goes in `.tools/`, and the dependencies in `.venv/`. OpenSCAD and [KiBot](https://github.com/INTI-CMNB/KiBot) run from pinned Docker images.

```bash
git clone --recurse-submodules git@github.com:gehel/a320-cockpit.git
cd a320-cockpit
make install     # Python toolchain and dependencies, and the BOSL2 submodule
make check       # ruff, mypy and pytest
make generate    # generate the faceplates, schematics, boards and the overhead's overview
make faceplates  # render the faceplate pieces to build/faceplates/
make pcbs        # ERC, DRC and fabrication outputs to build/pcb/
```

`make help` lists every target.

## CI

Every pull request and every push to `main` runs the Python checks, renders the faceplates and checks and builds the PCBs with KiBot. Each run keeps its STLs and PCB outputs (gerbers, PDFs, BoM) as artifacts.
