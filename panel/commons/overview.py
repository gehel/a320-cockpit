"""An overview of an area's panels as they stack on their rails, drawn to scale as SVG.

Each stack is a lane of panels, all as wide, on its own two rails. The stacks
stand side by side, lined up on one of their sections (the forward overhead's
top). Each built panel is drawn from its description: its faceplate with its
holes, the board behind it and where it is cut to print. The panels not
described yet are drawn as planned, hatched and dashed, at the size their rows
of controls are estimated at. A table lists every panel with its size.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from html import escape
from pathlib import Path

from panel.commons import (
    PANELS_SCAD,
    Component,
    FlipSwitch,
    KorrySwitch,
    PositionedComponent,
    Potentiometer,
    PushButton,
    RailHole,
    RotarySelector,
    ScrewHole,
    SevenSegmentDisplay,
)
from panel.commons.kicad.models import scad_settings
from panel.commons.layout import RAIL, RAIL_STRIP
from panel.commons.panel import Panel

SCALE = 1.2  # pixels per mm
MARGIN = 15.0
HEADER = 62.0  # the title and the legend
STACK_HEADER = 22.0  # a stack's name and width, above it
LABEL = 14.0  # left of the first stack: its sections' names
GAP = 40.0  # between stacks, and before the table
ROW = 9.0  # a table row
CHAR = 2.9  # a table character's width, roughly, at its size: DejaVu Sans is wide
FONT = 'DejaVu Sans, Arial, sans-serif'

BUILT = '#5f6368'
HOLE = '#e8eaed'
BOARD = '#34a853'
RAILS = '#1a73e8'
PLANNED = '#e37400'
PLANNED_MARK = 'PLANNED: NOT DESIGNED YET, SIZE ESTIMATED'
PLANNED_STATUS = 'planned: size estimated'


@dataclass(frozen=True)
class PlannedPanel:
    """A panel not described yet: what each of its rows of controls will hold, and its estimated size."""

    title: str
    rows: tuple[str, ...]
    controls: int  # its switches, pushbuttons, selectors and lights, counted on the reference pages
    width: int  # as drawn, in mm: the faceplate adds a strip over the rail each side
    height: int  # estimated, in mm


@dataclass(frozen=True)
class Section:
    title: str
    panels: tuple[Panel | PlannedPanel, ...]


@dataclass(frozen=True)
class Stack:
    """A lane: panels stacked top to bottom on the same two rails, all as wide, section by section."""

    title: str
    sections: tuple[Section, ...]
    aligned: int = 0  # the section whose top lines up with the other stacks'

    @property
    def panels(self) -> list[Panel | PlannedPanel]:
        return [panel for section in self.sections for panel in section.panels]

    @property
    def built(self) -> list[Panel]:
        return [panel for panel in self.panels if isinstance(panel, Panel)]

    @property
    def planned(self) -> list[PlannedPanel]:
        return [panel for panel in self.panels if isinstance(panel, PlannedPanel)]

    @property
    def width(self) -> int:
        """The width its panels are drawn at."""
        widths = {panel.width for panel in self.panels}
        if len(widths) != 1:
            raise ValueError(
                f'the panels of the {self.title} share its rails, so they are all as wide: {sorted(widths)}'
            )
        return widths.pop()

    @property
    def estimated(self) -> bool:
        """Whether its width is only estimated: none of its panels is built."""
        return not self.built

    @property
    def height(self) -> int:
        return sum(panel.height for panel in self.panels)

    @property
    def lead(self) -> int:
        """The height above its aligned section."""
        return sum(panel.height for section in self.sections[: self.aligned] for panel in section.panels)


def _n(value: float) -> str:
    return f'{round(value, 2):g}'


def _text(
    x: float, y: float, text: str, size: float = 5, anchor: str = 'start', extra: str = '', font: str = FONT
) -> str:
    return (
        f'<text x="{_n(x)}" y="{_n(y)}" font-size="{_n(size)}" text-anchor="{anchor}" font-family="{font}"{extra}>'
        f'{escape(text)}</text>'
    )


def faceplate_size(stack: Stack, panel: Panel | PlannedPanel) -> str:
    """A panel's faceplate size, in mm, with a ~ before what is estimated."""
    width = _n(panel.width + 2 * RAIL_STRIP)
    height = _n(panel.height)
    if isinstance(panel, PlannedPanel):
        return f'{"~" if stack.estimated else ""}{width} x ~{height}'
    return f'{width} x {height}'


