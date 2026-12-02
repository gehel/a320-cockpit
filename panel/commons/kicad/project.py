"""KiCad project files around a generated schematic."""

from __future__ import annotations

import json
import os
from pathlib import Path

from panel.commons.kicad.symbols import KICAD_LIB

# The libraries every board can use, besides KiCad's own
PROJECT_LIBRARIES = ('a320', 'arduino-library')

# An empty project and board as KiCad saves them (the board upgraded by KiCad 10): KiBot needs their settings
EMPTY_PROJECT = Path(__file__).resolve().parent / 'empty.kicad_pro'
EMPTY_BOARD = Path(__file__).resolve().parent / 'empty.kicad_pcb'


def _table(kind: str, extension: str, directory: Path) -> str:
    rel = Path(os.path.relpath(KICAD_LIB, directory)).as_posix()
    rows = ''.join(
        f'  (lib (name "{name}")(type "KiCad")(uri "${{KIPRJMOD}}/{rel}/{name}{extension}")(options "")(descr ""))\n'
        for name in PROJECT_LIBRARIES
    )
    return f'({kind}\n  (version 7)\n{rows})\n'


def write_project(directory: Path, project: str, root_uuid: str) -> None:
    """Point the project at the generated root sheet and the shared libraries.

    An existing project file keeps its settings; a new project also gets an
    empty board to lay out.
    """
    directory.mkdir(parents=True, exist_ok=True)
    pro = directory / f'{project}.kicad_pro'
    settings = json.loads((pro if pro.exists() else EMPTY_PROJECT).read_text())
    settings['meta']['filename'] = pro.name
    # The root sheet, named after the project, and KiCad 10's list of top-level sheets
    settings['sheets'] = [[root_uuid, project]]
    settings.setdefault('schematic', {})['top_level_sheets'] = [
        {'filename': f'{project}.kicad_sch', 'name': project, 'uuid': root_uuid}
    ]
    pro.write_text(json.dumps(settings, indent=2, sort_keys=True) + '\n')

    (directory / 'sym-lib-table').write_text(_table('sym_lib_table', '.kicad_sym', directory))
    (directory / 'fp-lib-table').write_text(_table('fp_lib_table', '.pretty', directory))

    board = directory / f'{project}.kicad_pcb'
    if not board.exists():
        board.write_text(EMPTY_BOARD.read_text())
