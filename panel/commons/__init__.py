import os
from abc import ABC, abstractmethod
from collections.abc import Sequence
from pathlib import Path

COMMONS_DIR = Path(__file__).resolve().parent
PANELS_SCAD = COMMONS_DIR / 'panels.scad'


def header(scad_file: Path) -> str:
    """OpenSCAD preamble, including panels.scad relative to the file being written."""
    include = Path(os.path.relpath(PANELS_SCAD, scad_file.resolve().parent)).as_posix()
    return f"""include <{include}>

$fn=100;
"""


class Component:
    def __init__(self, id: str):
        self.id = id

    def hole(self) -> str:
        return ''

    def outline(self) -> str:
        return ''


class Line(Component):
    def __init__(self, id: str, start: tuple[int, int], end: tuple[int, int]):
        super().__init__(id)
        self.start = start
        self.end = end

    def outline(self) -> str:
        return f'line([{self.start[0]}, {self.start[1]}], [{self.end[0]}, {self.end[1]}]);'


class PositionedComponent(Component, ABC):
    def __init__(self, id: str, x: int, y: int) -> None:
        super().__init__(id)
        self.x = x
        self.y = y

    def _translate(self) -> str:
        return f'translate([{self.x}, {self.y}])'

    @abstractmethod
    def _hole(self) -> str:
        pass

    def hole(self) -> str:
        hole = self._hole()
        if hole:
            return ' '.join([self._translate(), hole]) + ';'
        else:
            return ''

    @abstractmethod
    def _outline(self) -> str:
        pass

    def outline(self) -> str:
        outline = self._outline()
        if outline:
            return ' '.join([self._translate(), outline]) + ';'
        else:
            return ''


class KorrySwitch(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: int,
        y: int,
        text: str | None = None,
        text_right: str | None = None,
        text_right_direction: str | None = None,
        legends: tuple[str | None, str | None] = ('UPPER', 'LOWER'),
    ) -> None:
        super().__init__(id, x, y)
        self.text = text
        self.text_right = text_right
        self.text_right_direction = text_right_direction
        # Electrical: the upper and lower lights, named after their legends; None for an unlit half
        self.legends = legends

    def _outline(self) -> str:
        args = []
        if self.text:
            args.append(f'text="{self.text}"')
        if self.text_right:
            args.append(f'text_right="{self.text_right}"')
        if self.text_right_direction:
            args.append(f'text_right_direction="{self.text_right_direction}"')

        return f'korry_outline({", ".join(args)})'

    def _hole(self) -> str:
        return 'korry_hole()'


class FlipSwitch(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: int,
        y: int,
        text_top_1: str | None = None,
        text_top_2: str | None = None,
        text_right_up: str | None = None,
        text_right: str | None = None,
        text_right_down: str | None = None,
        text_bottom: str | None = None,
        text_right_direction: str | None = None,
        positions: int = 2,
        momentary: bool = False,
    ) -> None:
        super().__init__(id, x, y)
        if positions not in (2, 3):
            raise ValueError(f'{id}: a toggle switch has 2 or 3 positions, not {positions}')
        self.text_top_1 = text_top_1
        self.text_top_2 = text_top_2
        self.text_right_up = text_right_up
        self.text_right = text_right
        self.text_right_down = text_right_down
        self.text_bottom = text_bottom
        self.text_right_direction = text_right_direction
        # Electrical: ON-ON (2) or ON-OFF-ON (3), momentary or latching
        self.positions = positions
        self.momentary = momentary

    def _outline(self) -> str:
        args = []
        if self.text_top_1:
            args.append(f'text_top_1="{self.text_top_1}"')
        if self.text_top_2:
            args.append(f'text_top_2="{self.text_top_2}"')
        if self.text_right_up:
            args.append(f'text_right_up="{self.text_right_up}"')
        if self.text_right:
            args.append(f'text_right="{self.text_right}"')
        if self.text_right_down:
            args.append(f'text_right_down="{self.text_right_down}"')
        if self.text_bottom:
            args.append(f'text_bottom="{self.text_bottom}"')
        if self.text_right_direction:
            args.append(f'text_right_direction="{self.text_right_direction}"')

        return f'switch_outline({", ".join(args)})'

    def _hole(self) -> str:
        return 'switch_hole()'


class Potentiometer(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: int,
        y: int,
        text_top_1: str | None = None,
        text_top_2: str | None = None,
        text_bottom_left: str | None = None,
        text_bottom_right: str | None = None,
    ) -> None:
        super().__init__(id, x, y)
        self.text_top_1 = text_top_1
        self.text_top_2 = text_top_2
        self.text_bottom_left = text_bottom_left
        self.text_bottom_right = text_bottom_right

    def _outline(self) -> str:
        args = []
        if self.text_top_1:
            args.append(f'text_top_1="{self.text_top_1}"')
        if self.text_top_2:
            args.append(f'text_top_2="{self.text_top_2}"')
        if self.text_bottom_left:
            args.append(f'text_bottom_left="{self.text_bottom_left}"')
        if self.text_bottom_right:
            args.append(f'text_bottom_right="{self.text_bottom_right}"')
        return f'pot_outline({", ".join(args)})'

    def _hole(self) -> str:
        return 'pot_hole()'


class RotarySelector(PositionedComponent):
    """A rotary selector: a 1P12T switch with its stop set to the number of positions, one input each."""

    def __init__(self, id: str, x: int, y: int, positions: Sequence[str], text: str | None = None) -> None:
        super().__init__(id, x, y)
        if not 2 <= len(positions) <= 12:
            raise ValueError(f'{id}: a rotary selector has 2 to 12 positions, not {len(positions)}')
        self.positions = list(positions)
        self.text = text

    def _outline(self) -> str:
        args = []
        if self.text:
            args.append(f'text_top_1="{self.text}"')
        args.append('positions=[' + ', '.join(f'"{position}"' for position in self.positions) + ']')
        return f'selector_outline({", ".join(args)})'

    def _hole(self) -> str:
        return 'selector_hole()'


class Label(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: int,
        y: int,
        text: str | None = None,
        size: float | None = None,
    ) -> None:
        super().__init__(id, x, y)
        self.text = text
        self.size = size

    def _outline(self) -> str:
        args = []
        if self.text:
            args.append(f'text="{self.text}"')
        if self.size:
            args.append(f'size={self.size}')
        return f'label({", ".join(args)})'

    def _hole(self) -> str:
        return ''


def main_panel(x: int, y: int, components: Sequence[Component]) -> str:

    head = (
        'difference() {\n'
        'color("grey")\n'
        'linear_extrude(backplate_thickness)\n'
        f'rounded_square(x={x}, y={y}, r=3, center=false  );\n'
    )

    return '\n'.join([head, '\n'.join([c.hole() for c in components if c.hole()]), '}'])


def scad(file: str | Path, components: Sequence[Component], panel_x: int, panel_y: int) -> str:
    """The OpenSCAD source of a faceplate, to be written to `file`."""
    outlines = '\n'.join([c.outline() for c in components if c.outline()])
    return header(Path(file)) + main_panel(panel_x, panel_y, components) + '\n' + outlines


def write_scad(file: str | Path, components: Sequence[Component], panel_x: int, panel_y: int):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(scad(file, components, panel_x, panel_y))
