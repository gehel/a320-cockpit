"""ELEC: the overhead panel's electrical panel, 310 mm wide.

Positions are measured on the reference picture
(https://www.aviationhunt.com/a320-electrical-control-panel/, 840 x 269 px)
and scaled to the panel's width with `at(px, py)`. The green synoptic (buses
and power flow) is drawn with raised lines.
"""

from panel.commons import (
    KORRY_SIZE,
    OUTLINE_DISTANCE,
    Arrow,
    Component,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    SevenSegmentDisplay,
)
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.center import side_names

SCALE = 310 / 840
panel_x = 310
panel_y = round(269 * SCALE)

FAULT_OFF = ('FAULT', 'OFF')
KORRY = (KORRY_SIZE + OUTLINE_DISTANCE) / 2 / SCALE  # half the width of a Korry outline, in picture pixels


def at(px: float, py: float) -> tuple[float, float]:
    """A point of the reference picture, in panel millimetres."""
    return round(px * SCALE, 1), round((269 - py) * SCALE, 1)


def korry(
    id: str,
    px: float,
    py: float,
    legends: tuple[str | None, str | None],
    label: str | None = None,
    momentary: bool = False,
    guard: str | None = None,
) -> list:
    """A Korry switch, and its label where the picture prints it, 38 px above."""
    switch: list[Component] = [KorrySwitch(id, *at(px, py), legends=legends, momentary=momentary, guard=guard)]
    if label:
        switch.append(Label(f'{id} LABEL', *at(px, py - 38), text=label))
    return switch


def bus(id: str, px: float, py: float, width: float = 67) -> list[Component]:
    """A bus name in a box, 20 px high."""
    left, right = px - width / 2, px + width / 2
    return [
        Polyline(
            f'{id} BOX', [at(left, py + 10), at(right, py + 10), at(right, py - 10), at(left, py - 10)], closed=True
        ),
        Label(id, *at(px, py), text=id),
    ]


def dc_bus(side: str, px: float) -> list[Component]:
    """A DC bus fed from its AC bus through a transformer rectifier: an arrow up and a bar."""
    return [
        *bus(f'DC BUS {side}', px, 22),
        Arrow(f'TR {side}', at(px, 91), at(px, 57)),
        Line(f'TR {side} OUTLET', at(px, 57), at(px, 32)),
        Line(f'TR {side} BAR', at(px - 9, 50), at(px + 9, 50)),
        Line(f'AC BUS {side} FEED', at(px, 111), at(px, 166)),
        Polyline(f'GEN {side} BRACKET', [at(px - 31, 172), at(px - 31, 166), at(px + 31, 166), at(px + 31, 172)]),
    ]


components: list[Component] = [
    *side_names('ELEC', at(23, 130), at(814, 130)),
    # Left column
    *korry('COMMERCIAL', 90, 52, (None, 'OFF'), 'COMMERCIAL'),
    *korry('GALY & CAB', 90, 132, FAULT_OFF, 'GALY & CAB'),
    Label('GALY & CAB AUTO', *at(128, 130), text='AUTO', direction='ttb'),
    *korry('IDG 1', 90, 215, ('FAULT', None), 'IDG 1', momentary=True, guard='red'),
    # Batteries
    SevenSegmentDisplay('BAT 1 VOLTAGE', *at(275, 55), digits=3, text='BAT 1', unit='V'),
    *korry('BAT 1', 362, 55, FAULT_OFF, '1'),
    Label('BAT', *at(392, 17), text='BAT'),
    *korry('BAT 2', 422, 55, FAULT_OFF, '2'),
    SevenSegmentDisplay('BAT 2 VOLTAGE', *at(505, 55), digits=3, text='BAT 2', unit='V'),
    *korry('AC ESS FEED', 594, 90, ('FAULT', 'ALTN'), 'AC ESS FEED'),  # its label clear of BAT 2's display
    # Buses
    *dc_bus('1', 170),
    *dc_bus('2', 663),
    *bus('AC BUS 1', 170, 101),
    *bus('AC BUS 2', 663, 101),
    *bus('AC ESS BUS', 426, 101, width=78),
    Arrow('AC BUS 1 TO AC ESS BUS', at(203, 101), at(387, 101)),
    Line('AC BUS 2 TO AC ESS FEED', at(629, 101), at(594 + KORRY, 101)),
    Arrow('AC ESS FEED TO AC ESS BUS', at(594 - KORRY, 101), at(465, 101)),
    # Generators and the bus tie
    Line('BUS TIE LEFT', at(170, 155), at(420 - KORRY, 155)),
    Line('BUS TIE RIGHT', at(420 + KORRY, 155), at(663, 155)),
    *korry('BUS TIE', 420, 172, (None, 'OFF'), 'BUS TIE'),
    Label('BUS TIE AUTO', *at(459, 177), text='AUTO', direction='ttb'),  # under the bus tie line
    *korry('GEN 1', 168, 212, FAULT_OFF, 'GEN 1'),
    Line('IDG 1 TO GEN 1', at(90 + KORRY, 213), at(168 - KORRY, 213)),
    *korry('APU GEN', 317, 212, FAULT_OFF, 'APU GEN'),
    Polyline('APU GEN TO BUS TIE', [at(317 + KORRY, 210), at(400, 210), at(400, 172 + KORRY)]),
    *korry('EXT PWR', 524, 213, ('AVAIL', 'ON'), 'EXT PWR', momentary=True),
    Polyline('EXT PWR TO BUS TIE', [at(524 - KORRY, 210), at(440, 210), at(440, 172 + KORRY)]),
    *korry('GEN 2', 663, 212, FAULT_OFF, 'GEN 2'),
    Line('GEN 2 TO IDG 2', at(663 + KORRY, 213), at(749 - KORRY, 213)),
    *korry('IDG 2', 749, 215, ('FAULT', None), 'IDG 2', momentary=True, guard='red'),
]

PANEL = Panel(
    project='a320-overhead-elec',
    title='A320 overhead ELEC panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
