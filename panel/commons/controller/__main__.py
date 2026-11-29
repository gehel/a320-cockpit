"""Generate the controller board: `python -m panel.commons.controller`.

Writes the schematic and the pin map to pcb/.
"""

from panel.commons.controller import PCB_DIR, PROJECT, circuit, pin_map
from panel.commons.kicad.project import write_project
from panel.commons.kicad.schematic import root_uuid, write_schematic

write_schematic(circuit(), PCB_DIR / f'{PROJECT}.kicad_sch')
(PCB_DIR / 'pin-map.md').write_text(pin_map())
write_project(PCB_DIR, PROJECT, root_uuid(PROJECT))
print(f'Wrote {PCB_DIR}')
