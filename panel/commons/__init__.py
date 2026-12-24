import math
import os
from abc import ABC, abstractmethod
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

from panel.commons.font import text_width
from panel.commons.geometry import Box, Point

COMMONS_DIR = Path(__file__).resolve().parent
PANELS_SCAD = COMMONS_DIR / 'panels.scad'
GUARD_SCAD = COMMONS_DIR.parent.parent / 'parts' / 'guard' / 'guard.scad'
KNOB_SCAD = COMMONS_DIR.parent.parent / 'parts' / 'knob' / 'knob.scad'

# The faceplate's text, as panels.scad writes it, in Liberation Sans Bold: its em is the size / 0.72 (EM for a size of
# 1), and vertical text puts its letters TTB_PITCH sizes apart. A control's labels are TEXT_SIZE high, their
# baselines TEXT_PITCH apart when two are stacked (text_size, text_pitch).
EM = 1 / 0.72
TTB_PITCH = 1.304
TEXT_SIZE = 2.9
TEXT_PITCH = 4.4

# Dimensions set in panels.scad: the Korry's square hole (korry_width, korry_heigth), and the
# distance its outline adds around it (outline_distance)
KORRY_SIZE = 15
OUTLINE_DISTANCE = 3
# The round pushbutton's rings (pushbutton_ring, pushbutton_ring_small): its cap's hole is narrower
PUSHBUTTON_RING = 18
PUSHBUTTON_RING_SMALL = 11
# A toggle's ring, outside (switch_dia_big + outline_distance)
SWITCH_RING = 23
# The FIRE pushbutton's hole (fire_width, fire_height)
FIRE_SIZE = (40, 20)
# A guard's blocks, either side of its hinge, as panels.scad places them: guard_block_width across and
# guard_block_length along the control, their inner sides guard_block_x from its center, reaching guard_block_back
# behind the hinge's axis, which runs guard_hinge_korry above a Korry's center or guard_hinge_switch beside a
# toggle's. Its cover takes a Korry's outline and its tab ahead of it (guard.scad's `tab`), or over a toggle, a plate
# from the hinge out past the lever (`plate_front`). A FIRE pushbutton's blocks stand guard_block_x_fire either side
# of it, its axis guard_hinge_fire above it, its cover on its outline as a Korry's.
GUARD_BLOCK = (7, 7.4)
GUARD_BLOCK_X = 9.5
GUARD_BLOCK_BACK = 2.1
GUARD_HINGE_KORRY = 8.3
GUARD_HINGE_SWITCH = 14.6
GUARD_BLOCK_X_FIRE = 22
GUARD_HINGE_FIRE = 10.8
GUARD_TAB = 2
GUARD_PLATE_FRONT = 8
# The sides a toggle's guard hinges on, and how its blocks and cover, drawn with the hinge above the toggle, turn
HINGES = ('left', 'right')
# The pots' printed knobs (knob.scad), after the A320's: the zone and cargo temperature selectors', LDG ELEV's, and
# the integral lighting dimmers'
KNOBS = ('temperature', 'ldg-elev', 'integ-lt')
# And the rotary selectors', on their switches' knurled shaft
SELECTOR_KNOB = 'selector'

# The colours of the lights, as Airbus codes them: red for a warning, amber a caution, green a system working, blue a
# system working that is only used for a while, white a pushbutton in an abnormal position, a test or maintenance
RED, AMBER, GREEN, BLUE, WHITE = 'red', 'amber', 'green', 'blue', 'white'
COLOURS = (RED, AMBER, GREEN, BLUE, WHITE)
# Each legend's usual colour in the A320, as FlyByWire's and aviationhunt.com's descriptions of its panels give them.
# A light in another colour says so
LEGEND_COLOURS = {
    'FAULT': AMBER,
    'OFF': WHITE,
    'ON': BLUE,
    'AVAIL': GREEN,
    'OPEN': GREEN,
    'MAN': WHITE,
    'ALTN': WHITE,
    'OVRD': WHITE,
    'FIRE': RED,
    'SQUIB': WHITE,
    'DISCH': AMBER,
    'SMOKE': AMBER,
    'EVAC': RED,
    'CALL': AMBER,
    'ON BAT': AMBER,
    'SYS ON': WHITE,
}
# A light's legend, in its usual colour, or (legend, colour)
Legend = str | tuple[str, str]


