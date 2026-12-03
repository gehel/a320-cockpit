"""Draw the overhead's lanes, list their controls and lay their Korrys' legends out: `python -m panel.overhead`."""

from panel.commons.controls import markdown
from panel.commons.legends import legends, sheet
from panel.overhead.lanes import CONTROLS, LEGENDS, OVERHEAD, OVERVIEW

OVERHEAD.write(OVERVIEW)
CONTROLS.write_text(markdown(OVERHEAD.stacks))
LEGENDS.write_text(sheet(legends(OVERHEAD.stacks)))
