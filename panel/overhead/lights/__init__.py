"""Overhead lights panel: anti-ice, cabin pressure, exterior and interior lights, APU and signs."""

import math
from collections.abc import Mapping

from panel.commons import AMBER, WHITE, Component, FlipSwitch, KorryLight, KorrySwitch, Label, Line, Potentiometer
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel

panel_x = 310
panel_y = 130

FAULT_ON = ('FAULT', 'ON')


def dial(id: str, x: float, y: float, marks: Mapping[str, float], radius: float = 16) -> list[Component]:
    """Labels around a knob, each at its angle in degrees (counterclockwise, 0 to the right)."""
    return [
        Label(
            f'{id} {text}',
            round(x + radius * math.cos(math.radians(angle)), 1),
            round(y + radius * math.sin(math.radians(angle)), 1),
            text=text,
        )
        for text, angle in marks.items()
    ]


# LDG ELEV: AUTO at the top, then the landing elevation scale clockwise from -2 to 14 (x 1000 ft)
LDG_ELEV_SCALE = {'AUTO': 90, **{str(feet): 57 - 33 * i for i, feet in enumerate(range(-2, 16, 2))}}

components: list[Component] = [
    # Separator lines
    Line('L1', (5, panel_y - 25), (5, 40)),  # down to RWY TURN OFF's label
    Line('L2', (panel_x - 5, panel_y - 25), (panel_x - 5, 25)),
    Line('L3', (35, 110), (35, 90)),
    Line('L4', (65, 110), (65, 90)),
    Line('L5', (125, 110), (125, 90)),
    Line('L6', (175, 110), (175, 90)),
    Line('L7', (10, 81.5), (panel_x - 10, 81.5)),
    Line('L8', (132, 78.5), (132, 5)),
    Line('L9', (168, 78.5), (168, 5)),
    Line('L10', (37, 35.5), (58, 35.5)),
    Line('L11', (37, 35.5), (37, 33.5)),
    Line('L12', (72, 35.5), (93, 35.5)),
    Line('L13', (93, 35.5), (93, 33.5)),
    Line('L14', (175, 41), (panel_x - 10, 41)),
    Line('L15', (237.5, 34.5), (237.5, 5)),
    # Top row (y=100)
    Label('ANTI ICE', 65, 120, text='ANTI ICE', size=4.3),
    KorrySwitch('WING ANTI ICE', 20, 100, text='WING', legends=FAULT_ON, momentary=True),
    KorrySwitch('ENG 1 ANTI ICE', 80, 100, text='ENG 1', legends=FAULT_ON, momentary=True),
    KorrySwitch('ENG 2 ANTI ICE', 110, 100, text='ENG 2', legends=FAULT_ON, momentary=True),
    Label('PROBE_WINDOW', 150, 120, text='PROBE/WINDOW', size=4.3),
    Label('HEAT', 150, 114, text='HEAT', size=4.3),
    KorrySwitch(
        'PROBE/WINDOW HEAT',
        150,
        100,
        text_right='AUTO',
        text_right_direction='ttb',
        legends=(None, 'ON'),
        momentary=True,
    ),
    FlipSwitch(
        'MAN V/S CTL',
        189,
        100,
        text_top_2='MAN V/S CTL',
        text_right_up='UP',
        text_right_down='DN',
        positions=3,
        momentary=True,
    ),
    Label('CABIN_PRESS', 217, 120, text='CABIN PRESS', size=4.3),
    KorrySwitch(
        'MODE SEL',
        218,
        100,
        text='MODE SEL',
        text_right='AUTO',
        text_right_direction='ttb',
        legends=('FAULT', 'MAN'),
        momentary=True,
    ),
    Potentiometer('LDG ELEV', 252, 100, knob='ldg-elev'),
    Label('LDG ELEV LABEL', 252, 120, text='LDG ELEV'),
    *dial('LDG ELEV', 252, 100, LDG_ELEV_SCALE),
    KorrySwitch('DITCHING', 285, 100, text='DITCHING', legends=(None, ('ON', WHITE)), momentary=True, guard='clear'),
    # Middle row (y=55), the titles over its labels; INT LT's a little higher (y=59.5), over its line from SIGNS
    FlipSwitch(
        'STROBE',
        20,
        55,
        text_top_1='STROBE',
        text_top_2='ON',
        text_right='AUTO',
        text_bottom='OFF',
        text_right_direction='ttb',
        positions=3,
    ),
    FlipSwitch('BEACON', 50, 55, text_top_1='BEACON', text_top_2='ON', text_bottom='OFF'),
    Label('EXT_LT', 65, 78.2, text='EXT LT', size=4.3),
    FlipSwitch('EXT LT WING', 80, 55, text_top_1='WING', text_top_2='ON', text_bottom='OFF'),
    FlipSwitch(
        'NAV & LOGO',
        110,
        55,
        text_top_1='NAV & LOGO',
        text_top_2='2',
        text_right='1',
        text_bottom='OFF',
        positions=3,
    ),
    Label('APU', 150, 78.2, text='APU', size=4.3),
    KorrySwitch('APU MASTER SW', 150, 55, text='MASTER SW', legends=FAULT_ON, momentary=True),
    Potentiometer(
        'OVHD INTEG LT',
        187,
        59.5,
        text_top_1='OVHD INTEG LT',
        text_bottom_left='OFF',
        text_bottom_right='BRT',
        knob='integ-lt',
    ),
    FlipSwitch(
        'ICE IND & STBY COMPASS', 220, 59.5, text_top_1='ICE IND &', text_top_2='STBY COMPASS', text_bottom='OFF'
    ),
    Label('INT_LT', 240, 78.2, text='INT LT', size=4.3),
    FlipSwitch(
        'DOME',
        246.5,
        59.5,
        text_top_2='DOME',
        text_right_up='BRT',
        text_right='DIM',
        text_right_down='OFF',
        positions=3,
    ),
    FlipSwitch(
        'ANN LT',
        280,
        59.5,
        text_top_2='ANN LT',
        text_right_up='TEST',
        text_right='BRT',
        text_right_down='DIM',
        positions=3,
    ),
    # Bottom row (y=18)
    FlipSwitch('RUNWAY TURN OFF', 20, 18, text_top_1='RWY TURN OFF', text_top_2='ON', text_bottom='OFF'),
    FlipSwitch('LAND L', 47, 18, text_top_2='L', positions=3),
    Label('LAND', 65, 35.5, text='LAND'),
    FlipSwitch('LAND R', 83, 18, text_top_2='R', positions=3),
    # LAND positions, between the two switches: RETRACT under their rings
    Label('LAND ON', 65, 30, text='ON'),
    Label('LAND OFF', 65, 18, text='OFF'),
    Label('LAND RETRACT', 65, 5, text='RETRACT'),
    FlipSwitch(
        'NOSE', 108, 18, text_top_2='NOSE', text_right_up='TO', text_right='TAXI', text_right_down='OFF', positions=3
    ),
    KorrySwitch('APU START', 150, 18, text='START', legends=('AVAIL', 'ON'), momentary=True),
    FlipSwitch('SEAT BELTS', 190, 18, text_top_1='SEAT BELTS', text_top_2='ON', text_bottom='OFF'),
    FlipSwitch(
        'NO SMOKING',
        220,
        18,
        text_top_1='NO SMOKING',
        text_top_2='ON',
        text_right='AUTO',
        text_bottom='OFF',
        text_right_direction='ttb',
        positions=3,
    ),
    Label('SIGNS', 244, 37.7, text='SIGNS', size=4.3),
    KorryLight('EMER EXIT LT LIGHT', 250, 18, legends=(None, ('OFF', AMBER))),
    Label('EMER_EXT_LT_LABEL', 265, 33, text='EMER EXIT LT'),
    FlipSwitch('EMER EXIT LT', 280, 18, text_right_up='ON', text_right='ARM', text_right_down='OFF', positions=3),
]


PANEL = Panel(
    project='a320-overhead-lights',
    title='A320 overhead lights panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    # Integral lighting: 8 strings of 4 LEDs on 12 V
    backlight=Backlight(),
)