def header(scad_file: Path) -> str:
    """OpenSCAD preamble, including panels.scad relative to the file being written."""
    include = Path(os.path.relpath(PANELS_SCAD, scad_file.resolve().parent)).as_posix()
    return f"""include <{include}>

$fn=100;
"""


def _text(
    x: float, y: float, text: str | None, size: float = TEXT_SIZE, halign: str = 'center', valign: str = 'baseline'
):
    """The area a line of faceplate text covers, approximately: its letters' advances, as high as its size."""
    if not text:
        return []
    width = text_width(text, size * EM, bold=True)
    left = {'left': x, 'center': x - width / 2, 'right': x - width}[halign]
    bottom = {'baseline': y, 'center': y - size / 2, 'top': y - size}[valign]
    return [Box(left, bottom, left + width, bottom + size)]


def vertical_length(text: str, size: float) -> float:
    """How long text written top to bottom is: its letters TTB_PITCH sizes apart, each about a size high."""
    return ((len(text) - 1) * TTB_PITCH + 1) * size


def _vertical_text(x: float, y: float, text: str | None, size: float = TEXT_SIZE, halign: str = 'left'):
    """The area of text written top to bottom, centered on y, approximately."""
    if not text:
        return []
    height = vertical_length(text, size)
    left = x if halign == 'left' else x - size / 2
    return [Box(left, y - height / 2, left + size, y + height / 2)]


class Component:
    def __init__(self, id: str):
        self.id = id

    def hole(self) -> str:
        return ''

    def outline(self) -> str:
        return ''

    def keepouts(self) -> list[Box]:
        """The faceplate areas taken by the component's hole and markings, approximately."""
        return []

    def segments(self) -> list[tuple[Point, Point]]:
        """The lines the component draws: a cut may cross them, a screw may not."""
        return []


def _point(point: Point) -> str:
    return f'[{point[0]}, {point[1]}]'


class Line(Component):
    def __init__(self, id: str, start: Point, end: Point):
        super().__init__(id)
        self.start = start
        self.end = end

    def outline(self) -> str:
        return f'line({_point(self.start)}, {_point(self.end)});'

    def segments(self) -> list[tuple[Point, Point]]:
        return [(self.start, self.end)]


class Polyline(Component):
    """A path through several points: brackets, lines with corners, or a box when closed."""

    def __init__(self, id: str, points: Sequence[Point], closed: bool = False):
        super().__init__(id)
        self.points = list(points)
        self.closed = closed

    def outline(self) -> str:
        points = ', '.join(_point(point) for point in self.points)
        return f'polyline([{points}], closed=true);' if self.closed else f'polyline([{points}]);'

    def segments(self) -> list[tuple[Point, Point]]:
        points = self.points + self.points[:1] if self.closed else self.points
        return list(pairwise(points))

    def keepouts(self) -> list[Box]:
        """A box around a label: keep cuts out of it."""
        if not self.closed:
            return []
        xs, ys = [x for x, _ in self.points], [y for _, y in self.points]
        return [Box(min(xs), min(ys), max(xs), max(ys))]


class Arrow(Component):
    """A line with an arrowhead at `end`."""

    def __init__(self, id: str, start: Point, end: Point):
        super().__init__(id)
        self.start = start
        self.end = end

    def outline(self) -> str:
        return f'arrow({_point(self.start)}, {_point(self.end)});'

    def segments(self) -> list[tuple[Point, Point]]:
        return [(self.start, self.end)]


