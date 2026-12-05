"""The side lanes' panels: narrower than the center lane's, each a stack of the A320's small panels.

In the A320, each side lane is a little less than half as wide as the center
one. Ours are WIDTH mm wide as drawn: the narrowest that takes GPWS's five
pushbuttons in a row, PITCH mm apart (a Korry's footprint is 22 mm wide), and
close to the A320's proportions next to the center lane's 310 mm. Each small
panel is a section: its name on top, a row of controls, a line under it.

Most sections of the MSFS overhead (msfs-overhead.png) put their controls on
the same four columns, GRID, a row of three on its right three. The FLT CTL
computers are a little closer together, and the rows of five on PITCH.
"""

from panel.commons import Label, Line

WIDTH = 150
PITCH = 26  # between the controls of a row
ROW = 36  # a section with a row of Korrys: its name, their labels, the Korrys
KORRY = 22  # from a section's top down to its Korrys' centers
TITLE = 5  # from a section's top down to its name's center
# A Korry's label on two lines: its upper line's center, a text pitch above the label, from the Korry's center
UPPER_LABEL = 16.3


def columns(count: int, pitch: float = PITCH) -> list[float]:
    """Where `count` controls go across the panel, `pitch` mm apart, centered."""
    return [round(WIDTH / 2 + (i - (count - 1) / 2) * pitch, 1) for i in range(count)]


GRID = columns(4, 34)  # 24, 58, 92 and 126 mm
FLT_CTL = columns(4, 30)  # ELAC 2, SEC 2, SEC 3 and FAC 2; ELAC 1, SEC 1 and FAC 1 on the right three


def title(id: str, text: str, top: float, x: float = WIDTH / 2) -> Label:
    """A small panel's name, at the top of its section."""
    return Label(id, x, top - TITLE, text=text, size=4.3)


def separator(id: str, y: float) -> Line:
    """The line between two sections."""
    return Line(id, (5, y), (WIDTH - 5, y))
