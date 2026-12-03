"""The center lane's panels: 310 mm wide, each of their sections named down both sides.

As in the A320, a section's name is written top to bottom at each end of it,
a line beside it along the panel's edge.
"""

from panel.commons import LINE_HEIGHT, Component, Label, Line
from panel.commons.geometry import Point

WIDTH = 310
EDGE = 3  # from the panel's edges to the lines beside the names
NAME_SIZE = 4


def side_names(name: str, left: Point, right: Point) -> list[Component]:
    """A section's name down each side, centered on `left` and on `right`, and a line beside each name."""
    y = left[1]
    half = round(len(name) * NAME_SIZE * LINE_HEIGHT / 2 + 2, 1)  # the name's estimated length, and a little more
    bottom, top = round(y - half, 1), round(y + half, 1)
    return [
        Label(f'{name} LEFT', *left, text=name, size=NAME_SIZE, direction='ttb'),
        Line(f'{name} LEFT LINE', (EDGE, bottom), (EDGE, top)),
        Label(f'{name} RIGHT', right[0], y, text=name, size=NAME_SIZE, direction='ttb'),
        Line(f'{name} RIGHT LINE', (WIDTH - EDGE, bottom), (WIDTH - EDGE, top)),
    ]
