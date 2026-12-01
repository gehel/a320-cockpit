"""Rebuild the connectivity of a generated schematic from its geometry.

An independent check of the writer: pins are found from the embedded symbol
definitions, joined through wires, and named by the labels and power symbols
at the wire ends, as KiCad would.
"""

from __future__ import annotations

import math
from pathlib import Path

from panel.commons.kicad.sexpr import child, children, number, parse, text
from panel.commons.kicad.symbols import LibSymbol

Point = tuple[float, float]


def _point(x: float, y: float) -> Point:
    return round(x, 3), round(y, 3)


class _Groups:
    def __init__(self) -> None:
        self.parent: dict[Point, Point] = {}

    def find(self, p: Point) -> Point:
        self.parent.setdefault(p, p)
        while self.parent[p] != p:
            self.parent[p] = self.parent[self.parent[p]]
            p = self.parent[p]
        return p

    def union(self, a: Point, b: Point) -> None:
        self.parent[self.find(a)] = self.find(b)


def read_nets(path: Path) -> tuple[dict[str, set[tuple[str, str]]], set[tuple[str, str]]]:
    """The pins on each named net, and the pins flagged as not connected."""
    tree = parse(path.read_text())
    lib_symbols = child(tree, 'lib_symbols')
    assert lib_symbols is not None
    definitions = {text(sym[1]): LibSymbol(text(sym[1]), sym) for sym in children(lib_symbols, 'symbol')}

    groups = _Groups()
    for wire in children(tree, 'wire'):
        pts = child(wire, 'pts')
        assert pts is not None
        (x1, y1), (x2, y2) = [(number(xy[1]), number(xy[2])) for xy in children(pts, 'xy')]
        groups.union(_point(x1, y1), _point(x2, y2))

    names: dict[Point, str] = {}
    for label in children(tree, 'label'):
        at = child(label, 'at')
        assert at is not None
        names[_point(number(at[1]), number(at[2]))] = text(label[1])

    pins: list[tuple[Point, str, str]] = []
    no_connects = set()
    for flag in children(tree, 'no_connect'):
        at = child(flag, 'at')
        assert at is not None
        no_connects.add(_point(number(at[1]), number(at[2])))
    for symbol in children(tree, 'symbol'):
        lib_id, at = child(symbol, 'lib_id'), child(symbol, 'at')
        assert lib_id is not None and at is not None
        definition = definitions[text(lib_id[1])]
        ref = next(text(p[2]) for p in children(symbol, 'property') if p[1] == 'Reference')
        x, y = number(at[1]), number(at[2])
        if ref.startswith('#PWR'):
            names[_point(x, y)] = definition.property('Value')
            continue
        # The symbol turned counterclockwise by its angle, in library coordinates (y up)
        angle = math.radians(number(at[3]) if len(at) > 3 else 0)
        cos, sin = round(math.cos(angle)), round(math.sin(angle))
        pins += [
            (_point(x + pin.x * cos - pin.y * sin, y - (pin.x * sin + pin.y * cos)), ref, pin.number)
            for pin in definition.pins
        ]

    nets: dict[str, set[tuple[str, str]]] = {}
    flagged: set[tuple[str, str]] = set()
    by_group = {groups.find(p): name for p, name in names.items()}
    for point, ref, pin_number in pins:
        if point in no_connects:
            flagged.add((ref, pin_number))
            continue
        name = by_group.get(groups.find(point))
        assert name is not None, f'{ref} pin {pin_number} is neither connected nor flagged'
        nets.setdefault(name, set()).add((ref, pin_number))
    return nets, flagged