class Arc(Component):
    """An arc of circle, counterclockwise from `start` degrees over `angle` degrees: a full circle by default."""

    def __init__(self, id: str, center: Point, radius: float, start: float = 0, angle: float = 360):
        super().__init__(id)
        self.center = center
        self.radius = radius
        self.start = start
        self.angle = angle

    def outline(self) -> str:
        return f'arc_line({_point(self.center)}, r={self.radius}, start={self.start}, angle={self.angle});'

    def segments(self) -> list[tuple[Point, Point]]:
        steps = 12
        points = [
            (
                self.center[0] + self.radius * math.cos(math.radians(self.start + self.angle * i / steps)),
                self.center[1] + self.radius * math.sin(math.radians(self.start + self.angle * i / steps)),
            )
            for i in range(steps + 1)
        ]
        return list(pairwise(points))


def _turned(box: Box, hinge: str) -> Box:
    """A box of a guard drawn with its hinge above the control, turned to hinge on its left or right."""
    if hinge == 'left':  # a quarter turn counterclockwise
        return Box(-box.max_y, box.min_x, -box.min_y, box.max_x)
    return Box(box.min_y, -box.max_x, box.max_y, -box.min_x)


def _guard_blocks(hinge: float, inner: float = GUARD_BLOCK_X) -> list[Box]:
    """A guard's blocks, right and left of a control, their inner sides `inner` from its center, its hinge's axis
    `hinge` above it."""
    width, length = GUARD_BLOCK
    front = hinge + GUARD_BLOCK_BACK - length
    return [
        Box(inner, front, inner + width, front + length),
        Box(-inner - width, front, -inner, front + length),
    ]


class PositionedComponent(Component, ABC):
    # The colour of the guard over the control, if it has one (GUARDS): a printed cover, hinged on two blocks
    # screwed to the faceplate (parts/guard/guard.scad)
    guard: str | None = None

    def __init__(self, id: str, x: float, y: float) -> None:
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

    def _keepouts(self) -> list[Box]:
        """Keepouts relative to the component's position."""
        return []

    def _guard(self) -> list[Box]:
        """What its guard takes, relative to the component's position: its blocks, then its cover."""
        return []

    def keepouts(self) -> list[Box]:
        """The faceplate areas taken by the component's hole, markings and guard, approximately."""
        return [box.shift(self.x, self.y) for box in [*self._keepouts(), *self._guard()]]

    def guard_boxes(self) -> list[Box]:
        """What the component's guard takes on the faceplate, if it has one: its blocks, then its cover."""
        return [box.shift(self.x, self.y) for box in self._guard()]


def _light(id: str, legend: Legend) -> tuple[str, str]:
    """A light's (legend, colour)."""
    if isinstance(legend, tuple):
        name, colour = legend
        if colour not in COLOURS:
            raise ValueError(f'{id}: {name} is {colour}, not one of {", ".join(COLOURS)}')
        return name, colour
    if legend not in LEGEND_COLOURS:
        raise ValueError(f'{id}: what colour is {legend}? Give it as ({legend!r}, colour)')
    return legend, LEGEND_COLOURS[legend]


# A guard's colour, as the A320 has them: red over the emergency controls, black or clear over the others
GUARDS = ('red', 'black', 'clear')


def _guard_colour(id: str, guard: str | None) -> str | None:
    if guard is not None and guard not in GUARDS:
        raise ValueError(f'{id}: a guard is {", ".join(GUARDS[:-1])} or {GUARDS[-1]}, not {guard}')
    return guard


def _korry_outline(
    module: str, text: str | None, text_right: str | None, text_right_direction: str | None, guard: str | None
) -> str:
    """A Korry's markings, or a guarded round pushbutton's, which takes the same: `module`'s call."""
    args = []
    if text:
        args.append(f'text="{text}"')
    if text_right:
        args.append(f'text_right="{text_right}"')
    if text_right_direction:
        args.append(f'text_right_direction="{text_right_direction}"')
    if guard:
        args.append('guard=true')
    return f'{module}({", ".join(args)})'