@dataclass(frozen=True)
class Overview:
    """Stacks of panels side by side, left to right."""

    title: str
    stacks: tuple[Stack, ...]
    notes: tuple[str, ...] = ()

    @property
    def panels(self) -> list[Panel | PlannedPanel]:
        return [panel for stack in self.stacks for panel in stack.panels]

    def svg(self) -> str:
        settings = scad_settings(PANELS_SCAD)
        datum = MARGIN + HEADER + STACK_HEADER + max(stack.lead for stack in self.stacks)
        x = MARGIN + LABEL
        placed: list[tuple[Stack, float, float]] = []  # each stack, its left and its top
        for stack in self.stacks:
            placed.append((stack, x, datum - stack.lead))
            x += stack.width + 2 * RAIL_STRIP + GAP
        # The table goes above the last stack if it fits there, else right of the stacks
        entries = [(stack, panel) for stack in self.stacks for panel in stack.panels]
        rows = _table_rows(entries)
        columns = [0.0]
        for i in range(len(rows[0])):
            columns.append(columns[-1] + max(len(row[i]) for row in rows) * CHAR + 10)
        table_bottom = MARGIN + HEADER + ROW * (len(rows) + 1)
        _, last_left, last_top = placed[-1]
        above = table_bottom <= last_top - STACK_HEADER
        table = last_left if above else x
        right = max(x - GAP, table + columns[-1])
        bottom = max(top + stack.height for stack, _, top in placed) + 14
        footer = max(bottom, table_bottom) + 8
        size = (right + MARGIN, footer + 7 * len(self.notes) + MARGIN)
        out = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(size[0] * SCALE)}" height="{_n(size[1] * SCALE)}"'
            f' viewBox="0 0 {_n(size[0])} {_n(size[1])}">',
            "<!-- Generated from the panels' descriptions by python -m panel.overhead: do not edit. -->",
            '<defs><pattern id="planned" width="6" height="6" patternUnits="userSpaceOnUse"'
            ' patternTransform="rotate(45)">'
            f'<line x1="0" y1="0" x2="0" y2="6" stroke="{PLANNED}" stroke-width="1" stroke-opacity="0.35"/>'
            '</pattern></defs>',
            f'<rect width="{_n(size[0])}" height="{_n(size[1])}" fill="white"/>',
            _text(MARGIN, MARGIN + 9, self.title, 9, extra=' font-weight="bold"'),
            _text(
                MARGIN,
                MARGIN + 18,
                f'To scale. Each lane is a stack of panels on its own two rails ({_n(RAIL)} x {_n(RAIL)} mm aluminium'
                f' profiles); a faceplate is its panel as drawn, and a {_n(RAIL_STRIP)} mm strip down each side over'
                ' its rail.',
            ),
            *self._legend(MARGIN, MARGIN + 28),
        ]
        numbered = 0
        for stack, left, top in placed:
            out += self._stack(stack, left, top, settings, numbered)
            numbered += len(stack.panels)
        out += _table(table, MARGIN + HEADER, rows, columns, entries)
        for i, note in enumerate(self.notes):
            out.append(_text(MARGIN, footer + 7 * i, note, 5))
        out.append('</svg>')
        return '\n'.join(out) + '\n'

    def write(self, path: Path) -> None:
        path.write_text(self.svg())

    @staticmethod
    def _legend(x: float, y: float) -> list[str]:
        items = [
            (f'<rect width="14" height="8" rx="1" fill="{BUILT}"/>', 'built: described, generated'),
            (
                f'<rect width="14" height="8" rx="1" fill="url(#planned)" stroke="{PLANNED}"'
                ' stroke-dasharray="3 1.5"/>',
                'planned: not designed yet, size estimated only (~)',
            ),
            (f'<rect width="14" height="8" fill="none" stroke="{BOARD}" stroke-dasharray="3 1.5"/>', 'board'),
            (f'<rect width="14" height="8" fill="none" stroke="{RAILS}" stroke-dasharray="3 1.5"/>', 'rails, behind'),
        ]
        out = []
        for swatch, label in items:
            out.append(f'<g transform="translate({_n(x)} {_n(y)})">{swatch}</g>')
            out.append(_text(x + 17, y + 6.5, label, 5))
            x += 25 + len(label) * 2.9
        return out

    @staticmethod
    def _stack(stack: Stack, left: float, top: float, settings: dict[str, float], numbered: int) -> list[str]:
        """A stack: its name and width, its panels numbered from `numbered` + 1, its rails and its height."""
        plate = stack.width + 2 * RAIL_STRIP
        width = f'~{_n(plate)} mm wide, estimated' if stack.estimated else f'{_n(plate)} mm wide'
        out = [
            _text(left, top - 12, stack.title, 7, extra=' font-weight="bold"'),
            _text(left, top - 4, f'Faceplates {width}', 5, extra=f' fill="{PLANNED if stack.estimated else "#555"}"'),
        ]
        y = top
        for section in stack.sections:
            height = sum(panel.height for panel in section.panels)
            if len(stack.sections) > 1:
                out += _section(section.title, left - 7, y, height)
            for panel in section.panels:
                numbered += 1
                if isinstance(panel, Panel):
                    out += _built(panel, left, y, settings)
                else:
                    out += _planned(panel, left, y, plate)
                out += _badge(numbered, faceplate_size(stack, panel), isinstance(panel, PlannedPanel), left, y)
                y += panel.height
        for x in (left, left + plate - RAIL):
            out.append(
                f'<rect x="{_n(x)}" y="{_n(top)}" width="{_n(RAIL)}" height="{_n(stack.height)}" fill="none"'
                f' stroke="{RAILS}" stroke-width="0.8" stroke-dasharray="4 2"/>'
            )
        built = sum(panel.height for panel in stack.built)
        if not stack.planned:
            total = f'{_n(stack.height)} mm tall'
        elif not stack.built:
            total = f'~{_n(stack.height)} mm tall, estimated'
        else:
            total = f'{_n(built)} mm built, ~{_n(stack.height)} mm with the planned panels'
        out.append(_text(left, top + stack.height + 8, total, 5.5, extra=' font-weight="bold"'))
        return out


