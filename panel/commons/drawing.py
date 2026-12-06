"""A faceplate's holes and markings drawn as SVG, as panels.scad makes them.

Each component is drawn as its module pair in panels.scad draws it (`korry_hole` and `korry_outline`…), with the
dimensions panels.scad sets: a new component, or a new label slot, needs its drawing here too. The holes are seen
from the front, with their counterbores and countersinks; the raised markings are white. A guarded control's guard
goes over them, closed, as parts/guard/guard.scad makes it: its blocks, and its cover, see-through.

OpenSCAD writes text in Liberation Sans Bold, `size` about its capitals' height: the font's em is size / 0.72. Its
vertical text (`direction="ttb"`) stacks the letters on one axis, centered on the text's place, or right of it
(`halign="left"`). Where its alignments put the text is as measured on the output of the OpenSCAD the faceplates
are rendered with (the Makefile's OPENSCAD_IMAGE): 2021.01 lays vertical text out otherwise.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from html import escape

from panel.commons import (
    EM,
    TTB_PITCH,
    Arc,
    Arrow,
    Component,
    FirePushButton,
    FlipSwitch,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    PositionedComponent,
    Potentiometer,
    PushButton,
    RailHole,
    RotarySelector,
    ScrewHole,
    SevenSegmentDisplay,
)
from panel.commons.geometry import Point

FONT = 'Liberation Sans, Arial, sans-serif'  # in bold
CAP = 1409 / 2048 * EM  # Liberation Sans' capitals' height, for a size of 1
TTB_LEFT = 0.483  # halign="left" puts the axis half the widest letter right of x: a bold capital O, for a size of 1
ANCHORS = {'left': 'start', 'center': 'middle', 'right': 'end'}

MARKING = 'white'
HOLE = '#e8eaed'
RECESS = '#45494e'  # a counterbore's or countersink's floor, below the plate's face
# The guards: their blocks, and their covers in their colours, see-through as a whole, edged darker
BLOCK = '#2b2d30'
COVERS = {'red': ('#d93025', '#8c1d18'), 'black': ('#202124', '#000000'), 'clear': ('#d2e3fc', '#5f7f9c')}
COVER_OPACITY = 0.6

# BOSL2's arrow2 endcap, in line widths: as wide as long, its barbs further back
ARROW_HEAD = 4  # panels.scad's arrow(): its `head`
POT_ARROW = 3.5  # BOSL2's default
ARROW_BARBS = 0.14

# Maps a faceplate point (mm, y up) to the drawing's (y down)
Transform = Callable[[float, float], tuple[float, float]]


def _n(value: float) -> str:
    return f'{round(value, 2) + 0:g}'  # no -0


class _Pen:
    """Draws in faceplate coordinates, with panels.scad's settings."""

    def __init__(self, at: Transform, settings: dict[str, float], rails: str) -> None:
        self.at = at
        self.s = settings
        self.rails = rails
        self.width = settings['outline_width']

    def xy(self, x: float, y: float) -> str:
        px, py = self.at(x, y)
        return f'{_n(px)},{_n(py)}'

    def circle(self, x: float, y: float, dia: float, fill: str) -> str:
        cx, cy = self.at(x, y)
        return f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n(dia / 2)}" fill="{fill}"/>'

    def rounded(self, x: float, y: float, width: float, height: float, radius: float, fill: str) -> str:
        left, top = self.at(x - width / 2, y + height / 2)
        return (
            f'<rect x="{_n(left)}" y="{_n(top)}" width="{_n(width)}" height="{_n(height)}" rx="{_n(radius)}"'
            f' fill="{fill}"/>'
        )

    def ring(self, x: float, y: float, dia: float) -> str:
        """A circle `dia` across outside, a line wide."""
        cx, cy = self.at(x, y)
        return (
            f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n((dia - self.width) / 2)}" fill="none" stroke="{MARKING}"'
            f' stroke-width="{_n(self.width)}"/>'
        )

    def frame(self, x: float, y: float, width: float, height: float, radius: float = 1) -> str:
        """panels.scad's rounded_square_perimeter: a rounded square `width` by `height` outside, a line wide."""
        w = self.width
        left, top = self.at(x - (width - w) / 2, y + (height - w) / 2)
        return (
            f'<rect x="{_n(left)}" y="{_n(top)}" width="{_n(width - w)}" height="{_n(height - w)}"'
            f' rx="{_n(radius - w / 2)}" fill="none" stroke="{MARKING}" stroke-width="{_n(w)}"/>'
        )

    def path(self, points: Sequence[Point], closed: bool = False, cap: str = 'round') -> str:
        """BOSL2's stroke(): its ends and corners round."""
        d = 'M' + ' L'.join(self.xy(*point) for point in points) + (' Z' if closed else '')
        return (
            f'<path d="{d}" fill="none" stroke="{MARKING}" stroke-width="{_n(self.width)}" stroke-linecap="{cap}"'
            ' stroke-linejoin="round"/>'
        )

    def arc(self, center: Point, radius: float, start: float, angle: float, cap: str = 'round') -> str:
        """Counterclockwise from `start` degrees, over `angle`: still so once y is flipped, a sweep flag of 0."""
        if angle >= 360:
            return self.ring(*center, 2 * radius + self.width)
        end = start + angle
        first = self.xy(*_polar(center, radius, start))
        last = self.xy(*_polar(center, radius, end))
        large = 1 if angle > 180 else 0
        return (
            f'<path d="M{first} A{_n(radius)},{_n(radius)} 0 {large} 0 {last}" fill="none" stroke="{MARKING}"'
            f' stroke-width="{_n(self.width)}" stroke-linecap="{cap}"/>'
        )

    def arrowhead(self, tip: Point, direction: Point, size: float) -> str:
        """BOSL2's arrow2 endcap, `size` line widths wide and long, at `tip`, pointing along `direction`."""
        width = length = size * self.width
        barbs = length + ARROW_BARBS * size * self.width
        (dx, dy), (x, y) = direction, tip
        points = [
            (x, y),
            (x - dx * barbs - dy * width / 2, y - dy * barbs + dx * width / 2),
            (x - dx * length, y - dy * length),
            (x - dx * barbs + dy * width / 2, y - dy * barbs - dx * width / 2),
        ]
        return f'<polygon points="{" ".join(self.xy(*point) for point in points)}" fill="{MARKING}"/>'

    def text(
        self,
        x: float,
        y: float,
        text: str | None,
        size: float | None = None,
        halign: str = 'center',
        valign: str = 'baseline',
        direction: str | None = None,
    ) -> list[str]:
        """OpenSCAD's text(), its `valign` center or top for capitals; vertical text is always centered on y. A
        control's labels by default: text_size."""
        if not text:
            return []
        size = size or self.s['text_size']
        if direction == 'ttb':
            axis = x + TTB_LEFT * size if halign == 'left' else x
            middle = (len(text) - 1) / 2
            return [
                self._letters(axis, y + (middle - i) * TTB_PITCH * size - CAP * size / 2, letter, size, 'middle')
                for i, letter in enumerate(text)
                if letter != ' '
            ]
        baseline = {'baseline': y, 'center': y - CAP * size / 2, 'top': y - CAP * size}[valign]
        return [self._letters(x, baseline, text, size, ANCHORS[halign])]

    def _letters(self, x: float, baseline: float, text: str, size: float, anchor: str) -> str:
        px, py = self.at(x, baseline)
        return (
            f'<text x="{_n(px)}" y="{_n(py)}" font-size="{_n(size * EM)}" text-anchor="{anchor}">{escape(text)}</text>'
        )