def _korry_keepouts(
    text: str | None, text_right: str | None, text_right_direction: str | None, guard: str | None
) -> list[Box]:
    """As korry_outline() draws them: the outline, its label above and the one on its right, past the guard's block."""
    outline = (KORRY_SIZE + OUTLINE_DISTANCE) / 2
    above = KORRY_SIZE / 2 + OUTLINE_DISTANCE
    right_x = (GUARD_BLOCK_X + GUARD_BLOCK[0] if guard else above) + 1
    right = (
        _vertical_text(right_x, 0, text_right)
        if text_right_direction == 'ttb'
        else _text(right_x, 0, text_right, halign='left', valign='center')
    )
    return [Box.around(0, 0, outline), *_text(0, above, text), *right]


def _korry_guard() -> list[Box]:
    """A Korry's guard: its blocks, and its cover on the outline, its tab ahead of it."""
    outline = (KORRY_SIZE + OUTLINE_DISTANCE) / 2
    cover = Box(-outline, -outline - GUARD_TAB, outline, GUARD_HINGE_KORRY + GUARD_BLOCK_BACK)
    return [*_guard_blocks(GUARD_HINGE_KORRY), cover]


class KorrySwitch(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        text: str | None = None,
        text_right: str | None = None,
        text_right_direction: str | None = None,
        legends: tuple[Legend | None, Legend | None] = ('FAULT', 'OFF'),
        momentary: bool = False,
        guard: str | None = None,
    ) -> None:
        super().__init__(id, x, y)
        self.guard = _guard_colour(id, guard)
        self.text = text
        self.text_right = text_right
        self.text_right_direction = text_right_direction
        # Electrical: an alternate-action pushbutton, which stays in when pushed until pushed again (a self-locking
        # switch), or a momentary one, out again when released. The panels' are all momentary, though most of the
        # A320's stay in: MobiFlight toggles the simulator's switch at each push, so the two can't disagree
        self.momentary = momentary
        # Electrical: the upper and lower lights, named after their legends, and their colours; None for an unlit half
        upper, lower = (_light(id, legend) if legend else None for legend in legends)
        self.lights = (upper, lower)
        self.legends = (upper[0] if upper else None, lower[0] if lower else None)

    @property
    def boxed(self) -> tuple[bool, bool]:
        """Which legends are drawn in a box, upper and lower: as the A320's, a pushbutton's lower one, which mostly
        says how it stands (OFF, ON, ALTN…)."""
        return (False, self.legends[1] is not None)

    def _outline(self) -> str:
        return _korry_outline('korry_outline', self.text, self.text_right, self.text_right_direction, self.guard)

    def _hole(self) -> str:
        return 'korry_hole(guard=true)' if self.guard else 'korry_hole()'

    def _keepouts(self) -> list[Box]:
        return _korry_keepouts(self.text, self.text_right, self.text_right_direction, self.guard)

    def _guard(self) -> list[Box]:
        return _korry_guard() if self.guard else []


class KorryLight(KorrySwitch):
    """A light without a switch, as ON BAT: a Korry whose push contact is wired, but unused."""

    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        text: str | None = None,
        text_right: str | None = None,
        text_right_direction: str | None = None,
        legends: tuple[Legend | None, Legend | None] = ('FAULT', None),
    ) -> None:
        # A momentary switch: its button stays out
        super().__init__(id, x, y, text, text_right, text_right_direction, legends, momentary=True)

    @property
    def boxed(self) -> tuple[bool, bool]:
        """None: a light has no position to show, as EMER EXIT LT's OFF."""
        return (False, False)


