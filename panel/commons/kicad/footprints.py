"""Footprint libraries: load `.kicad_mod` files and expose the pads and courtyard of each footprint."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from panel.commons.geometry import Box
from panel.commons.kicad.sexpr import Node, child, children, head, number, parse, text
from panel.commons.kicad.symbols import KICAD_LIB


@dataclass(frozen=True)
class Pad:
    number: str
    x: float  # footprint coordinates, y down
    y: float
    width: float
    height: float
    plated: bool


class Footprint:
    """A library footprint, named by its library id (`LED_THT:LED_D3.0mm`)."""

    def __init__(self, lib_id: str, tree: list[Node]):
        self.lib_id = lib_id
        self.tree = tree

    @cached_property
    def pads(self) -> list[Pad]:
        pads = []
        for pad in children(self.tree, 'pad'):
            at, size = child(pad, 'at'), child(pad, 'size')
            assert at and size, pad
            pads.append(
                Pad(
                    number=text(pad[1]),
                    x=number(at[1]),
                    y=number(at[2]),
                    width=number(size[1]),
                    height=number(size[2]),
                    plated=text(pad[2]) != 'np_thru_hole',
                )
            )
        return pads

    def _shapes(self, layer: str) -> list[Box]:
        """The bounding box of each graphic shape on a layer."""
        boxes = []
        for shape in self.tree:
            kind = head(shape)
            if not isinstance(shape, list) or not kind or not kind.startswith('fp_'):
                continue
            layer_node = child(shape, 'layer')
            if layer_node is None or text(layer_node[1]) != layer:
                continue
            points: list[tuple[float, float]] = []
            if kind == 'fp_circle':
                center, end = child(shape, 'center'), child(shape, 'end')
                assert center and end
                cx, cy = number(center[1]), number(center[2])
                r = ((number(end[1]) - cx) ** 2 + (number(end[2]) - cy) ** 2) ** 0.5
                points += [(cx - r, cy - r), (cx + r, cy + r)]
            elif kind == 'fp_poly':
                pts = child(shape, 'pts')
                assert pts
                points += [(number(xy[1]), number(xy[2])) for xy in children(pts, 'xy')]
            else:
                for key in ('start', 'mid', 'end'):
                    point = child(shape, key)
                    if point:
                        points.append((number(point[1]), number(point[2])))
            if points:  # text has none
                xs, ys = [p[0] for p in points], [p[1] for p in points]
                boxes.append(Box(min(xs), min(ys), max(xs), max(ys)))
        return boxes

    def _extent(self, layer: str) -> Box | None:
        boxes = self._shapes(layer)
        if not boxes:
            return None
        box = boxes[0]
        for other in boxes[1:]:
            box = box.union(other)
        return box

    @cached_property
    def courtyard(self) -> Box:
        """The courtyard, or the fabrication or silkscreen outline when there is none, and always the pads."""
        box = self._extent('F.CrtYd') or self._extent('F.Fab') or self._extent('F.SilkS')
        for pad in self.pads:
            pad_box = Box(pad.x - pad.width / 2, pad.y - pad.height / 2, pad.x + pad.width / 2, pad.y + pad.height / 2)
            box = pad_box if box is None else box.union(pad_box)
        assert box is not None, self.lib_id
        return box

    @cached_property
    def keepout(self) -> Box:
        """The courtyard, with what some footprints draw past it: the Korry's body and slots."""
        box = self.courtyard
        for layer in ('F.SilkS', 'Edge.Cuts'):
            extent = self._extent(layer)
            if extent is not None:
                box = box.union(extent)
        return box

    @cached_property
    def through(self) -> list[Box]:
        """What the footprint takes on the other side of the board: its pads and its board cutouts."""
        pads = [Box.around(pad.x, pad.y, max(pad.width, pad.height) / 2) for pad in self.pads]
        return pads + self._shapes('Edge.Cuts')


class Footprints:
    """The footprints the generators can place: the vendored stock ones and the project libraries."""

    def __init__(self, root: Path = KICAD_LIB):
        self._paths: dict[str, Path] = {}
        for library in sorted((root / 'stock').glob('*.pretty')) + sorted(root.glob('*.pretty')):
            for path in library.glob('*.kicad_mod'):
                self._paths[f'{library.stem}:{path.stem}'] = path
        self._loaded: dict[str, Footprint] = {}

    def __getitem__(self, lib_id: str) -> Footprint:
        if lib_id not in self._loaded:
            self._loaded[lib_id] = Footprint(lib_id, parse(self._paths[lib_id].read_text()))
        return self._loaded[lib_id]

    def __contains__(self, lib_id: str) -> bool:
        return lib_id in self._paths