def _polar(center: Point, radius: float, degrees: float) -> Point:
    angle = math.radians(degrees)
    return center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)


def _unit(start: Point, end: Point) -> Point:
    length = math.dist(start, end)
    return (end[0] - start[0]) / length, (end[1] - start[1]) / length


def hole(pen: _Pen, component: Component) -> list[str]:
    """The component's hole through the faceplate, as its *_hole module cuts it: nothing for markings."""
    s = pen.s
    tolerance = s['tolerance']
    if isinstance(component, (Line, Polyline, Arrow, Arc, Label)):
        return []
    if not isinstance(component, PositionedComponent):
        raise TypeError(f'{component.id}: how is a {type(component).__name__} drawn?')
    x, y = component.x, component.y
    if isinstance(component, KorrySwitch):
        return [pen.rounded(x, y, s['korry_width'] + tolerance, s['korry_heigth'] + tolerance, 1, HOLE)]
    if isinstance(component, FirePushButton):
        return [pen.rounded(x, y, s['fire_width'] + tolerance, s['fire_height'] + tolerance, 1, HOLE)]
    if isinstance(component, FlipSwitch):
        return [pen.circle(x, y, s['switch_dia_big'], RECESS), pen.circle(x, y, s['switch_dia'] + tolerance, HOLE)]
    if isinstance(component, Potentiometer):
        return [pen.circle(x, y, s['pot_dia_big'], RECESS), pen.circle(x, y, s['pot_dia'] + tolerance, HOLE)]
    if isinstance(component, PushButton):
        return [pen.circle(x, y, s['pushbutton_dia'] + tolerance, HOLE)]
    if isinstance(component, RotarySelector):
        pin = _polar((x, y), s['selector_pin_distance'], s['selector_pin_angle'])
        return [
            pen.circle(x, y, s['selector_dia_big'], RECESS),
            pen.circle(x, y, s['selector_dia'] + tolerance, HOLE),
            pen.circle(*pin, s['selector_pin_dia'] + tolerance, HOLE),
        ]
    if isinstance(component, SevenSegmentDisplay):
        width = component.digits * s['display_digit_pitch'] + 2
        return [pen.rounded(x, y, width + tolerance, s['display_height'] + tolerance, 1, HOLE)]
    if isinstance(component, ScrewHole):
        # A countersunk hole: into a rail's slot, or the board's standoff
        through = pen.rails if isinstance(component, RailHole) else HOLE
        return [pen.circle(x, y, s['screw_head_dia'], RECESS), pen.circle(x, y, s['screw_dia'], through)]
    raise TypeError(f'{component.id}: how is a {type(component).__name__} drawn?')