class PushButton(PositionedComponent):
    """A round pushbutton without lights, as the A320's TEST, CALLS or RAIN RPLNT: a momentary tactile switch on the
    board, its tall actuator under a printed cap in the faceplate's hole (parts/pushbutton/pushbutton.scad).

    Its ring is the A320's bezel: as wide as a Korry's outline, or `small` (the FIRE TESTs). A guarded one, as RAT MAN
    ON, stands in a square housing, as the A320's: it takes a Korry's outline and labels, the one on its right past
    the guard's block, and a Korry's guard.
    """

    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        text: str | None = None,
        small: bool = False,
        text_right: str | None = None,
        text_right_direction: str | None = None,
        guard: str | None = None,
    ) -> None:
        super().__init__(id, x, y)
        self.guard = _guard_colour(id, guard)
        if guard and small:
            raise ValueError(f'{id}: a guarded pushbutton stands in a Korry-sized housing, not a small ring')
        if text_right and not guard:
            raise ValueError(f'{id}: only a guarded pushbutton, in its square housing, has a label on its right')
        self.text = text
        self.text_right = text_right
        self.text_right_direction = text_right_direction
        self.ring = PUSHBUTTON_RING_SMALL if small else PUSHBUTTON_RING

    def _outline(self) -> str:
        if self.guard:
            text, right, direction = self.text, self.text_right, self.text_right_direction
            return _korry_outline('pushbutton_outline', text, right, direction, self.guard)
        args = [f'text="{self.text}"'] if self.text else []
        if self.ring != PUSHBUTTON_RING:
            args.append(f'ring={self.ring}')
        return f'pushbutton_outline({", ".join(args)})'

    def _hole(self) -> str:
        return 'pushbutton_hole(guard=true)' if self.guard else 'pushbutton_hole()'

    def _keepouts(self) -> list[Box]:
        if self.guard:
            return _korry_keepouts(self.text, self.text_right, self.text_right_direction, self.guard)
        return [Box.around(0, 0, self.ring / 2), *_text(0, self.ring / 2 + 2, self.text)]

    def _guard(self) -> list[Box]:
        return _korry_guard() if self.guard else []


class FirePushButton(PositionedComponent):
    """The A320's FIRE pushbutton (ENG 1, APU, ENG 2), under its red guard: lit, it glows red all over, FIRE
    and PUSH dark on it (msfs-overhead-lights.png).

    A Korry as wide as two (parts/korry-switch/korry.scad's `fire`): one button on two of its momentary switches, side
    by side (the left one is read), and four red LEDs, lit together. It springs back as the panels' Korrys, though the
    A320's stays in. Its outline is a Korry's, around its wider hole; its guard's cover a Korry's on it, its blocks
    further out.
    """

    legends = ('FIRE', 'PUSH')

    def __init__(self, id: str, x: float, y: float, guard: str | None = 'red') -> None:
        super().__init__(id, x, y)
        self.guard = _guard_colour(id, guard)

    def _outline(self) -> str:
        return 'fire_outline()'

    def _hole(self) -> str:
        return 'fire_hole(guard=true)' if self.guard else 'fire_hole()'

    def _keepouts(self) -> list[Box]:
        width, height = ((size + OUTLINE_DISTANCE) / 2 for size in FIRE_SIZE)
        return [Box(-width, -height, width, height)]

    def _guard(self) -> list[Box]:
        if not self.guard:
            return []
        width, height = ((size + OUTLINE_DISTANCE) / 2 for size in FIRE_SIZE)
        cover = Box(-width, -height - GUARD_TAB, width, GUARD_HINGE_FIRE + GUARD_BLOCK_BACK)
        return [*_guard_blocks(GUARD_HINGE_FIRE, GUARD_BLOCK_X_FIRE), cover]


