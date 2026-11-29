# a320-cockpit

3D-printed panels and their PCBs for a home A320 cockpit simulator.

Each panel lives in `panel/<area>/<panel>/`, for example `panel/overhead/lights/`:

- `__init__.py`: the panel described as positioned components (toggle switches, Korry pushbuttons, potentiometers, labels, lines). The faceplate and a KiCad schematic are generated from it.
- `<name>.scad`: the faceplate, in OpenSCAD.
- `pcb/`: the KiCad project for the board mounted behind the faceplate.

`panel/commons/` holds what the panels share: the generator code, the OpenSCAD module library (with [BOSL2](https://github.com/BelfrySCAD/BOSL2) as a submodule) and the KiCad library. `parts/` holds printed parts that don't belong to a single panel.

## Building

You need make, Python 3.10 or later, [Poetry](https://python-poetry.org/) and Docker. OpenSCAD and [KiBot](https://github.com/INTI-CMNB/KiBot) run from pinned Docker images.

```bash
git clone --recurse-submodules git@github.com:gehel/a320-cockpit.git
cd a320-cockpit
make install     # Python dependencies and the BOSL2 submodule
make check       # ruff, mypy and pytest
make generate    # run the panel generators
make faceplates  # render the faceplates to build/faceplates/
make pcbs        # ERC, DRC and fabrication outputs to build/pcb/
```

`make help` lists every target.

## CI

Every pull request and every push to `main` runs the Python checks, renders the faceplates and checks and builds the PCBs with KiBot. Each run keeps its STLs and PCB outputs (gerbers, PDFs, BoM) as artifacts.