def marking(pen: _Pen, component: Component) -> list[str]:
    """The component's raised markings, as its *_outline module, or line, polyline, arrow, arc_line or label, draws
    them."""
    s = pen.s
    distance = s['outline_distance']
    if isinstance(component, Line):
        return [pen.path([component.start, component.end])]
    if isinstance(component, Polyline):
        return [pen.path(component.points, component.closed)]
    if isinstance(component, Arrow):
        direction = _unit(component.start, component.end)
        length = ARROW_HEAD * pen.width
        end = (component.end[0] - direction[0] * length, component.end[1] - direction[1] * length)
        return [pen.path([component.start, end], cap='butt'), pen.arrowhead(component.end, direction, ARROW_HEAD)]
    if isinstance(component, Arc):
        return [pen.arc(component.center, component.radius, component.start, component.angle)]
    if not isinstance(component, PositionedComponent):
        raise TypeError(f'{component.id}: how is a {type(component).__name__} drawn?')
    x, y = component.x, component.y
    if isinstance(component, ScrewHole):
        return []
    if isinstance(component, KorrySwitch) or (isinstance(component, PushButton) and component.guard):
        # A Korry's, which a guarded round pushbutton takes too: the label on the right past the guard's block, if any
        width, height = s['korry_width'], s['korry_heigth']
        right_x = s['guard_block_x'] + s['guard_block_width'] if component.guard else width / 2 + distance
        right = (x + right_x + 1, y, component.text_right, None, 'left', 'center')
        return [
            pen.frame(x, y, width + distance, height + distance),
            *pen.text(x, y + width / 2 + distance, component.text),
            *pen.text(*right, component.text_right_direction),
        ]
    if isinstance(component, FirePushButton):
        return [pen.frame(x, y, s['fire_width'] + distance, s['fire_height'] + distance)]
    if isinstance(component, FlipSwitch):
        big = s['switch_dia_big'] / 2 + distance
        vertical = component.text_right_direction
        return [
            pen.ring(x, y, s['switch_dia_big'] + distance),
            *pen.text(x, y + big + s['text_pitch'], component.text_top_1),
            *pen.text(x, y + big, component.text_top_2),
            *pen.text(x + big, y + big - 5.5, component.text_right_up, None, 'left', 'center', vertical),
            *pen.text(x + big, y, component.text_right, None, 'left', 'center', vertical),
            *pen.text(x + big, y - (big - 5.5), component.text_right_down, None, 'left', 'center', vertical),
            *pen.text(x, y - big, component.text_bottom, valign='top'),
        ]
    if isinstance(component, Potentiometer):
        big = s['pot_dia_big'] / 2 + distance
        # A dial from -30° round to 210°, with an arrowhead at its start, pointing clockwise
        head = POT_ARROW * pen.width
        start = -30 + math.degrees(head / big)
        clockwise = (math.sin(math.radians(-30)), -math.cos(math.radians(-30)))
        return [
            pen.arc((x, y), big, start, 210 - start, cap='butt'),
            pen.arrowhead(_polar((x, y), big, -30), clockwise, POT_ARROW),
            *pen.text(x, y + big + s['text_pitch'], component.text_top_1),
            *pen.text(x, y + big, component.text_top_2),
            *pen.text(x - big, y - big, component.text_bottom_left),
            *pen.text(x + big, y - big, component.text_bottom_right),
        ]
    if isinstance(component, PushButton):
        return [pen.ring(x, y, component.ring), *pen.text(x, y + component.ring / 2 + 2, component.text)]
    if isinstance(component, RotarySelector):
        radius = s['selector_dia_big'] / 2 + distance
        span = component.span or s['selector_span']
        count = len(component.positions)
        out = pen.text(x, y + radius + 8, component.text)
        for i, position in enumerate(component.positions):
            angle = 90 + span / 2 - i * span / (count - 1)
            out.append(pen.path([_polar((x, y), radius - 1, angle), _polar((x, y), radius + 1, angle)], cap='butt'))
            out += pen.text(*_polar((x, y), radius + 4, angle), position, None, 'center', 'center')
        return out
    if isinstance(component, SevenSegmentDisplay):
        width, height = component.digits * s['display_digit_pitch'] + 2, s['display_height']
        return [
            pen.frame(x, y, width + distance, height + distance),
            *pen.text(x, y + height / 2 + distance, component.text),
            *pen.text(x + width / 2 + distance / 2 + 1, y + height / 2 - 2, component.unit, None, 'left'),
        ]
    if isinstance(component, Label):
        return pen.text(x, y, component.text, component.size, 'center', 'center', component.direction)
    raise TypeError(f'{component.id}: how is a {type(component).__name__} drawn?')