class FlipSwitch(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        text_top_1: str | None = None,
        text_top_2: str | None = None,
        text_right_up: str | None = None,
        text_right: str | None = None,
        text_right_down: str | None = None,
        text_bottom: str | None = None,
        text_right_direction: str | None = None,
        positions: int = 2,
        momentary: bool = False,
        guard: str | None = None,
        hinge: str = 'left',
    ) -> None:
        super().__init__(id, x, y)
        self.guard = _guard_colour(id, guard)
        # Its guard, a flat cover, hinges at its side, as the A320's CARGO SMOKE discharge switches'
        if hinge not in HINGES:
            raise ValueError(f'{id}: a guard hinges on the {" or the ".join(HINGES)}, not {hinge}')
        self.hinge = hinge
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
        if not self.guard:
            return 'switch_hole()'
        return 'switch_hole(guard=true)' if self.hinge == 'left' else f'switch_hole(guard=true, hinge="{self.hinge}")'

    def _guard(self) -> list[Box]:
        if not self.guard:
            return []
        # Its plate, from behind the hinge out past the lever, as wide as between the blocks
        cover = Box(-GUARD_BLOCK_X, -GUARD_PLATE_FRONT, GUARD_BLOCK_X, GUARD_HINGE_SWITCH + GUARD_BLOCK_BACK)
        return [_turned(box, self.hinge) for box in [*_guard_blocks(GUARD_HINGE_SWITCH), cover]]

    def _keepouts(self) -> list[Box]:
        vertical = self.text_right_direction == 'ttb'
        right = [
            *(
                _vertical_text(13, 0, self.text_right)
                if vertical
                else _text(13, 0, self.text_right, halign='left', valign='center')
            ),
            *_text(13, 7.5, self.text_right_up, halign='left', valign='center'),
            *_text(13, -7.5, self.text_right_down, halign='left', valign='center'),
        ]
        return [
            Box.around(0, 0, SWITCH_RING / 2),
            *_text(0, 13 + TEXT_PITCH, self.text_top_1),
            *_text(0, 13, self.text_top_2),
            *right,
            *_text(0, -13, self.text_bottom, valign='top'),
        ]


class Potentiometer(PositionedComponent):
    """A pot, under its printed knob, one of KNOBS: the A320's knob it stands for."""

    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        text_top_1: str | None = None,
        text_top_2: str | None = None,
        text_bottom_left: str | None = None,
        text_bottom_right: str | None = None,
        knob: str = 'temperature',
    ) -> None:
        super().__init__(id, x, y)
        if knob not in KNOBS:
            raise ValueError(f'{id}: a knob is {", ".join(KNOBS[:-1])} or {KNOBS[-1]}, not {knob}')
        self.knob = knob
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

    def _keepouts(self) -> list[Box]:
        return [
            Box.around(0, 0, 10),
            *_text(0, 9 + TEXT_PITCH, self.text_top_1),
            *_text(0, 9, self.text_top_2),
            *_text(-9, -9, self.text_bottom_left),
            *_text(9, -9, self.text_bottom_right),
        ]


# Ways of the rotary switches a selector can use: the switch has as many ways as the selector has positions
SELECTOR_WAYS = (3, 12)


class RotarySelector(PositionedComponent):
    """A rotary selector: a Lorlin CK rotary switch with as many ways as positions, one input each.

    The switch's fixed stop keeps it on the panel's positions. Only the 3-way
    (4 poles, one used) and 12-way (1 pole) switches are modelled.
    """

    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        positions: Sequence[str],
        text: str | None = None,
        span: float | None = None,
    ) -> None:
        super().__init__(id, x, y)
        if len(positions) not in SELECTOR_WAYS:
            ways = ' or '.join(str(count) for count in SELECTOR_WAYS)
            raise ValueError(f'{id}: a rotary selector has {ways} positions, not {len(positions)}')
        self.positions = list(positions)
        self.text = text
        self.span = span  # degrees between the first and last positions

    def _outline(self) -> str:
        args = []
        if self.text:
            args.append(f'text_top_1="{self.text}"')
        args.append('positions=[' + ', '.join(f'"{position}"' for position in self.positions) + ']')
        if self.span:
            args.append(f'span={self.span}')
        return f'selector_outline({", ".join(args)})'

    def _hole(self) -> str:
        return 'selector_hole()'

    def _keepouts(self) -> list[Box]:
        span = self.span or 90
        # The counterbore, the ticks, and the anti-rotation pin's hole to the right
        boxes = [Box.around(0, 0, 12), *_text(0, 19, self.text)]
        for i, position in enumerate(self.positions):
            angle = math.radians(90 + span / 2 - i * span / (len(self.positions) - 1))
            boxes += _text(15 * math.cos(angle), 15 * math.sin(angle), position, valign='center')
        return boxes


