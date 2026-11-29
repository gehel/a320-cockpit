"""Symbol libraries: load `.kicad_sym` files and expose pins and extents of each symbol."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from panel.commons.kicad.sexpr import Node, QStr, child, children, head, number, parse, text

KICAD_LIB = Path(__file__).resolve().parents[1] / 'kicad-lib'


@dataclass(frozen=True)
class Pin:
    number: str
    name: str
    electrical_type: str
    x: float  # connection point, library coordinates (y up)
    y: float
    angle: int  # direction from the connection point to the symbol body
    length: float


@dataclass(frozen=True)
class Box:
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def union(self, other: Box) -> Box:
        return Box(
            min(self.min_x, other.min_x),
            min(self.min_y, other.min_y),
            max(self.max_x, other.max_x),
            max(self.max_y, other.max_y),
        )


_UNIT = re.compile(r'^(.*)_(\d+)_(\d+)$')
_DIRECTIONS = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}


class LibSymbol:
    """A flattened symbol definition, named by its library id (`Device:R`)."""

    def __init__(self, lib_id: str, tree: list[Node]):
        self.lib_id = lib_id
        self.tree = tree

    @property
    def name(self) -> str:
        return self.lib_id.split(':', 1)[1]

    @property
    def is_power(self) -> bool:
        return child(self.tree, 'power') is not None

    def property(self, name: str) -> str:
        for prop in children(self.tree, 'property'):
            if prop[1] == name:
                return str(prop[2])
        return ''

    def _unit_bodies(self) -> list[list[Node]]:
        """Sub-symbols drawn for unit 1, body style 1 (unit 0 is shared by all units)."""
        bodies = []
        for sub in children(self.tree, 'symbol'):
            match = _UNIT.match(str(sub[1]))
            if match and match.group(2) in ('0', '1') and match.group(3) in ('0', '1'):
                bodies.append(sub)
        return bodies

    @cached_property
    def pins(self) -> list[Pin]:
        pins = []
        for body in self._unit_bodies():
            for pin in children(body, 'pin'):
                at = child(pin, 'at')
                length = child(pin, 'length')
                name = child(pin, 'name')
                pin_number = child(pin, 'number')
                assert at and length and name and pin_number, pin
                pins.append(
                    Pin(
                        number=text(pin_number[1]),
                        name=text(name[1]),
                        electrical_type=text(pin[1]),
                        x=number(at[1]),
                        y=number(at[2]),
                        angle=int(number(at[3])) % 360,
                        length=number(length[1]),
                    )
                )
        return pins

    def pin(self, number: str) -> Pin:
        for pin in self.pins:
            if pin.number == number:
                return pin
        raise KeyError(f'{self.lib_id} has no pin {number}')

    @cached_property
    def box(self) -> Box:
        """Extents of the body and pins, in library coordinates."""
        points: list[tuple[float, float]] = []
        for pin in self.pins:
            dx, dy = _DIRECTIONS[pin.angle]
            points += [(pin.x, pin.y), (pin.x + dx * pin.length, pin.y + dy * pin.length)]
        for body in self._unit_bodies():
            for shape in body:
                kind = head(shape)
                if not isinstance(shape, list) or kind is None:
                    continue
                if kind == 'circle':
                    center, radius = child(shape, 'center'), child(shape, 'radius')
                    assert center and radius
                    cx, cy, r = number(center[1]), number(center[2]), number(radius[1])
                    points += [(cx - r, cy - r), (cx + r, cy + r)]
                elif kind in ('rectangle', 'arc'):
                    for key in ('start', 'mid', 'end'):
                        point = child(shape, key)
                        if point:
                            points.append((number(point[1]), number(point[2])))
                elif kind in ('polyline', 'bezier'):
                    pts = child(shape, 'pts')
                    assert pts
                    points += [(number(xy[1]), number(xy[2])) for xy in children(pts, 'xy')]
        if not points:
            return Box(0, 0, 0, 0)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return Box(min(xs), min(ys), max(xs), max(ys))

    def embedded(self) -> list[Node]:
        """The definition as stored in a schematic's lib_symbols."""
        tree = copy.deepcopy(self.tree)
        tree[1] = QStr(self.lib_id)
        return tree


def flatten(name: str, symbols: dict[str, list[Node]]) -> list[Node]:
    """Resolve `extends`: the parent's drawing and pins with the derived symbol's properties."""
    tree = symbols[name]
    extends = child(tree, 'extends')
    if extends is None:
        return copy.deepcopy(tree)
    parent = flatten(str(extends[1]), symbols)
    parent_name = str(parent[1])
    flat: list[Node] = [parent[0], QStr(name)]
    own_properties = children(tree, 'property')
    for node in parent[2:]:
        kind = head(node)
        if kind == 'property':
            continue
        if kind == 'symbol' and isinstance(node, list):
            node = copy.deepcopy(node)
            node[1] = QStr(name + str(node[1])[len(parent_name) :])
        flat.append(node)
    # Properties go where KiCad puts them: before the unit drawings
    first_unit = next((i for i, n in enumerate(flat) if head(n) == 'symbol'), len(flat))
    flat[first_unit:first_unit] = copy.deepcopy(own_properties)
    return flat


def load_library(path: Path, nickname: str | None = None) -> dict[str, LibSymbol]:
    """Load every symbol of a `.kicad_sym` file, keyed by library id."""
    nickname = nickname or path.stem
    tree = parse(path.read_text())
    raw = {str(sym[1]): sym for sym in children(tree, 'symbol')}
    return {f'{nickname}:{name}': LibSymbol(f'{nickname}:{name}', flatten(name, raw)) for name in raw}


class Libraries:
    """Symbols the generators can place: the vendored stock symbols and the project libraries."""

    def __init__(self, root: Path = KICAD_LIB):
        self._symbols: dict[str, LibSymbol] = {}
        for path in sorted((root / 'stock').glob('*.kicad_sym')):
            self._symbols.update(load_library(path))
        for path in sorted(root.glob('*.kicad_sym')):
            self._symbols.update(load_library(path))

    def __getitem__(self, lib_id: str) -> LibSymbol:
        return self._symbols[lib_id]

    def __contains__(self, lib_id: str) -> bool:
        return lib_id in self._symbols
