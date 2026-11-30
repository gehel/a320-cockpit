"""Write a KiCad schematic from parts and the nets on their pins.

Pins are connected by name, not by drawn wires: each connected pin gets a short
wire stub ending in a net label, or in a power symbol for power nets. Pins
without a net get a no-connect flag. Parts are laid out in titled sections.

Every UUID is derived from the project and the element it identifies, so
regenerating an unchanged circuit writes an identical file, and KiCad keeps
the links between the schematic and the PCB.
"""

from __future__ import annotations

import math
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from panel.commons.geometry import Box
from panel.commons.kicad.sexpr import Node, QStr, dumps
from panel.commons.kicad.symbols import Libraries, LibSymbol, Pin

POWER_NETS = ('+5V', '+12V', 'GND')
SCHEMATIC_VERSION = '20250114'  # KiCad 9

GRID = 2.54
STUB = 2.54
FONT = 1.27
CHAR_WIDTH = 1.1  # approximate width of a label character, in mm
MARGIN = 25.4
GAP = 7.62
TITLE_BLOCK = 40.0
PAPERS = {'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841)}

# Direction vectors in schematic coordinates (y down), by angle (counterclockwise, 0 = right)
_VECTORS = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}
_UUID_NAMESPACE = uuid.UUID('6f4c3a1e-1b0e-4d5f-9a3e-a320c0c4b17e')


@dataclass
class Part:
    """A symbol to place, with the net on each connected pin (by pin number)."""

    ref: str
    lib_id: str
    value: str
    footprint: str = ''
    nets: dict[str, str] = field(default_factory=dict)
    section: str = ''
    fields: dict[str, str] = field(default_factory=dict)
    # Layout hints for the board: a place on the panel (mm, y up), or a part to sit next to
    position: tuple[float, float] | None = None
    near: str | None = None
    # The part's own datasheet, when its symbol is a generic one
    datasheet: str | None = None


@dataclass
class Circuit:
    project: str  # KiCad project name: instances in the schematic refer to it
    title: str
    parts: list[Part]
    generator: str = ''  # the command that writes the schematic, noted in the title block

    def nets(self) -> dict[str, list[tuple[str, str]]]:
        """Every net, with the (reference, pin) pairs on it."""
        nets: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for part in self.parts:
            for pin, net in part.nets.items():
                nets[net].append((part.ref, pin))
        return dict(nets)

    def check(self, libraries: Libraries) -> None:
        """Fail on unknown pins, duplicate references and signal nets with a single pin."""
        refs = [part.ref for part in self.parts]
        duplicates = {ref for ref in refs if refs.count(ref) > 1}
        if duplicates:
            raise ValueError(f'duplicate references: {sorted(duplicates)}')
        for part in self.parts:
            numbers = {pin.number for pin in libraries[part.lib_id].pins}
            unknown = set(part.nets) - numbers
            if unknown:
                raise ValueError(f'{part.ref} ({part.lib_id}) has no pins {sorted(unknown)}')
        lonely = [net for net, pins in self.nets().items() if len(pins) < 2 and net not in POWER_NETS]
        if lonely:
            raise ValueError(f'nets with a single pin: {sorted(lonely)}')


def symbol_uuid(project: str, ref: str) -> str:
    """UUID of a part's symbol: the board's footprints link to it."""
    return str(uuid.uuid5(_UUID_NAMESPACE, f'{project}/symbol/{ref}'))


def root_uuid(project: str) -> str:
    """UUID of the root sheet of a generated project."""
    return str(uuid.uuid5(_UUID_NAMESPACE, f'{project}/root'))


def _fmt(value: float) -> str:
    text = f'{value:.4f}'.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


def _snap(value: float) -> float:
    return math.ceil(value / GRID - 1e-9) * GRID


def _outward(pin: Pin) -> int:
    return (pin.angle + 180) % 360


@dataclass
class _Placed:
    part: Part
    symbol: LibSymbol
    box: Box  # extents relative to the symbol origin, schematic coordinates
    x: float = 0
    y: float = 0


