"""A panel: its faceplate, the electronics of its board, and the files generated from them."""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from pathlib import Path

from panel.commons import Component, write_scad
from panel.commons.electronics import Backlight, PanelCircuit, io_map, panel_circuit
from panel.commons.kicad.project import write_project
from panel.commons.kicad.schematic import root_uuid, write_schematic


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
        return self.directory / f'{self.project}.scad'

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
        """Write the faceplate, the board's schematic, its MobiFlight I/O map and the KiCad project files."""
        write_scad(self.faceplate, self.components, self.width, self.height)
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
