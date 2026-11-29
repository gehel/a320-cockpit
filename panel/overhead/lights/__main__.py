"""Generate the overhead lights panel: `python -m panel.overhead.lights`."""

from pathlib import Path

from panel.commons import write_scad
from panel.overhead.lights import components, kicad_schematic, panel_x, panel_y

target = Path(__file__).resolve().parent / 'target'
write_scad(target / 'out.scad', components, panel_x, panel_y)
kicad_schematic(target / 'out.kicad_sch', components)
print(f'Wrote {target}')
