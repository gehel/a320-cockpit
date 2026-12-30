"""Write a KiCad board: the circuit's footprints at given places, their pads on the circuit's nets.

Footprints go on the front, or on the back: flipped top to bottom as KiCad
flips them, onto the back layers. Each footprint links to its schematic symbol by the symbol's
UUID, and every UUID is derived from names, as in the schematic writer, so
regenerating an unchanged board writes an identical file.

Routing is left to the designer, in KiCad. Rewriting a board keeps the
tracks, vias and zones of the file it replaces, and its setup (design rules,
plot settings): placement comes from the generator, routing from KiCad.
"""

from __future__ import annotations

import copy
import math
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from panel.commons.kicad.footprints import Footprint, Footprints
from panel.commons.kicad.project import EMPTY_BOARD
from panel.commons.kicad.schematic import _UUID_NAMESPACE, POWER_NETS, Circuit, Part, _fmt, symbol_uuid
from panel.commons.kicad.sexpr import Node, QStr, child, dumps, head, number, parse, text
from panel.commons.kicad.symbols import Libraries, Pin
from panel.commons.kicad.version import LICENSE, VERSION

_COORDINATES = ('at', 'start', 'end', 'center', 'mid', 'xy')
# The board's corners are rounded: the screws, 5 mm from both edges, stay as far from them
CORNER_RADIUS = 3.0  # mm
# What KiCad adds to a board, kept when the board is rewritten
_ROUTING = ('segment', 'arc', 'via', 'zone')


@dataclass(frozen=True)
class Placement:
    x: float  # board coordinates, in mm, y down
    y: float
    back: bool = False


# KiCad's stroke font, as measured: a character's width and the line pitch, as fractions of the text size
CHAR_WIDTH = 1.0
LINE_PITCH = 1.62


@dataclass(frozen=True)
class Text:
    """Silkscreen text, on the front or the back.

    A block is anchored at the start of its first line, as read on its side:
    on the back, the board is read mirrored, so a block grows to the left of
    its anchor (in board coordinates) and down. Other texts are centered.
    """

    text: str  # lines separated by '\n'
    x: float  # board coordinates, in mm, y down
    y: float
    back: bool = False
    size: float = 1.5
    thickness: float = 0.3
    block: bool = False


def text_extent(lines: Sequence[str], size: float) -> tuple[float, float]:
    """The width and height a block of lines takes, approximately."""
    return max((len(line) for line in lines), default=0) * size * CHAR_WIDTH, len(lines) * size * LINE_PITCH


@dataclass
class Board:
    """A board to write: the placements of the circuit's parts, its outline, and some silkscreen text."""

    placements: dict[str, Placement]
    outline: tuple[float, float, float, float]  # left, top, right, bottom
    texts: list[Text] = field(default_factory=list)
    paper: str = 'A3'


def board_net(net: str) -> str:
    """A schematic net's name on the board: local labels of the root sheet get its path."""
    return net if net in POWER_NETS else f'/{net}'


def unconnected_net(ref: str, pin: Pin, pad: str) -> str:
    """KiCad's name for the net of an unconnected pin: with the pin's name, unless it is just the number."""
    if pin.name in ('', '~', pin.number):
        return f'unconnected-({ref}-Pad{pad})'
    return f'unconnected-({ref}-{pin.name.replace("/", "{slash}")}-Pad{pad})'


def _flip_layer(name: str) -> str:
    if name.startswith('F.'):
        return 'B.' + name[2:]
    if name.startswith('B.'):
        return 'F.' + name[2:]
    return name


def _mirror(node: Node) -> None:
    """Flip a footprint item top to bottom, onto the back layers, as KiCad does."""
    if not isinstance(node, list):
        return
    kind = head(node)
    if kind in _COORDINATES and len(node) >= 3:
        node[2] = _fmt(-number(node[2]))
        if kind == 'at' and len(node) >= 4:
            node[3] = _fmt(-number(node[3]) % 360)
        return
    if kind == 'layer':
        node[1] = QStr(_flip_layer(text(node[1])))
        return
    if kind == 'layers':
        node[1:] = [QStr(_flip_layer(text(layer))) for layer in node[1:]]
        return
    if kind == 'effects':
        justify = child(node, 'justify')
        if justify is None:
            node.append(['justify', 'mirror'])
        elif 'mirror' not in justify:
            justify.append('mirror')
        return
    if kind == 'model':
        return  # KiCad turns the 3D model over with the footprint
    for item in node:
        _mirror(item)


def _offset(node: Node, x: float, y: float) -> None:
    """Move a footprint's zone or point to its place on the board: KiCad keeps them in board coordinates."""
    if not isinstance(node, list):
        return
    if head(node) in ('at', 'xy'):
        node[1:3] = [_fmt(number(node[1]) + x), _fmt(number(node[2]) + y)]
        return
    for item in node:
        _offset(item, x, y)


