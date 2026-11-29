"""Generate the overhead lights panel: `python -m panel.overhead.lights`.

Writes the faceplate to target/out.scad, and the board schematic and its
MobiFlight I/O map to pcb/.
"""

from pathlib import Path

from panel.commons import write_scad
from panel.commons.electronics import io_map
from panel.commons.kicad.project import write_project
from panel.commons.kicad.schematic import root_uuid, write_schematic
from panel.overhead.lights import PCB_DIR, PROJECT, circuit, components, panel_x, panel_y

target = Path(__file__).resolve().parent / 'target'
write_scad(target / 'out.scad', components, panel_x, panel_y)

board = circuit()
write_schematic(board, PCB_DIR / f'{PROJECT}.kicad_sch')
(PCB_DIR / 'io-map.md').write_text(io_map(board))
write_project(PCB_DIR, PROJECT, root_uuid(PROJECT))
print(f'Wrote {target} and {PCB_DIR}')
