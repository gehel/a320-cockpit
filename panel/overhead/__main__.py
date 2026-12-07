"""Draw the overhead's lanes, list their controls, lay their Korrys' legends out, and update the Printables page's
lists: `python -m panel.overhead`."""

from panel.commons.controls import markdown
from panel.commons.legends import legends, sheet
from panel.kit import built_panels
from panel.overhead.lanes import CONTROLS, LEGENDS, OVERHEAD, OVERVIEW
from panel.printables import PAGE, page

OVERHEAD.write(OVERVIEW)
CONTROLS.write_text(markdown(OVERHEAD.stacks))
LEGENDS.write_text(sheet(legends(OVERHEAD.stacks)))
PAGE.write_text(page(PAGE.read_text(), built_panels(OVERHEAD.stacks)))