class _Writer:
    def __init__(self, circuit: Circuit, libraries: Libraries):
        self.circuit = circuit
        self.libraries = libraries
        self.root = QStr(root_uuid(circuit.project))
        self.items: list[Node] = []
        self.power_count = 0

    def _uuid(self, key: str) -> QStr:
        return QStr(str(uuid.uuid5(_UUID_NAMESPACE, f'{self.circuit.project}/{key}')))

    # Layout

    def _extents(self, part: Part, symbol: LibSymbol) -> Box:
        lib = symbol.box
        box = Box(lib.min_x, -lib.max_y, lib.max_x, -lib.min_y)
        for pin in symbol.pins:
            dx, dy = _VECTORS[_outward(pin)]
            px, py = pin.x, -pin.y
            net = part.nets.get(pin.number)
            reach = 1.27 if net is None else STUB + (6.0 if net in POWER_NETS else len(net) * CHAR_WIDTH + 1.27)
            fx, fy = px + dx * reach, py + dy * reach
            box = box.union(Box(min(px, fx) - 1.27, min(py, fy) - 1.27, max(px, fx) + 1.27, max(py, fy) + 1.27))
        # Room for the reference above and the value below
        return Box(box.min_x, box.min_y - 3.81, box.max_x, box.max_y + 3.81)

    def _layout(self, placed: list[_Placed], width: float) -> tuple[float, list[tuple[str, float, float]]]:
        """Flow parts left to right within each section; return the total height and section titles."""
        titles = []
        y = MARGIN
        sections: dict[str, list[_Placed]] = {}
        for item in placed:
            sections.setdefault(item.part.section, []).append(item)
        for name, items in sections.items():
            if name:
                titles.append((name, MARGIN, y + 2.54))
                y += 7.62
            x, row_height = MARGIN, 0.0
            for item in items:
                w, h = item.box.max_x - item.box.min_x, item.box.max_y - item.box.min_y
                if x > MARGIN and x + w > MARGIN + width:
                    x, y, row_height = MARGIN, y + row_height + GAP, 0.0
                item.x, item.y = _snap(x - item.box.min_x), _snap(y - item.box.min_y)
                x += w + GAP
                row_height = max(row_height, h)
            y += row_height + 2 * GAP
        return y - MARGIN, titles

    # Elements

    def _properties(self, part: Part, symbol: LibSymbol, x: float, y: float, box: Box) -> list[Node]:
        def prop(name: str, value: str, px: float, py: float, hidden: bool) -> Node:
            effects: list[Node] = ['effects', ['font', ['size', '1.27', '1.27']]]
            if hidden:
                effects.append(['hide', 'yes'])
            return ['property', QStr(name), QStr(value), ['at', _fmt(px), _fmt(py), '0'], effects]

        cx = x + (box.min_x + box.max_x) / 2
        power = symbol.is_power
        props = [
            prop('Reference', part.ref, cx, y + box.min_y + 2.54, hidden=power),
            prop('Value', part.value, cx, y + box.max_y - 1.27, hidden=False),
            prop('Footprint', part.footprint, x, y, hidden=True),
            prop('Datasheet', part.datasheet or symbol.property('Datasheet'), x, y, hidden=True),
            prop('Description', symbol.property('Description'), x, y, hidden=True),
        ]
        props += [prop(name, value, x, y, hidden=True) for name, value in part.fields.items()]
        return props

    def _symbol(self, part: Part, symbol: LibSymbol, x: float, y: float, angle: int, box: Box, key: str) -> Node:
        node: list[Node] = [
            'symbol',
            ['lib_id', QStr(part.lib_id)],
            ['at', _fmt(x), _fmt(y), str(angle)],
            ['unit', '1'],
            ['exclude_from_sim', 'no'],
            ['in_bom', symbol.flag('in_bom')],
            ['on_board', symbol.flag('on_board')],
            ['dnp', 'no'],
            ['uuid', self._uuid(key)],
            *self._properties(part, symbol, x, y, box),
        ]
        numbers = sorted({pin.number for pin in symbol.pins}, key=lambda n: (len(n), n))
        node += [['pin', QStr(number), ['uuid', self._uuid(f'{key}/pin/{number}')]] for number in numbers]
        node.append(
            [
                'instances',
                [
                    'project',
                    QStr(self.circuit.project),
                    ['path', QStr(f'/{self.root}'), ['reference', QStr(part.ref)], ['unit', '1']],
                ],
            ]
        )
        return node

    def _power(self, net: str, x: float, y: float, direction: int, key: str) -> None:
        symbol = self.libraries[f'power:{net}']
        natural = symbol.pins[0].angle
        angle = (direction - natural) % 360
        self.power_count += 1
        ref = f'#PWR{self.power_count:03d}'
        dx, dy = _VECTORS[direction]
        part = Part(ref=ref, lib_id=f'power:{net}', value=net)
        box = Box(dx * 5 - 1, dy * 5 - 1, dx * 5 + 1, dy * 5 + 1)
        self.items.append(self._symbol(part, symbol, x, y, angle, box, key=f'power/{key}'))

    def _label(self, net: str, x: float, y: float, direction: int, key: str) -> None:
        justify: Node = ['justify', 'left', 'bottom'] if direction in (0, 90) else ['justify', 'right', 'bottom']
        self.items.append(
            [
                'label',
                QStr(net),
                ['at', _fmt(x), _fmt(y), str(direction)],
                ['fields_autoplaced', 'yes'],
                ['effects', ['font', ['size', '1.27', '1.27']], justify],
                ['uuid', self._uuid(f'label/{key}')],
            ]
        )

    def _wire(self, x1: float, y1: float, x2: float, y2: float, key: str) -> None:
        self.items.append(
            [
                'wire',
                ['pts', ['xy', _fmt(x1), _fmt(y1)], ['xy', _fmt(x2), _fmt(y2)]],
                ['stroke', ['width', '0'], ['type', 'default']],
                ['uuid', self._uuid(f'wire/{key}')],
            ]
        )

    def _no_connect(self, x: float, y: float, key: str) -> None:
        self.items.append(['no_connect', ['at', _fmt(x), _fmt(y)], ['uuid', self._uuid(f'nc/{key}')]])

    def _text(self, text: str, x: float, y: float) -> None:
        self.items.append(
            [
                'text',
                QStr(text),
                ['exclude_from_sim', 'no'],
                ['at', _fmt(x), _fmt(y), '0'],
                ['effects', ['font', ['size', '2.54', '2.54'], ['bold', 'yes']], ['justify', 'left', 'bottom']],
                ['uuid', self._uuid(f'text/{text}')],
            ]
        )

    # Document

    def build(self) -> list[Node]:
        self.circuit.check(self.libraries)
        placed = [
            _Placed(part, self.libraries[part.lib_id], self._extents(part, self.libraries[part.lib_id]))
            for part in self.circuit.parts
        ]
        # The smallest paper the layout fits on, or the largest one
        for paper, (width, height) in PAPERS.items():  # noqa: B007 (paper is used after the loop)
            used, titles = self._layout(placed, width - 2 * MARGIN)
            if used <= height - 2 * MARGIN - TITLE_BLOCK:
                break

        for title, x, y in titles:
            self._text(title, x, y)
        for item in placed:
            self.items.append(
                self._symbol(item.part, item.symbol, item.x, item.y, 0, item.box, key=f'symbol/{item.part.ref}')
            )
            for pin in item.symbol.pins:
                px, py = item.x + pin.x, item.y - pin.y
                key = f'{item.part.ref}/{pin.number}'
                net = item.part.nets.get(pin.number)
                if net is None:
                    self._no_connect(px, py, key)
                    continue
                direction = _outward(pin)
                dx, dy = _VECTORS[direction]
                ex, ey = px + dx * STUB, py + dy * STUB
                self._wire(px, py, ex, ey, key)
                if net in POWER_NETS:
                    self._power(net, ex, ey, direction, key)
                else:
                    self._label(net, ex, ey, direction, key)

        used_ids = sorted({part.lib_id for part in self.circuit.parts} | {f'power:{net}' for net in self._power_nets()})
        return [
            'kicad_sch',
            ['version', SCHEMATIC_VERSION],
            ['generator', QStr('a320-cockpit')],
            ['generator_version', QStr('9.0')],
            ['uuid', self.root],
            ['paper', QStr(paper)],
            [
                'title_block',
                ['title', QStr(self.circuit.title)],
                ['comment', '1', QStr(f'Generated by `{self.circuit.generator}`: do not edit by hand')],
            ],
            ['lib_symbols', *[self.libraries[lib_id].embedded() for lib_id in used_ids]],
            *self.items,
            ['sheet_instances', ['path', QStr('/'), ['page', QStr('1')]]],
            ['embedded_fonts', 'no'],
        ]

    def _power_nets(self) -> set[str]:
        return {net for part in self.circuit.parts for net in part.nets.values() if net in POWER_NETS}


def write_schematic(circuit: Circuit, path: Path, libraries: Libraries | None = None) -> None:
    """Write `circuit` as a single-sheet KiCad schematic."""
    tree = _Writer(circuit, libraries or Libraries()).build()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(tree) + '\n')
