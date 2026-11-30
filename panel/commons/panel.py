"""A panel: its faceplate, the electronics of its board, and the files generated from them."""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

from panel.commons import Component, write_scad
from panel.commons.electronics import Backlight, PanelCircuit, io_map, panel_circuit
from panel.commons.geometry import Box
from panel.commons.kicad.project import write_project
from panel.commons.kicad.schematic import root_uuid, write_schematic
from panel.commons.layout import faceplate_cuts

PIECE_NAMES = {2: ('left', 'right'), 3: ('left', 'center', 'right')}


@dataclass
class Panel:
    """A panel description. Its package defines one as `PANEL`, and its `__main__` calls `generate()`."""

    project: str  # KiCad project name
    title: str
    module: str  # the panel's package, e.g. 'panel.overhead.lights'
    width: int  # faceplate size, in mm
    height: int
    components: list[Component]
    backlight: Backlight | None = None
    directory: Path = field(init=False)

    def __post_init__(self) -> None:
        module = importlib.import_module(self.module)
        assert module.__file__
        self.directory = Path(module.__file__).resolve().parent

    @property
    def faceplate(self) -> Path:
        """The whole faceplate, to preview it."""
        return self.directory / f'{self.project}.scad'

    def cuts(self) -> list[float]:
        """Where the faceplate is cut, left to right, for its pieces to fit the printer's bed."""
        keepouts = [box for component in self.components for box in component.keepouts()]
        return faceplate_cuts(self.width, self.height, keepouts)

    def piece_regions(self) -> list[Box]:
        """The faceplate pieces, left to right, each a little larger than the plate on its outer sides."""
        edges = [-1.0, *self.cuts(), self.width + 1]
        return [Box(left, -1, right, self.height + 1) for left, right in pairwise(edges)]

    @property
    def pieces(self) -> list[Path]:
        """The faceplate's pieces, left to right, each fitting the printer's bed."""
        count = len(self.cuts()) + 1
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
    def io_map(self) -> Path:
        return self.pcb_dir / 'io-map.md'

    def circuit(self) -> PanelCircuit:
        return panel_circuit(self.project, self.title, self.components, self.backlight, f'python -m {self.module}')

    def generate(self) -> None:
        """Write the faceplate and its pieces, the board's schematic, its MobiFlight I/O map and the project."""
        write_scad(self.faceplate, self.components, self.width, self.height)
        pieces = self.pieces
        for path, region in zip(pieces, self.piece_regions(), strict=True):
            write_scad(path, self.components, self.width, self.height, region if len(pieces) > 1 else None)
        board = self.circuit()
        write_schematic(board, self.schematic)
        self.io_map.write_text(io_map(board))
        write_project(self.pcb_dir, self.project, root_uuid(self.project))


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
