"""What a version's number says about its changes since the last release: semantic versioning, for what gets built.

The project's version, pyproject.toml's MAJOR.MINOR.PATCH, tells a builder what they can mix: what they built or
ordered from one release with what they make from another. Since the last release, it must have gone up at least
as far as its largest change, by these rules.

MAJOR: what was built or ordered from the last release no longer works with what this version makes.
  - the faceplates' holes: a control moved, added or removed, the shape or size of its hole (a guard's blocks too),
    the dimensions of panels.scad that make them (all but the markings', MARKINGS) and its modules that cut them
    (`hole_modules`): a printed faceplate no longer fits the boards;
  - the part behind each hole: its place, its footprint, the part itself (its maker's part number, its type: a
    momentary switch for a self-locking one), but not its LEDs' colours: the parts ordered no longer fit;
  - the screws that hold each board to its faceplate, the standoffs' length (panels.scad's board_gap), which the
    printed parts behind the faceplate are made for, and the holes of the board it carries (the controller);
  - the cables: each board's connectors and the line on each of their pins;
  - the MobiFlight numbers: which control and contact, Korry light, digit, pot or backlight string each input's,
    output's, display's and analog line's number reaches, and each input's action. A MobiFlight profile set up
    for the last release would no longer work;
  - the controller: its Arduino, its power input, its mounting holes, and the Arduino pin behind each line of a
    port;
  - a panel removed, or its port on the controller.
  A control is known by its place on the faceplate, not by its name: renaming it is minor.
MINOR: what was built from the last release still works with this version, which adds or changes something.
  - a new panel, with its board and its port on the controller;
  - the faceplates' markings: labels, lines, titles, their sizes, and panels.scad's modules that draw them; the
    faceplates' cuts into pieces, and their screws into the rails;
  - the boards: their other parts (the backlight, the chips, the resistors), their places, the routing, the outline
    and the silkscreen; their BoM but the parts behind the holes (a resistor's value, an added capacitor, an
    equivalent part), and the LEDs' colours;
  - the cables' lengths, and the controller's board;
  - the printed parts (parts/), which still fit, and the KiCad libraries' footprints, symbols and 3D models;
  - what else the kit holds to build from: the MobiFlight and pin maps, the overview, the list of controls, the
    legend sheet, the hardware list, KiBot's outputs;
  - the Printables page (doc/printables.md), which publishes the printed files, but its version, which every
    release moves: in its text, in its links to the version's tag, and as its major (1.x).
PATCH: nothing a builder gets changes: the code, the tests, the tooling, CI, the documentation for developers.

`fingerprint()` digests what each level covers. release.json holds the last release's, recorded when it was released
(`python -m panel.release record`), and `changes()` compares them: tests/test_compatibility.py checks that the
version has gone as far as `required()` says.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Literal

from panel.commons import PANELS_SCAD, KorrySwitch, PositionedComponent
from panel.commons import controller as controller_board
from panel.commons.controller import cables as controller_cables
from panel.commons.electronics import BARCODE, Assignment, io_map
from panel.commons.kicad.board import Board
from panel.commons.kicad.models import scad_numbers
from panel.commons.kicad.schematic import Circuit
from panel.commons.kicad.sexpr import children, dumps, parse
from panel.commons.kicad.symbols import KICAD_LIB
from panel.commons.kicad.version import PYPROJECT, VERSION_TEXT
from panel.commons.panel import Panel, all_panels
from panel.kit import hardware
from panel.overhead.lanes import CONTROLS, LEGENDS, OVERVIEW
from panel.printables import PAGE

Level = Literal['patch', 'minor', 'major']
LEVELS: tuple[Level, ...] = ('patch', 'minor', 'major')
# The digests of what the major and the minor levels cover: {'major': {'overhead.lights: holes': '…', …}, …}
Fingerprint = dict[str, dict[str, str]]

REPO = PYPROJECT.parent
# panels.scad's dimensions of the markings: the others make holes
MARKINGS = frozenset(
    {
        'outline_height',
        'outline_width',
        'outline_distance',
        'text_size',
        'text_pitch',
        'selector_span',
        'pushbutton_ring',
        'pushbutton_ring_small',
    }
)
# The fields of a part behind a hole that leave it the same part: its LEDs' colours
COLOURS = frozenset({'LEDs'})
# The parts placed on the faceplate's grid but behind no hole: the backlight's LEDs, which are the board's own, and
# the mounting holes, which the screws cover
BEHIND_NO_HOLE = frozenset({'Backlight', 'Mounting'})
# A board's routing, in its file: regenerating the board keeps it
ROUTING = ('segment', 'arc', 'via', 'zone')
# The printed parts' sources, and KiBot's configurations: what the kit's PCB outputs and BoM are
PRINTED_PARTS = 'parts/*/*.scad'
KIBOT = ('kibot.yaml', 'kibot-bom.yaml')


def digest(data: Any) -> str:
    """A short digest of `data`, the same on every Python: its numbers rounded to a micrometre."""
    text = json.dumps(_plain(data), sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _plain(data: Any) -> Any:
    """`data` as JSON takes it: its paths relative to the repository, wherever it is checked out."""
    if is_dataclass(data) and not isinstance(data, type):
        return _plain(asdict(data))
    if isinstance(data, Mapping):
        return {str(_plain(key)): _plain(value) for key, value in data.items()}
    if isinstance(data, list | tuple):
        return [_plain(item) for item in data]
    if isinstance(data, float):
        return round(data, 3) + 0.0  # no -0.0
    if isinstance(data, Path):
        return data.relative_to(REPO).as_posix()
    return data


def _sorted(items: Iterable[Any]) -> list[Any]:
    return sorted((_plain(item) for item in items), key=json.dumps)


# The faceplates' library


def scad_modules(source: str) -> dict[str, str]:
    """An OpenSCAD source's modules, by name: each from its `module` line to its closing brace, at the start of a
    line, as panels.scad writes them."""
    return {found[1]: found[0] for found in re.finditer(r'^module (\w+)\(.*?^\}', source, re.MULTILINE | re.DOTALL)}


def hole_modules(modules: Mapping[str, str]) -> dict[str, str]:
    """The modules that cut a control's hole or a board screw's, and those they call: not the rails' screws."""
    names = [name for name in modules if re.fullmatch(r'\w+_holes?', name) and name != 'rail_hole']
    found: dict[str, str] = {}
    while names:
        name = names.pop()
        if name not in found:
            found[name] = modules[name]
            names += [called for called in re.findall(r'\b(\w+)\s*\(', modules[name]) if called in modules]
    return found


