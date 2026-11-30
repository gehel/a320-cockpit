"""Generate the controller board: `python -m panel.commons.controller`.

Writes the schematic, the board and the pin map to pcb/.
"""

from panel.commons.controller import PCB_DIR, PROJECT, board, circuit, pin_map
from panel.commons.kicad.board import write_board
from panel.commons.kicad.project import write_project
from panel.commons.kicad.schematic import root_uuid, write_schematic

controller = circuit()
write_schematic(controller, PCB_DIR / f'{PROJECT}.kicad_sch')
board_file = PCB_DIR / f'{PROJECT}.kicad_pcb'
write_board(controller, board(controller), board_file, routing=board_file)
(PCB_DIR / 'pin-map.md').write_text(pin_map())
write_project(PCB_DIR, PROJECT, root_uuid(PROJECT))
print(f'Wrote {PCB_DIR}')
