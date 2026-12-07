"""Write a KiCad schematic from parts and the nets on their pins.

Pins are connected by name, not by drawn wires: each connected pin gets a short
wire stub ending in a net label, or in a power symbol for power nets. Pins
without a net get a no-connect flag. Parts are laid out in titled sections.

A part attached to another's pin, such as a switch contact's pull-up, is drawn
off that pin instead, wired to it: a wire out to a joint, the part standing up
or down from it, and a power symbol or a label at its far end. The joint carries
the net's label, which names the net as the board does, and joins it to the
other parts on it.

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
from panel.commons.kicad.version import LICENSE, VERSION

POWER_NETS = ('+5V', '+5VL', '+12V', 'GND')
SCHEMATIC_VERSION = '20260306'  # KiCad 10

GRID = 2.54
STUB = 2.54
FONT = 1.27
CHAR_WIDTH = 1.1  # approximate width of a label character, in mm
MARGIN = 25.4
GAP = 7.62
ATTACH_REACH = 11.43  # from a pin out to the joint of the part attached to it: clear of its neighbours' power symbols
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
    # A pin of another part, (reference, pin number), to draw this one off and wire it to: a two-pin part, one pin
    # on that pin's net, such as a pull-up on a switch's contact
    attached: tuple[str, str] | None = None
    # The part's own datasheet, when its symbol is a generic one
    datasheet: str | None = None
    # Texts to print on the board with the footprint, on its silkscreen: (text, x, y) in footprint coordinates
    marks: tuple[tuple[str, float, float], ...] = ()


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
        parts = {part.ref: part for part in self.parts}
        for part in self.parts:
            if part.attached is None:
                continue
            ref, pin = part.attached
            host = parts.get(ref)
            if host is None or host.attached is not None or pin not in host.nets:
                raise ValueError(f'{part.ref} is attached to {ref} pin {pin}: no such connected pin on a placed part')
            if len(part.nets) != 2 or host.nets[pin] not in part.nets.values():
                raise ValueError(f'{part.ref} is attached to {ref} pin {pin}: it has two pins, one on its net')


def symbol_uuid(project: str, ref: str) -> str:
    """UUID of a part's symbol: the board's footprints link to it."""
    return str(uuid.uuid5(_UUID_NAMESPACE, f'{project}/symbol/{ref}'))


def root_uuid(project: str) -> str:
    """UUID of the root sheet of a generated project."""
    return str(uuid.uuid5(_UUID_NAMESPACE, f'{project}/root'))


def _fmt(value: float) -> str:
    text = f'{value:.4f}'.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


def _property(name: str, value: str, x: float, y: float, hidden: bool, effects: Node) -> Node:
    """A symbol's field, as KiCad 10 writes it."""
    node: list[Node] = ['property', QStr(name), QStr(value), ['at', _fmt(x), _fmt(y), '0']]
    if hidden:
        node.append(['hide', 'yes'])
    return [*node, ['show_name', 'no'], ['do_not_autoplace', 'no'], effects]


def _snap(value: float) -> float:
    return math.ceil(value / GRID - 1e-9) * GRID


def _outward(pin: Pin) -> int:
    return (pin.angle + 180) % 360


def _reach(net: str | None) -> float:
    """How far out from its pin a pin's stub and its label or power symbol go."""
    return 1.27 if net is None else STUB + (6.0 if net in POWER_NETS else len(net) * CHAR_WIDTH + 1.27)


@dataclass
class _Attachment:
    """A part drawn off its host's pin: where its joint is, which way it stands, and its pins."""

    part: Part
    symbol: LibSymbol
    pin: Pin  # the host's
    outward: int  # the host pin's direction: 0 (right) or 180 (left)
    side: int  # the direction the part stands in from the joint: 90 (up) or 270 (down)
    reach: float  # from the host's pin out to the joint, where the net's label goes
    near: Pin  # the part's pin on the host pin's net
    far: Pin

    @property
    def angle(self) -> int:
        """The part's rotation: 0, or 180 to turn its near pin toward the joint."""
        toward = 1 if self.side == 90 else -1  # from the part to the joint, in schematic y: down when it stands up
        return 0 if -self.near.y * toward > 0 else 180

    @property
    def extent(self) -> float:
        """How far out from the host's pin the joint, its label and the part reach."""
        return self.reach + len(self.part.nets[self.near.number]) * CHAR_WIDTH + 1.27

    def points(self, x: float, y: float) -> dict[str, tuple[float, float]]:
        """Its host at (x, y): the host's pin, the joint, the part's origin, its pins and the end of its far stub."""
        px, py = x + self.pin.x, y - self.pin.y
        jx = px + _VECTORS[self.outward][0] * self.reach
        dy = _VECTORS[self.side][1]
        sign = 1 if self.angle == 0 else -1
        near_y = py + dy * STUB
        origin_y = near_y - sign * -self.near.y
        far_y = origin_y + sign * -self.far.y
        return {
            'pin': (px, py),
            'joint': (jx, py),
            'origin': (jx, origin_y),
            'near': (jx, near_y),
            'far': (jx, far_y),
            'end': (jx, far_y + dy * STUB),
        }