def _table_rows(entries: list[tuple[Stack, Panel | PlannedPanel]]) -> list[tuple[str, ...]]:
    """The table's heads, then every panel, numbered as drawn: its lane, its faceplate's size and its status."""
    rows: list[tuple[str, ...]] = [('#', 'Panel', 'Lane', 'Faceplate (mm)', 'Status')]
    for i, (stack, panel) in enumerate(entries, 1):
        status = PLANNED_STATUS if isinstance(panel, PlannedPanel) else 'built'
        rows.append((str(i), panel.title, stack.title, faceplate_size(stack, panel), status))
    return rows


def _table(
    x: float,
    y: float,
    rows: list[tuple[str, ...]],
    columns: list[float],
    entries: list[tuple[Stack, Panel | PlannedPanel]],
) -> list[str]:
    """The table: its heads, a line, and a row per panel, the planned ones in their colour."""
    heads, *panels = rows
    out = [_text(x + c, y + 6, head, 5.5, extra=' font-weight="bold"') for c, head in zip(columns, heads, strict=False)]
    out.append(
        f'<line x1="{_n(x)}" y1="{_n(y + 8.5)}" x2="{_n(x + columns[-1])}" y2="{_n(y + 8.5)}" stroke="#999"'
        ' stroke-width="0.4"/>'
    )
    for i, (cells, (_, panel)) in enumerate(zip(panels, entries, strict=True), 1):
        colour = f' fill="{PLANNED}"' if isinstance(panel, PlannedPanel) else ''
        out += [_text(x + c, y + 6 + ROW * i, cell, 5, extra=colour) for c, cell in zip(columns, cells, strict=False)]
    return out


def _section(title: str, x: float, y: float, height: float) -> list[str]:
    """A section's name, down the stack's left side."""
    middle = y + height / 2
    return [
        f'<line x1="{_n(x + 3)}" y1="{_n(y + 2)}" x2="{_n(x + 3)}" y2="{_n(y + height - 2)}" stroke="#999"'
        ' stroke-width="0.6"/>',
        _text(x, middle, title, 5, 'middle', f' transform="rotate(-90 {_n(x)} {_n(middle)})"'),
    ]


def _badge(number: int, size: str, planned: bool, x: float, y: float) -> list[str]:
    """The panel's number and faceplate size, in its top-left corner, past the rail."""
    text = f'{number}   {size} mm' + (' (est.)' if planned else '')
    width = len(text) * 2.75 + 4
    return [
        f'<rect x="{_n(x + RAIL + 2)}" y="{_n(y + 2)}" width="{_n(width)}" height="8" rx="2" fill="white"'
        f' stroke="{PLANNED if planned else BUILT}" stroke-width="0.5"/>',
        _text(x + RAIL + 4, y + 7.8, text, 5, extra=f' font-weight="bold" fill="{PLANNED if planned else "black"}"'),
    ]


