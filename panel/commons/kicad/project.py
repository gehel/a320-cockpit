"""KiCad project files around a generated schematic."""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from panel.commons.kicad.schematic import POWER_NETS
from panel.commons.kicad.symbols import KICAD_LIB
from panel.commons.kicad.version import COMMIT, UNKNOWN_COMMIT

# The libraries every board can use, besides KiCad's own
PROJECT_LIBRARIES = ('a320', 'arduino-library')

# An empty project and board as KiCad saves them (the board upgraded by KiCad 10): KiBot needs their settings
EMPTY_PROJECT = Path(__file__).resolve().parent / 'empty.kicad_pro'
EMPTY_BOARD = Path(__file__).resolve().parent / 'empty.kicad_pcb'

# The power nets' class: KiCad's default 0.2 mm track carries about 0.75 A for a 10 °C rise, a 0.5 mm one 1.5 A,
# the hold current of the controller's fuse. The panels draw a few hundred mA each
POWER_CLASS = {'name': 'Power', 'priority': 0, 'track_width': 0.5, 'via_diameter': 0.8, 'via_drill': 0.4}


def _table(kind: str, extension: str, directory: Path) -> str:
    rel = Path(os.path.relpath(KICAD_LIB, directory)).as_posix()
    rows = ''.join(
        f'  (lib (name "{name}")(type "KiCad")(uri "${{KIPRJMOD}}/{rel}/{name}{extension}")(options "")(descr ""))\n'
        for name in PROJECT_LIBRARIES
    )
    return f'({kind}\n  (version 7)\n{rows})\n'


def _net_settings(settings: dict[str, Any], power: Sequence[str]) -> None:
    """Put the `power` nets, named as on the board, in the power class: the default class, wider."""
    net_settings = settings.setdefault('net_settings', {})
    name = POWER_CLASS['name']
    classes = net_settings.get('classes') or json.loads(EMPTY_PROJECT.read_text())['net_settings']['classes']
    default = next(cls for cls in classes if cls['name'] == 'Default')
    net_settings['classes'] = [*(cls for cls in classes if cls['name'] != name), default | POWER_CLASS]
    patterns = [rule for rule in net_settings.get('netclass_patterns') or [] if rule['netclass'] != name]
    net_settings['netclass_patterns'] = [*patterns, *({'netclass': name, 'pattern': net} for net in power)]


def write_project(directory: Path, project: str, root_uuid: str, power: Sequence[str] = POWER_NETS) -> None:
    """Point the project at the generated root sheet and the shared libraries, class the `power` nets, and stand in
    for the commit the board is built from, which KiBot sets.

    An existing project file keeps its other settings; a new project also gets an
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
    _net_settings(settings, power)
    settings['text_variables'] = {**(settings.get('text_variables') or {}), COMMIT: UNKNOWN_COMMIT}
    pro.write_text(json.dumps(settings, indent=2, sort_keys=True) + '\n')

    (directory / 'sym-lib-table').write_text(_table('sym_lib_table', '.kicad_sym', directory))
    (directory / 'fp-lib-table').write_text(_table('fp_lib_table', '.pretty', directory))

    board = directory / f'{project}.kicad_pcb'
    if not board.exists():
        board.write_text(EMPTY_BOARD.read_text())
