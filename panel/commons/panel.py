"""A panel: its faceplate, the electronics of its board, and the files generated from them."""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from panel.commons import Component, RailHole, ScrewHole, scad
from panel.commons.electronics import Backlight, PanelCircuit, io_map, panel_circuit
from panel.commons.geometry import Box, Point
from panel.commons.kicad.board import Board, write_board
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.project import write_project
from panel.commons.kicad.schematic import root_uuid, write_schematic
from panel.commons.layout import RAIL_STRIP, Layout, columns, front_span, lay_out

PIECE_NAMES = {2: ('left', 'right'), 3: ('left', 'center', 'right')}


@dataclass
class Panel:
    """A panel description. Its package defines one as `PANEL`, and its `__main__` calls `generate()`."""

    project: str  # KiCad project name
    title: str
    module: str  # the panel's package, e.g. 'panel.overhead.lights'
    width: int  # the panel as drawn, in mm: the faceplate adds a strip over the rail each side
    height: int
    components: list[Component]
    backlight: Backlight | None = None
    carries: Point | None = (
        None  # the holes of a board fixed behind this one's, apart across and down: the controller's
    )
    directory: Path = field(init=False)
    _layout: Layout | None = field(init=False, default=None, repr=False)

    def __post_init__(self) -> None:
        module = importlib.import_module(self.module)
        assert module.__file__
        self.directory = Path(module.__file__).resolve().parent

    @property
    def plate(self) -> Box:
        """The faceplate: the panel as drawn, and a strip down each side over the rail it is screwed to."""
        return Box(-RAIL_STRIP, 0, self.width + RAIL_STRIP, self.height)

    @property
    def faceplate(self) -> Path:
        """The whole faceplate, to preview it."""
        return self.directory / f'{self.project}.scad'

    @property
    def pieces(self) -> list[Path]:
        """The faceplate's pieces, left to right, each fitting the printer's bed."""
        count = len(self.layout().cuts) + 1
        if count == 1:
            return [self.directory / 'print' / f'{self.project}.scad']
        names = PIECE_NAMES.get(count, [str(n) for n in range(1, count + 1)])
        return [self.directory / 'print' / f'{self.project}-{name}.scad' for name in names]

    @property
    def pcb_dir(self) -> Path:
        return self.directory / 'pcb'

    @property
    def schematic(self) -> Path:
        return self.pcb_dir / f'{self.project}.kicad_sch'

    @property
    def board(self) -> Path:
        return self.pcb_dir / f'{self.project}.kicad_pcb'

    @property
    def io_map(self) -> Path:
        return self.pcb_dir / 'io-map.md'

    def build(self, leds: Sequence[Point] = (), screws: Sequence[Point] = ()) -> PanelCircuit:
        """The panel's circuit, with these backlight LEDs and mounting holes."""
        return panel_circuit(
            self.project, self.title, self.components, self.backlight, f'python -m {self.module}', leds, screws
        )

    def layout(self) -> Layout:
        if self._layout is None:
            self._layout = lay_out(
                self.plate, self.components, board_columns(self.width), self.build, self.backlight, carried=self.carries
            )
        return self._layout

    def circuit(self) -> PanelCircuit:
        """The circuit of the board as laid out: its backlight and mounting holes fit the board."""
        return self.layout().circuit

    def board_layout(self) -> Board:
        layout = self.layout()
        return Board(layout.placements(), layout.outline(), layout.texts())

    def faceplate_components(self) -> list[Component]:
        """The panel's components, the holes of the screws holding the board, and those into the rails."""
        layout = self.layout()
        screws = [ScrewHole(f'SCREW {n}', x, y) for n, (x, y) in enumerate(layout.screws, 1)]
        rails = [RailHole(f'RAIL {n}', x, y) for n, (x, y) in enumerate(layout.rails, 1)]
        return [*self.components, *screws, *rails]

    def faceplate_files(self) -> dict[Path, str]:
        """The OpenSCAD source of the whole faceplate, then of each of its pieces."""
        components = self.faceplate_components()
        files = {self.faceplate: scad(self.faceplate, components, self.plate)}
        for path, region in zip(self.pieces, self.layout().pieces(), strict=True):
            files[path] = scad(path, components, self.plate, region if len(self.pieces) > 1 else None)
        return files

    def generate(self) -> None:
        """Write the faceplate and its pieces, the board, its schematic, its MobiFlight I/O map and the project."""
        for path, source in self.faceplate_files().items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)
        circuit = self.circuit()
        write_schematic(circuit, self.schematic)
        write_board(circuit, self.board_layout(), self.board, routing=self.board)
        self.io_map.write_text(io_map(circuit))
        write_project(self.pcb_dir, self.project, root_uuid(self.project))


@cache
def board_columns(width: int) -> tuple[float, float]:
    """The x range of the boards of the panels `width` mm wide: as wide as the widest of them needs, between the rails.

    The panels of a lane are all as wide, on the same rails, so their boards are too: the center lane's, or a side
    lane's.
    """
    panels = [panel for panel in all_panels() if panel.width == width]
    footprints = Footprints()
    spans = [front_span([part for part in panel.build().parts if part.position], footprints) for panel in panels]
    return columns(spans, panels[0].plate)


def all_panels() -> list[Panel]:
    """Every panel of the repository: the `PANEL` of each package under `panel`."""
    import panel

    panels = []
    for info in pkgutil.walk_packages(panel.__path__, 'panel.'):
        if info.ispkg:
            found = getattr(importlib.import_module(info.name), 'PANEL', None)
            if isinstance(found, Panel):
                panels.append(found)
    return panels