def _built(panel: Panel, x: float, y: float, settings: dict[str, float]) -> list[str]:
    """A described panel: its faceplate with its holes, the board behind it, and its print cuts."""
    layout = panel.layout()
    plate, board = panel.plate, layout.board
    origin = x - plate.min_x  # the panel's x = 0

    def at(px: float, py: float) -> tuple[str, str]:
        return _n(origin + px), _n(y + panel.height - py)

    out = [
        f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(plate.max_x - plate.min_x)}" height="{_n(panel.height)}"'
        f' rx="3" fill="{BUILT}" stroke="white" stroke-width="0.6"/>'
    ]
    out += [_hole(component, at, settings) for component in panel.faceplate_components()]
    bx, by = at(board.min_x, board.max_y)
    out.append(
        f'<rect x="{bx}" y="{by}" width="{_n(board.max_x - board.min_x)}" height="{_n(board.max_y - board.min_y)}"'
        f' fill="none" stroke="{BOARD}" stroke-width="0.8" stroke-dasharray="4 2"/>'
    )
    for cut in layout.cuts:
        cx, _ = at(cut, 0)
        out.append(
            f'<line x1="{cx}" y1="{_n(y)}" x2="{cx}" y2="{_n(y + panel.height)}" stroke="white" stroke-width="0.4"'
            ' stroke-dasharray="1 2"/>'
        )
    return out


def _planned(panel: PlannedPanel, x: float, y: float, plate: float) -> list[str]:
    """A panel not designed yet: hatched and dashed, its title and rows written in it."""
    middle = x + plate / 2
    out = [
        f'<rect x="{_n(x + 0.5)}" y="{_n(y + 0.5)}" width="{_n(plate - 1)}" height="{_n(panel.height - 1)}"'
        f' rx="3" fill="url(#planned)" stroke="{PLANNED}" stroke-width="1" stroke-dasharray="5 2.5"/>',
        _text(middle, y + 19, PLANNED_MARK, 5, 'middle', f' fill="{PLANNED}" font-weight="bold"'),
        _text(middle, y + 27, panel.title, 6, 'middle', ' font-weight="bold"'),
    ]
    for i, row in enumerate(panel.rows):
        out.append(_text(middle, y + 35 + 6.5 * i, row, 4.5, 'middle'))
    return out


def _hole(component: Component, at: Callable[[float, float], tuple[str, str]], settings: dict[str, float]) -> str:
    """A component's hole through the faceplate, at its place: nothing for labels and lines."""
    if not isinstance(component, PositionedComponent):
        return ''
    x, y = at(component.x, component.y)

    def circle(dia: float, fill: str = HOLE, dx: float = 0, dy: float = 0) -> str:
        return f'<circle cx="{_n(float(x) + dx)}" cy="{_n(float(y) + dy)}" r="{_n(dia / 2)}" fill="{fill}"/>'

    def square(w: float, h: float) -> str:
        return (
            f'<rect x="{_n(float(x) - w / 2)}" y="{_n(float(y) - h / 2)}" width="{_n(w)}" height="{_n(h)}" rx="1"'
            f' fill="{HOLE}"/>'
        )

    tolerance = settings['tolerance']
    if isinstance(component, KorrySwitch):
        return square(settings['korry_width'] + tolerance, settings['korry_heigth'] + tolerance)
    if isinstance(component, FlipSwitch):
        return circle(settings['switch_dia'] + tolerance)
    if isinstance(component, Potentiometer):
        return circle(settings['pot_dia'] + tolerance)
    if isinstance(component, PushButton):
        return circle(settings['pushbutton_dia'] + tolerance)
    if isinstance(component, RotarySelector):
        angle, distance = math.radians(settings['selector_pin_angle']), settings['selector_pin_distance']
        pin = circle(
            settings['selector_pin_dia'] + tolerance, dx=distance * math.cos(angle), dy=-distance * math.sin(angle)
        )
        return circle(settings['selector_dia'] + tolerance) + pin
    if isinstance(component, SevenSegmentDisplay):
        return square(component.digits * settings['display_digit_pitch'] + 2, settings['display_height'])
    if isinstance(component, RailHole):
        return circle(settings['screw_dia'], RAILS)
    if isinstance(component, ScrewHole):
        return circle(settings['screw_dia'])
    return ''
