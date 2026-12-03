"""Draw the overhead's lanes, their built and planned panels, and list their controls: `python -m panel.overhead`."""

from panel.commons.controls import markdown
from panel.overhead.lanes import CONTROLS, OVERHEAD, OVERVIEW

OVERHEAD.write(OVERVIEW)
CONTROLS.write_text(markdown(OVERHEAD.stacks))
