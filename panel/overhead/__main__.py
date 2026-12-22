"""Draw the overhead's lanes, list their controls, and update the Printables page's lists: `python -m
panel.overhead`."""

from panel.commons.controls import markdown
from panel.kit import built_panels
from panel.overhead.lanes import CONTROLS, OVERHEAD, OVERVIEW
from panel.printables import PAGE, page

OVERHEAD.write(OVERVIEW)
CONTROLS.write_text(markdown(OVERHEAD.stacks))
PAGE.write_text(page(PAGE.read_text(), built_panels(OVERHEAD.stacks)))