class SevenSegmentDisplay(PositionedComponent):
    """A 7-segment display behind a window, one digit module per digit, driven by a MAX7219."""

    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        digits: int = 3,
        text: str | None = None,
        unit: str | None = None,
    ) -> None:
        super().__init__(id, x, y)
        if not 1 <= digits <= 8:
            raise ValueError(f'{id}: a display has 1 to 8 digits, not {digits}')
        self.digits = digits
        self.text = text
        self.unit = unit

    def _outline(self) -> str:
        args = [f'digits={self.digits}']
        if self.text:
            args.append(f'text="{self.text}"')
        if self.unit:
            args.append(f'unit="{self.unit}"')
        return f'display_outline({", ".join(args)})'

    def _hole(self) -> str:
        return f'display_hole(digits={self.digits})'

    def _keepouts(self) -> list[Box]:
        half = (self.digits * 10.5 + 2) / 2 + 1.5
        return [Box.around(0, 0, half, 7.5), *_text(0, 9, self.text), *_text(half + 1, 4, self.unit, halign='left')]


class Label(PositionedComponent):
    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        text: str | None = None,
        size: float | None = None,
        direction: str | None = None,
    ) -> None:
        super().__init__(id, x, y)
        self.text = text
        self.size = size
        self.direction = direction  # 'ttb' for vertical text

    def _outline(self) -> str:
        args = []
        if self.text:
            args.append(f'text="{self.text}"')
        if self.size:
            args.append(f'size={self.size}')
        if self.direction:
            args.append(f'direction="{self.direction}"')
        return f'label({", ".join(args)})'

    def _hole(self) -> str:
        return ''

    def _keepouts(self) -> list[Box]:
        size = self.size or TEXT_SIZE
        if self.direction == 'ttb':
            return _vertical_text(0, 0, self.text, size, halign='center')
        return _text(0, 0, self.text, size, valign='center')


class ScrewHole(PositionedComponent):
    """A countersunk M3 hole for a screw holding the PCB behind the faceplate."""

    def _outline(self) -> str:
        return ''

    def _hole(self) -> str:
        return 'screw_hole()'

    def _keepouts(self) -> list[Box]:
        return [Box.around(0, 0, 3.5)]


class RailHole(ScrewHole):
    """The same hole down a side of the faceplate, for a screw into the rail behind it: a 1515 aluminium profile."""

    def _hole(self) -> str:
        return 'rail_hole()'


def main_panel(plate: Box, components: Sequence[Component]) -> str:
    """The plate, less the components' holes."""
    head = (
        'difference() {\n'
        'color("grey")\n'
        f'translate([{plate.min_x:g}, {plate.min_y:g}])\n'
        'linear_extrude(backplate_thickness)\n'
        f'rounded_square(x={plate.max_x - plate.min_x:g}, y={plate.max_y - plate.min_y:g}, r=3, center=false  );\n'
    )

    return '\n'.join([head, '\n'.join([c.hole() for c in components if c.hole()]), '}'])


def scad(file: str | Path, components: Sequence[Component], plate: Box, region: Box | None = None) -> str:
    """The OpenSCAD source of a faceplate, or of the piece of it within `region`, to be written to `file`."""
    outlines = '\n'.join([c.outline() for c in components if c.outline()])
    body = main_panel(plate, components) + '\n' + outlines
    if region is None:
        return header(Path(file)) + body
    width, height = region.max_x - region.min_x, region.max_y - region.min_y
    return (
        header(Path(file))
        + 'intersection() {\nunion() {\n'
        + body
        + f'\n}}\ntranslate([{region.min_x}, {region.min_y}, -1]) cube([{width}, {height}, 20]);\n}}\n'
    )


def write_scad(file: str | Path, components: Sequence[Component], plate: Box, region: Box | None = None):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(scad(file, components, plate, region))