def faceplates_fingerprint(source: str) -> Fingerprint:
    """panels.scad's, its `source`: the dimensions and the modules that make the holes, then the whole file."""
    holes = {name: value for name, value in scad_numbers(source).items() if name not in MARKINGS}
    return {
        'major': {'panels.scad: holes': digest([holes, hole_modules(scad_modules(source))])},
        'minor': {'panels.scad': digest(source)},
    }


# A panel and its board


def panel_name(panel: Panel) -> str:
    return panel.module.removeprefix('panel.')


def reaches(panel: Panel, assignment: Assignment) -> list[Any]:
    """What a MobiFlight number reaches: a control, by its place, and its contact, light (upper or lower), digit or
    wiper; or a backlight string. An input's action goes with it, an LED's colour doesn't."""
    component = next((c for c in panel.components if c.id == assignment.component), None)
    signal, target = assignment.signal, assignment.component
    if isinstance(component, PositionedComponent):
        target = f'{component.x:g}, {component.y:g}'
        if isinstance(component, KorrySwitch) and assignment.device == 'LED':
            signal = ('upper', 'lower')[component.legends.index(signal)]
    action = assignment.detail if assignment.device.startswith('IN_') else ''
    return [assignment.device, assignment.number, target, signal, action]


def _cables(cables: Iterable[Any]) -> list[Any]:
    return [[cable.name, cable.footprint, cable.lines] for cable in cables]


def _board(board: Board, circuit: Circuit, path: Path) -> list[Any]:
    """A board as laid out but for what moves with the version's length, the version and the barcode's square beside
    it, and its routing, as its file has it."""
    barcode = {part.ref for part in circuit.parts if part.lib_id == BARCODE}
    placements = {ref: place for ref, place in board.placements.items() if ref not in barcode}
    texts = [text for text in board.texts if text.text != VERSION_TEXT]
    tree = parse(path.read_text()) if path.exists() else []
    return [placements, board.outline, texts, [dumps(node) for kind in ROUTING for node in children(tree, kind)]]


def _circuit(circuit: Circuit) -> list[Any]:
    """The parts and their nets: the schematic, and the BoM."""
    return sorted((_plain(part) for part in circuit.parts), key=lambda part: part['ref'])