def _routing(path: Path, nets: set[str]) -> tuple[Node | None, list[Node]]:
    """The setup and the routing of an existing board, on the board's `nets`: none if its net is gone.

    KiCad 10 names a track's net; KiCad 9 numbered it, in a table of the board's nets, and named a zone's twice.
    """
    tree = parse(path.read_text())
    numbered = {text(net[1]): text(net[2]) for net in tree if head(net) == 'net' and len(net) == 3}

    def rename(node: Node) -> None:
        if not isinstance(node, list):
            return
        if head(node) == 'net' and len(node) == 2:
            name = numbered.get(text(node[1]), text(node[1]))
            node[1] = QStr(name if name in nets else '')
        node[:] = [item for item in node if head(item) != 'net_name']
        for item in node:
            rename(item)

    routing = [item for item in tree if head(item) in _ROUTING]
    for item in routing:
        rename(item)
    return child(tree, 'setup'), routing


class _Writer:
    def __init__(
        self, circuit: Circuit, board: Board, footprints: Footprints, libraries: Libraries, routing: Path | None
    ):
        self.circuit = circuit
        self.board = board
        self.footprints = footprints
        self.libraries = libraries
        self.routing = routing
        self.parts = [part for part in circuit.parts if part.footprint and not part.ref.startswith('#')]
        self.nets = self._nets()

    def _uuid(self, key: str) -> QStr:
        return QStr(str(uuid.uuid5(_UUID_NAMESPACE, f'{self.circuit.project}/board/{key}')))

    def _pad_nets(self, part: Part, footprint: Footprint) -> dict[str, str]:
        pins = {pin.number: pin for pin in self.libraries[part.lib_id].pins}
        nets = {}
        for pad in footprint.pads:
            if pad.number in part.nets:
                nets[pad.number] = board_net(part.nets[pad.number])
            elif pad.number in pins:
                nets[pad.number] = unconnected_net(part.ref, pins[pad.number], pad.number)
        return nets

    def _nets(self) -> set[str]:
        names: set[str] = set()
        for part in self.parts:
            names |= set(self._pad_nets(part, self.footprints[part.footprint]).values())
        return names

    def footprint(self, part: Part) -> Node:
        footprint = self.footprints[part.footprint]
        placement = self.board.placements[part.ref]
        pins = {pin.number: pin for pin in self.libraries[part.lib_id].pins}
        pad_nets = self._pad_nets(part, footprint)
        # As KiCad's update from the schematic: the symbol's datasheet, when it has one, its description, and the
        # part's own fields
        symbol = self.libraries[part.lib_id]
        datasheet = part.datasheet or symbol.property('Datasheet')
        fields = {'Datasheet': datasheet} if datasheet not in ('', '~') else {}
        fields |= {'Description': symbol.property('Description'), **part.fields}
        node: list[Node] = [
            'footprint',
            QStr(part.footprint),
            ['layer', QStr('F.Cu')],
            ['uuid', self._uuid(part.ref)],
            ['at', _fmt(placement.x), _fmt(placement.y)],
        ]
        items: list[Node] = []
        for item in copy.deepcopy(footprint.tree[2:]):
            kind = head(item)
            if kind in ('version', 'generator', 'generator_version', 'layer', 'uuid'):
                continue
            if kind == 'property' and isinstance(item, list):
                if item[1] == 'Reference':
                    item[2] = QStr(part.ref)
                elif item[1] == 'Value':
                    item[2] = QStr(part.value)
                elif item[1] in fields:
                    item[2] = QStr(fields[item[1]])
            if kind == 'pad' and isinstance(item, list):
                number = text(item[1])
                if number in pad_nets:
                    name = pad_nets[number]
                    item.append(['net', QStr(name)])
                    if number in pins:
                        if pins[number].name not in ('', '~'):  # KiCad leaves an unnamed pin's out
                            item.append(['pinfunction', QStr(pins[number].name)])
                        item.append(['pintype', QStr(pins[number].electrical_type)])
            items.append(item)
        # A field the footprint lacks is added, hidden, as KiCad adds it
        present = {item[1] for item in items if head(item) == 'property'}
        last = max(i for i, item in enumerate(items) if head(item) == 'property')
        items[last + 1 : last + 1] = [
            [
                'property',
                QStr(name),
                QStr(value),
                ['at', '0', '0', '0'],
                ['unlocked', 'yes'],
                ['layer', QStr('F.Fab')],
                ['hide', 'yes'],
                ['uuid', QStr('')],  # numbered below
                ['effects', ['font', ['size', '1', '1'], ['thickness', '0.15']]],
            ]
            for name, value in fields.items()
            if name not in present
        ]
        # The part's own texts on the silkscreen, after the footprint's graphics
        first_pad = next((i for i, item in enumerate(items) if head(item) == 'pad'), len(items))
        items[first_pad:first_pad] = [
            [
                'fp_text',
                'user',
                QStr(mark),
                ['at', _fmt(x), _fmt(y), '0'],
                ['unlocked', 'yes'],
                ['layer', QStr('F.SilkS')],
                ['uuid', QStr('')],  # numbered below
                ['effects', ['font', ['size', '1', '1'], ['thickness', '0.15']]],
            ]
            for mark, x, y in part.marks
        ]
        # The link to the schematic symbol, after the properties
        last_property = max((i for i, item in enumerate(items) if head(item) == 'property'), default=-1)
        items[last_property + 1 : last_property + 1] = [
            ['path', QStr(f'/{symbol_uuid(self.circuit.project, part.ref)}')],
            ['sheetname', QStr('/')],
            ['sheetfile', QStr(f'{self.circuit.project}.kicad_sch')],
        ]
        node += items
        self._renumber(node, part.ref)
        if placement.back:
            node[2] = ['layer', QStr('B.Cu')]
            for item in node[5:]:
                _mirror(item)
        for item in node[5:]:
            if head(item) in ('zone', 'point'):
                _offset(item, placement.x, placement.y)
        return node

    def _renumber(self, node: list[Node], ref: str) -> None:
        """Give every item of a footprint its own UUID: library footprints repeat theirs."""
        count = 0

        def walk(item: Node) -> None:
            nonlocal count
            if not isinstance(item, list):
                return
            for sub in item:
                if isinstance(sub, list) and head(sub) == 'uuid' and sub is not node[3]:
                    count += 1
                    sub[1] = self._uuid(f'{ref}/{count}')
                else:
                    walk(sub)

        for item in node[4:]:
            walk(item)

    def _outline(self) -> list[Node]:
        """The board's edge: a rectangle with rounded corners, as lines and arcs."""
        left, top, right, bottom = self.board.outline
        r = CORNER_RADIUS
        inset = r * (1 - math.sqrt(0.5))  # an arc's middle, from the corner, along each side
        sides = [
            ((left + r, top), (right - r, top)),
            ((right, top + r), (right, bottom - r)),
            ((right - r, bottom), (left + r, bottom)),
            ((left, bottom - r), (left, top + r)),
        ]
        corners = [
            ((right - r, top), (right - inset, top + inset), (right, top + r)),
            ((right, bottom - r), (right - inset, bottom - inset), (right - r, bottom)),
            ((left + r, bottom), (left + inset, bottom - inset), (left, bottom - r)),
            ((left, top + r), (left + inset, top + inset), (left + r, top)),
        ]
        edge: list[Node] = []
        for (start, end), (arc_start, mid, arc_end) in zip(sides, corners, strict=True):
            edge.append(['gr_line', ['start', *map(_fmt, start)], ['end', *map(_fmt, end)]])
            edge.append(
                ['gr_arc', ['start', *map(_fmt, arc_start)], ['mid', *map(_fmt, mid)], ['end', *map(_fmt, arc_end)]]
            )
        return [
            [
                *item,
                ['stroke', ['width', '0.05'], ['type', 'default']],
                ['layer', QStr('Edge.Cuts')],
                ['uuid', self._uuid(f'outline/{i}')],
            ]
            for i, item in enumerate(edge)
        ]

    def build(self) -> list[Node]:
        template = parse(EMPTY_BOARD.read_text())
        doc: list[Node] = [item for item in template if head(item) not in ('net', 'embedded_fonts', 'paper')]
        doc.insert(4, ['paper', QStr(self.board.paper)])
        title_block: Node = [
            'title_block',
            ['title', QStr(self.circuit.title)],
            ['rev', QStr(VERSION)],
            ['comment', '1', QStr(f'License: {LICENSE}')],
        ]
        doc.insert(5, title_block)
        setup: Node | None = None
        routing: list[Node] = []
        if self.routing and self.routing.exists():
            setup, routing = _routing(self.routing, self.nets)
        if setup:
            doc = [setup if head(item) == 'setup' else item for item in doc]
        doc += [self.footprint(part) for part in self.parts]
        doc += self._outline()
        for i, label in enumerate(self.board.texts):
            size = _fmt(label.size)
            effects: list[Node] = ['effects', ['font', ['size', size, size], ['thickness', _fmt(label.thickness)]]]
            justify = (['left', 'top'] if label.block else []) + (['mirror'] if label.back else [])
            if justify:
                effects.append(['justify', *justify])
            doc.append(
                [
                    'gr_text',
                    QStr(label.text),
                    ['at', _fmt(label.x), _fmt(label.y), '0'],
                    ['layer', QStr('B.SilkS' if label.back else 'F.SilkS')],
                    ['uuid', self._uuid(f'text/{i}')],
                    effects,
                ]
            )
        doc += routing
        doc.append(['embedded_fonts', 'no'])
        return doc


def write_board(
    circuit: Circuit,
    board: Board,
    path: Path,
    footprints: Footprints | None = None,
    libraries: Libraries | None = None,
    routing: Path | None = None,
) -> None:
    """Write `circuit` as a KiCad board, its parts placed as `board` says, keeping the routing of `routing`."""
    tree = _Writer(circuit, board, footprints or Footprints(), libraries or Libraries(), routing).build()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(tree) + '\n')