def _notched_plate(s: dict[str, float], hinge: float, end: float, back: float) -> list[Point]:
    """A toggle's cover seen from above, its hinge `hinge` above the toggle, `end` either side: its plate, from
    `back` behind the hinge out past the lever, and the notch in its free edge, round around the lever, then a V."""
    notch, straight, mouth, front = s['notch'] / 2, s['notch_straight'], s['notch_mouth'] / 2, -s['plate_front']
    rounded = [_polar((0, 0), notch, 180 * i / 8) for i in range(9)]  # from the right, round over the lever
    return [
        (-end, hinge + back),
        (end, hinge + back),
        (end, front),
        (mouth, front),
        (notch, -straight),
        *rounded,
        (-notch, -straight),
        (-mouth, front),
        (-end, front),
    ]


def guard(pen: _Pen, component: Component) -> list[str]:
    """The control's guard, closed, if it has one, as parts/guard/guard.scad makes it: its blocks either side of the
    hinge, and its cover, see-through: over a Korry, a round pushbutton or a FIRE pushbutton, its outline, its tab and
    its barrel; over a toggle, its plate, notched around the lever, hinged at the toggle's side."""
    if not isinstance(component, PositionedComponent) or not component.guard:
        return []
    s = pen.s
    x, y = component.x, component.y
    fire = isinstance(component, FirePushButton)
    width, length = s['guard_block_width'], s['guard_block_length']
    inner = s['guard_block_x_fire' if fire else 'guard_block_x']
    barrel = s['pin_dia'] / 2 + s['pin_clearance'] / 2 + s['barrel_wall']
    end = inner - s['gap']
    if isinstance(component, (KorrySwitch, PushButton, FirePushButton)):
        hinge = y + s['guard_hinge_fire' if fire else 'guard_hinge_korry']
        block_y = hinge + s['guard_block_back'] - length / 2
        blocks = [pen.rounded(x + side * (inner + width / 2), block_y, width, length, 1, BLOCK) for side in (-1, 1)]
        face = (s['fire_width'], s['fire_height']) if fire else (s['korry_width'], s['korry_heigth'])
        outline = (face[0] + s['outline_distance'], face[1] + s['outline_distance'])
        tab_y = y - outline[1] / 2 - s['tab'] / 2
        cover = [
            pen.rounded(x, y, *outline, 1, 'inherit'),
            pen.rounded(x, tab_y, s['tab_width'], s['tab'], 0, 'inherit'),
            pen.rounded(x, hinge, 2 * end, 2 * barrel, barrel, 'inherit'),
        ]
    elif isinstance(component, FlipSwitch):
        # Drawn with its hinge above the toggle, then turned a quarter to its side
        turn = 1 if component.hinge == 'left' else -1

        def at(gx: float, gy: float) -> Point:
            return x - turn * gy, y + turn * gx

        hinge = s['guard_hinge_switch']
        block_y = hinge + s['guard_block_back'] - length / 2
        blocks = [pen.rounded(*at(side * (inner + width / 2), block_y), length, width, 1, BLOCK) for side in (-1, 1)]
        plate = [at(*point) for point in _notched_plate(s, hinge, end, barrel)]
        cover = [f'<path d="M{" L".join(pen.xy(*point) for point in plate)} Z" fill="inherit"/>']
    else:
        raise TypeError(f"{component.id}: how is a {type(component).__name__}'s guard drawn?")
    fill, edge = COVERS[component.guard]
    return [
        *blocks,
        f'<g fill="{fill}" opacity="{COVER_OPACITY}" stroke="{edge}" stroke-width="0.3">',
        *cover,
        '</g>',
    ]


def faceplate(components: Sequence[Component], at: Transform, settings: dict[str, float], rails: str) -> list[str]:
    """The components' holes, then their markings, then the guards over them, as SVG elements: `rails` fills the
    holes for the rails' screws. `settings` are panels.scad's and guard.scad's."""
    pen = _Pen(at, settings, rails)
    holes = [element for component in components for element in hole(pen, component)]
    markings = [element for component in components for element in marking(pen, component)]
    guards = [element for component in components for element in guard(pen, component)]
    return [*holes, f'<g fill="{MARKING}" font-family="{FONT}" font-weight="bold">', *markings, '</g>', *guards]