def panel_fingerprint(panel: Panel) -> Fingerprint:
    layout = panel.layout()
    circuit = layout.circuit
    key = panel_name(panel)
    behind = [
        [part.position, part.lib_id, part.footprint, {k: v for k, v in part.fields.items() if k not in COLOURS}]
        for part in circuit.parts
        if part.position and part.section not in BEHIND_NO_HOLE
    ]
    return {
        'major': {
            f'{key}: holes': digest(sorted(c.hole() for c in panel.components if c.hole())),
            f'{key}: parts behind the holes': digest(_sorted(behind)),
            f'{key}: screws': digest([_sorted(layout.screws), _sorted(layout.mounts)]),
            f'{key}: cables': digest(_cables(circuit.cables)),
            f'{key}: MobiFlight numbers': digest(_sorted(reaches(panel, a) for a in circuit.assignments)),
        },
        'minor': {
            f'{key}: faceplate': digest(panel.faceplate_files()),
            f'{key}: board': digest(_board(panel.board_layout(), circuit, panel.board)),
            f'{key}: circuit': digest(_circuit(circuit)),
            f'{key}: MobiFlight map': digest(io_map(circuit)),
        },
    }


# The controller, and what else the kit is built from


def controller_fingerprint() -> Fingerprint:
    circuit = controller_board.circuit()
    pins = controller_board.port_pins()
    own = [
        [part.lib_id, part.footprint, part.fields]
        for part in circuit.parts
        if part.lib_id == controller_board.ARDUINO or part.value == '12V in'
    ]
    major = {'controller: Arduino, power input and mounting holes': digest([_sorted(own), controller_board.HOLE_SPAN])}
    for port in controller_board.ports():
        module = controller_board.PANELS[port.number - 1].removeprefix('panel.')
        lines = {line: pins[port.number, line] for line in port.lines}
        major[f'controller: port of {module}'] = digest([lines, _cables(port.cables)])
    path = controller_board.PCB_DIR / f'{controller_board.PROJECT}.kicad_pcb'
    return {
        'major': major,
        'minor': {
            'controller: board': digest(_board(controller_board.board(circuit), circuit, path)),
            'controller: circuit': digest(_circuit(circuit)),
            'controller: pin map': digest(controller_board.pin_map()),
            'controller: cables': digest([controller_cables.bom_csv(), controller_cables.cable_table()]),
        },
    }


def files_fingerprint() -> Fingerprint:
    def read(paths: Iterable[Path]) -> dict[Path, str]:
        return {path: path.read_text() for path in paths}

    libraries = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in KICAD_LIB.rglob('*') if path.is_file()}
    return {
        'major': {},
        'minor': {
            'printed parts': digest(read(sorted(REPO.glob(PRINTED_PARTS)))),
            'KiCad libraries': digest(dict(sorted(libraries.items()))),
            'overhead: overview, controls and legends': digest(read((OVERVIEW, CONTROLS, LEGENDS))),
            'README: hardware': digest(hardware()),
            'KiBot': digest(read(REPO / file for file in KIBOT)),
        },
    }


# A version, as the Printables page gives it: 1.0.0, in a link to its tag (v1.0.0), and its major (1.x)
VERSIONED = re.compile(r'\bv?\d+\.\d+\.\d+\b|\b\d+\.x\b')


def page_fingerprint(text: str) -> Fingerprint:
    """The Printables page's, its `text`, but its version, wherever it gives it: every release moves it."""
    return {'major': {}, 'minor': {'Printables page': digest(VERSIONED.sub('<version>', text))}}


def merged(*fingerprints: Fingerprint) -> Fingerprint:
    return {level: {k: v for f in fingerprints for k, v in f.get(level, {}).items()} for level in ('major', 'minor')}


def fingerprint() -> Fingerprint:
    """The repository's, as it stands: every panel, the controller, the faceplates' library and what else the kit
    is built from."""
    return merged(
        *(panel_fingerprint(panel) for panel in all_panels()),
        controller_fingerprint(),
        faceplates_fingerprint(PANELS_SCAD.read_text()),
        files_fingerprint(),
        page_fingerprint(PAGE.read_text()),
    )


# Comparing


def changes(old: Fingerprint, new: Fingerprint) -> dict[Level, list[str]]:
    """What changed from `old` to `new`, by level. What the major level covers is minor when it is new (a panel),
    major when it changed or went."""
    found: dict[Level, list[str]] = {'major': [], 'minor': []}
    before, after = old.get('major', {}), new.get('major', {})
    for what in sorted(before.keys() | after.keys()):
        if what not in before:
            found['minor'].append(f'{what} (new)')
        elif what not in after:
            found['major'].append(f'{what} (removed)')
        elif before[what] != after[what]:
            found['major'].append(what)
    before, after = old.get('minor', {}), new.get('minor', {})
    found['minor'] += [what for what in sorted(before.keys() | after.keys()) if before.get(what) != after.get(what)]
    return found


def required(found: Mapping[Level, list[str]]) -> Level:
    """The level of a release with these changes: at least a patch."""
    return 'major' if found.get('major') else 'minor' if found.get('minor') else 'patch'