@dataclass
class _Placed:
    part: Part
    symbol: LibSymbol
    box: Box  # extents relative to the symbol origin, schematic coordinates
    attachments: list[_Attachment] = field(default_factory=list)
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

    def _extents(self, part: Part, symbol: LibSymbol, attachments: list[_Attachment]) -> Box:
        lib = symbol.box
        box = Box(lib.min_x, -lib.max_y, lib.max_x, -lib.min_y)
        attached = {attachment.pin.number: attachment for attachment in attachments}
        for pin in symbol.pins:
            dx, dy = _VECTORS[_outward(pin)]
            px, py = pin.x, -pin.y
            if pin.number in attached:
                attachment = attached[pin.number]
                points = attachment.points(0, 0)
                (jx, _), (_, ey) = points['joint'], points['end']
                fx = px + dx * attachment.extent
                end = ey + _VECTORS[attachment.side][1] * (
                    6.0 if attachment.part.nets[attachment.far.number] in POWER_NETS else 1.27
                )
                # The wire and the label out along the pin, and the part standing from the joint, its texts beside it
                box = box.union(Box(min(px, fx) - 1.27, py - 1.27, max(px, fx) + 1.27, py + 1.27))
                text = jx + dx * (2.54 + 1.27 * max(len(attachment.part.ref), len(attachment.part.value)))
                box = box.union(Box(min(jx, text) - 1.27, min(py, end), max(jx, text) + 1.27, max(py, end)))
                continue
            net = part.nets.get(pin.number)
            reach = _reach(net)
            fx, fy = px + dx * reach, py + dy * reach
            box = box.union(Box(min(px, fx) - 1.27, min(py, fy) - 1.27, max(px, fx) + 1.27, max(py, fy) + 1.27))
        # Room for the reference above and the value below
        return Box(box.min_x, box.min_y - 3.81, box.max_x, box.max_y + 3.81)

    def _attachments(self, part: Part, symbol: LibSymbol, attached: list[Part]) -> list[_Attachment]:
        """Where the parts attached to `part`'s pins go: out along each pin, standing up or down where they fit.

        A part stands clear of the host's other pins on its side, their stubs and labels: if one is in the way,
        its joint goes past them. Of the parts on one side, the top one stands up, the bottom one down, and those
        between up, each past the ones above.
        """
        pins = {pin.number: pin for pin in symbol.pins}
        by_side: dict[int, list[tuple[Pin, Part]]] = defaultdict(list)
        for other in attached:
            assert other.attached
            pin = pins[other.attached[1]]
            outward = _outward(pin)
            if outward not in (0, 180):
                raise ValueError(f'{other.ref} is attached to {part.ref} pin {pin.number}, which points up or down')
            by_side[outward].append((pin, other))
        placed: list[_Attachment] = []
        for outward, group in by_side.items():
            group.sort(key=lambda item: -item[0].y)  # top first, in schematic y
            done: dict[str, _Attachment] = {}
            for index, (pin, other) in enumerate(group):
                symbol_other = self.libraries[other.lib_id]
                net = part.nets[pin.number]
                near = next(p for p in symbol_other.pins if other.nets.get(p.number) == net)
                far = next(p for p in symbol_other.pins if p is not near)
                if near.x or far.x:
                    raise ValueError(
                        f'{other.ref} ({other.lib_id}): an attached part stands upright, its pins above each other'
                    )
                # Alone, it stands where it fits best; else the bottom one stands down, the others up
                last = index == len(group) - 1
                sides = [90, 270] if len(group) == 1 else [270] if last else [90]
                options = []
                for side in sides:
                    reach = ATTACH_REACH
                    span = STUB + abs(near.y - far.y) + STUB + 6.0
                    for other_pin in symbol.pins:
                        if other_pin is pin or _outward(other_pin) != outward:
                            continue
                        offset = (other_pin.y - pin.y) if side == 90 else (pin.y - other_pin.y)
                        if not 0 < offset <= span:
                            continue
                        if other_pin.number in done:
                            extent = done[other_pin.number].extent
                        else:
                            extent = _reach(part.nets.get(other_pin.number))
                        reach = max(reach, math.ceil((extent + GRID) / 1.27 - 1e-9) * 1.27)
                    options.append((reach, side))
                reach, side = min(options, key=lambda option: option[0])
                attachment = _Attachment(other, symbol_other, pin, outward, side, reach, near, far)
                done[pin.number] = attachment
                placed.append(attachment)
        return placed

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
            return _property(name, value, px, py, hidden, ['effects', ['font', ['size', '1.27', '1.27']]])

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

    def _beside(self, attachment: _Attachment, x: float, y: float) -> list[Node]:
        """An attached part's properties: its reference and value beside it, away from its host."""
        dx = _VECTORS[attachment.outward][0]
        # KiCad mirrors the justification of a turned symbol's texts
        away = 'left' if dx > 0 else 'right'
        justify: Node = ['justify', away if attachment.angle == 0 else {'left': 'right', 'right': 'left'}[away]]

        def prop(name: str, value: str, px: float, py: float, hidden: bool) -> Node:
            effects: list[Node] = ['effects', ['font', ['size', '1.27', '1.27']]]
            if not hidden:
                effects.append(justify)
            return _property(name, value, px, py, hidden, effects)

        part, symbol = attachment.part, attachment.symbol
        tx = x + dx * 2.54
        props = [
            prop('Reference', part.ref, tx, y - 0.635, hidden=False),
            prop('Value', part.value, tx, y + 1.905, hidden=False),
            prop('Footprint', part.footprint, x, y, hidden=True),
            prop('Datasheet', part.datasheet or symbol.property('Datasheet'), x, y, hidden=True),
            prop('Description', symbol.property('Description'), x, y, hidden=True),
        ]
        return props + [prop(name, value, x, y, hidden=True) for name, value in part.fields.items()]

    def _symbol(
        self,
        part: Part,
        symbol: LibSymbol,
        x: float,
        y: float,
        angle: int,
        box: Box,
        key: str,
        properties: list[Node] | None = None,
    ) -> Node:
        node: list[Node] = [
            'symbol',
            ['lib_id', QStr(part.lib_id)],
            ['at', _fmt(x), _fmt(y), str(angle)],
            ['unit', '1'],
            ['body_style', '1'],
            ['exclude_from_sim', 'no'],
            ['in_bom', symbol.flag('in_bom')],
            ['on_board', symbol.flag('on_board')],
            ['in_pos_files', symbol.flag('in_pos_files')],
            ['dnp', 'no'],
            ['uuid', self._uuid(key)],
            *(properties if properties is not None else self._properties(part, symbol, x, y, box)),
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
        attached: dict[str, list[Part]] = defaultdict(list)
        for part in self.circuit.parts:
            if part.attached:
                attached[part.attached[0]].append(part)
        placed = []
        for part in self.circuit.parts:
            if part.attached:
                continue
            symbol = self.libraries[part.lib_id]
            attachments = self._attachments(part, symbol, attached[part.ref])
            placed.append(_Placed(part, symbol, self._extents(part, symbol, attachments), attachments))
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
            by_pin = {attachment.pin.number: attachment for attachment in item.attachments}
            for pin in item.symbol.pins:
                px, py = item.x + pin.x, item.y - pin.y
                key = f'{item.part.ref}/{pin.number}'
                net = item.part.nets.get(pin.number)
                if pin.number in by_pin:
                    self._attach(by_pin[pin.number], item.x, item.y, key)
                    continue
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
            ['generator_version', QStr('10.0')],
            ['uuid', self.root],
            ['paper', QStr(paper)],
            [
                'title_block',
                ['title', QStr(self.circuit.title)],
                ['rev', QStr(VERSION)],
                ['comment', '1', QStr(f'Generated by `{self.circuit.generator}`: do not edit by hand')],
                ['comment', '2', QStr(f'License: {LICENSE}')],
            ],
            ['lib_symbols', *[self.libraries[lib_id].embedded() for lib_id in used_ids]],
            *self.items,
            ['sheet_instances', ['path', QStr('/'), ['page', QStr('1')]]],
        ]

    def _attach(self, attachment: _Attachment, x: float, y: float, key: str) -> None:
        """Draw a part off its host's pin, its host at (x, y): wired out to the joint, then standing from it."""
        points = attachment.points(x, y)
        part = attachment.part
        (px, py), (jx, jy) = points['pin'], points['joint']
        self._wire(px, py, jx, jy, key)
        self._label(part.nets[attachment.near.number], jx, jy, attachment.outward, key)
        self._wire(jx, jy, *points['near'], f'{part.ref}/{attachment.near.number}')
        ox, oy = points['origin']
        self.items.append(
            self._symbol(
                part,
                attachment.symbol,
                ox,
                oy,
                attachment.angle,
                Box(0, 0, 0, 0),
                key=f'symbol/{part.ref}',
                properties=self._beside(attachment, ox, oy),
            )
        )
        far_key = f'{part.ref}/{attachment.far.number}'
        self._wire(*points['far'], *points['end'], far_key)
        net = part.nets[attachment.far.number]
        if net in POWER_NETS:
            self._power(net, *points['end'], attachment.side, far_key)
        else:
            self._label(net, *points['end'], attachment.side, far_key)

    def _power_nets(self) -> set[str]:
        return {net for part in self.circuit.parts for net in part.nets.values() if net in POWER_NETS}


def write_schematic(circuit: Circuit, path: Path, libraries: Libraries | None = None) -> None:
    """Write `circuit` as a single-sheet KiCad schematic."""
    tree = _Writer(circuit, libraries or Libraries()).build()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(tree) + '\n')
