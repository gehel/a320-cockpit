"""Overhead lights panel: anti-ice, cabin pressure, exterior and interior lights, APU and signs."""

import math
from collections.abc import Mapping

from panel.commons import AMBER, WHITE, Component, FlipSwitch, KorryLight, KorrySwitch, Label, Line, Potentiometer
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel

panel_x = 310
panel_y = 130

FAULT_ON = ('FAULT', 'ON')


def dial(id: str, x: float, y: float, marks: Mapping[str, float], radius: float = 13.5) -> list[Component]:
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
    Line('L1', (5, panel_y - 25), (5, 25)),
    Line('L2', (panel_x - 5, panel_y - 25), (panel_x - 5, 25)),
    Line('L3', (35, 110), (35, 90)),
    Line('L4', (65, 110), (65, 90)),
    Line('L5', (125, 110), (125, 90)),
    Line('L6', (175, 110), (175, 90)),
    Line('L7', (10, 83), (panel_x - 10, 83)),
    Line('L8', (132, 80), (132, 5)),
    Line('L9', (168, 80), (168, 5)),
    Line('L10', (37, 37), (58, 37)),
    Line('L11', (37, 37), (37, 35)),
    Line('L12', (72, 37), (93, 37)),
    Line('L13', (93, 37), (93, 35)),
    Line('L14', (175, 43), (panel_x - 10, 43)),
    Line('L15', (237, 35), (237, 5)),
    # Top row (y=100)
    Label('ANTI ICE', 65, 120, text='ANTI ICE', size=3),
    KorrySwitch('WING ANTI ICE', 20, 100, text='WING', legends=FAULT_ON),
    KorrySwitch('ENG 1 ANTI ICE', 80, 100, text='ENG 1', legends=FAULT_ON),
    KorrySwitch('ENG 2 ANTI ICE', 110, 100, text='ENG 2', legends=FAULT_ON),
    Label('PROBE_WINDOW', 150, 120, text='PROBE/WINDOW', size=3),
    Label('HEAT', 150, 115, text='HEAT', size=3),
    KorrySwitch('PROBE/WINDOW HEAT', 150, 100, text_right='AUTO', text_right_direction='ttb', legends=(None, 'ON')),
    FlipSwitch(
        'MAN V/S CTL',
        190,
        100,
        text_top_1='MAN V/S CTL',
        text_right_up='UP',
        text_right_down='DN',
        positions=3,
        momentary=True,
    ),
    Label('CABIN_PRESS', 220, 120, text='CABIN PRESS', size=3),
    KorrySwitch(
        'MODE SEL', 220, 100, text='MODE SEL', text_right='AUTO', text_right_direction='ttb', legends=('FAULT', 'MAN')
    ),
    Potentiometer('LDG ELEV', 250, 100),
    Label('LDG ELEV LABEL', 250, 120, text='LDG ELEV'),
    *dial('LDG ELEV', 250, 100, LDG_ELEV_SCALE),
    KorrySwitch('DITCHING', 280, 100, text='DITCHING', legends=(None, ('ON', WHITE)), guard='clear'),
    # Middle row (y=60)
    FlipSwitch(
        'STROBE',
        20,
        60,
        text_top_1='STROBE',
        text_top_2='ON',
        text_right='AUTO',
        text_bottom='OFF',
        text_right_direction='ttb',
        positions=3,
    ),
    FlipSwitch('BEACON', 50, 60, text_top_1='BEACON', text_top_2='ON', text_bottom='OFF'),
    Label('EXT_LT', 65, 80, text='EXT LT', size=3),
    FlipSwitch('EXT LT WING', 80, 60, text_top_1='WING', text_top_2='ON', text_bottom='OFF'),
    FlipSwitch(
        'NAV & LOGO',
        110,
        60,
        text_top_1='NAV & LOGO',
        text_top_2='2',
        text_right='1',
        text_bottom='OFF',
        positions=3,
    ),
    Label('APU', 150, 80, text='APU', size=3),
    KorrySwitch('APU MASTER SW', 150, 60, text='MASTER SW', legends=FAULT_ON),
    Potentiometer(
        'OVHD INTEG LT', 190, 60, text_top_1='OVHD INTEG LT', text_bottom_left='OFF', text_bottom_right='BRT'
    ),
    FlipSwitch('ICE IND & STBY COMPASS', 220, 60, text_top_1='ICE IND &', text_top_2='STBY COMPASS', text_bottom='OFF'),
    Label('INT_LT', 235, 80, text='INT LT', size=3),
    FlipSwitch(
        'DOME', 250, 60, text_top_2='DOME', text_right_up='BRT', text_right='DIM', text_right_down='OFF', positions=3
    ),
    FlipSwitch(
        'ANN LT',
        280,
        60,
        text_top_2='ANN LT',
        text_right_up='TEST',
        text_right='BRT',
        text_right_down='DIM',
        positions=3,
    ),
    # Bottom row (y=20)
    FlipSwitch('RUNWAY TURN OFF', 20, 20, text_top_1='RWY TURN OFF', text_top_2='ON', text_bottom='OFF'),
    FlipSwitch('LAND L', 50, 20, text_top_2='L', positions=3),
    Label('LAND', 65, 37, text='LAND'),
    FlipSwitch('LAND R', 80, 20, text_top_2='R', positions=3),
    # LAND positions, between the two switches
    Label('LAND ON', 65, 27, text='ON'),
    Label('LAND OFF', 65, 20, text='OFF'),
    Label('LAND RETRACT', 65, 10, text='RETRACT'),
    FlipSwitch(
        'NOSE', 110, 20, text_top_2='NOSE', text_right_up='TO', text_right='TAXI', text_right_down='OFF', positions=3
    ),
    KorrySwitch('APU START', 150, 20, text='START', legends=('AVAIL', 'ON'), momentary=True),
    FlipSwitch('SEAT BELTS', 190, 20, text_top_1='SEAT BELTS', text_top_2='ON', text_bottom='OFF'),
    FlipSwitch(
        'NO SMOKING',
        220,
        20,
        text_top_1='NO SMOKING',
        text_top_2='ON',
        text_right='AUTO',
        text_bottom='OFF',
        text_right_direction='ttb',
        positions=3,
    ),
    Label('SIGNS', 242, 40, text='SIGNS', size=3),
    KorryLight('EMER EXIT LT LIGHT', 250, 20, legends=(None, ('OFF', AMBER))),
    Label('EMER_EXT_LT_LABEL', 265, 33, text='EMER EXIT LT'),
    FlipSwitch('EMER EXIT LT', 280, 20, text_right_up='ON', text_right='ARM', text_right_down='OFF', positions=3),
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
