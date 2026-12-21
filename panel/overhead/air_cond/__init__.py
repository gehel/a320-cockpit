"""AIR COND: the overhead panel's air conditioning panel, 310 mm wide.

Positions are measured on the reference picture
(https://www.aviationhunt.com/a320-air-cond-control-panel/, 820 x 295 px)
and scaled to the panel's width: x = px * 310 / 820, y = (295 - py) * 310 / 820.
The green synoptic (air ducts and flow arrows) is drawn with raised lines.
"""

from panel.commons import (
    WHITE,
    Arc,
    Arrow,
    Component,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    Potentiometer,
    RotarySelector,
)
from panel.commons.controller import HOLE_SPAN
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.center import side_names

panel_x = 310
panel_y = 112

FAULT_OFF = ('FAULT', 'OFF')

# Synoptic levels: the mixer line under the temperature knobs, the bleed duct, the brackets over the bottom labels,
# their ends turned down BRACKET_END, and the labels' centers, under the brackets' ends
MIXER = 61.7
DUCT = 46.9
BRACKET = 38.1
BRACKET_END = 1.5
LABELS = 33.6
# Columns
PACK_1 = 64.9
RAM_AIR = 114.3
GND_HP = 134.5
APU_BLEED = 156.6
X_BLEED = 202.9
PACK_2 = 244.8


def zone(id: str, x: float) -> list[Component]:
    """A zone temperature knob (COLD to HOT), its boxed title, and its line down to the mixer line."""
    return [
        Potentiometer(id, x, 81.3, text_bottom_left='COLD', text_bottom_right='HOT', knob='temperature'),
        box(f'{id} BOX', x, 104.1, 26, 7.6),
        Label(f'{id} TITLE', x, 104.1, text=id),
        Line(f'{id} INDEX', (x, 100.3), (x, 93)),
        Line(f'{id} OUTLET', (x, 72), (x, MIXER)),
    ]


def box(id: str, x: float, y: float, width: float, height: float) -> Polyline:
    """A rectangle centered on (x, y)."""
    left, right, bottom, top = x - width / 2, x + width / 2, y - height / 2, y + height / 2
    return Polyline(id, [(left, bottom), (right, bottom), (right, top), (left, top)], closed=True)


def bracket(id: str, left: float, right: float) -> Polyline:
    """The bracket over a bottom row label, its ends turned down."""
    return Polyline(
        id, [(left, BRACKET - BRACKET_END), (left, BRACKET), (right, BRACKET), (right, BRACKET - BRACKET_END)]
    )


def bleed(id: str, x: float, left: float, right: float, label: str) -> list[Component]:
    """A bleed source under the duct: its labeled bracket and an arrow up into the duct."""
    return [
        bracket(f'{id} BRACKET', left, right),
        Label(f'{id} LABEL', x, LABELS, text=label),
        Arrow(f'{id} ARROW', (x, BRACKET), (x, 42.8)),
        Line(f'{id} INLET', (x, 42.8), (x, DUCT)),
    ]


def start(id: str, x: float) -> list[Component]:
    """Air to an engine start: an arrow down from the duct."""
    return [
        Arrow(f'{id} ARROW', (x, DUCT), (x, 41.6)),
        Label(f'{id} LABEL', x, 36.9, text='START'),
    ]


components: list[Component] = [
    *side_names('AIR COND', (9.5, 57), (300.5, 57)),
    # Top row
    RotarySelector('PACK FLOW', 30.2, 84.3, ['LO', 'NORM', 'HI'], text='PACK FLOW', span=130),
    *zone('COCKPIT', 108.6),
    *zone('FWD CABIN', 155.9),
    *zone('AFT CABIN', X_BLEED),
    Label('HOT AIR LABEL', 270.3, 98.3, text='HOT AIR'),
    KorrySwitch('HOT AIR', 270.3, 79.4, legends=FAULT_OFF, momentary=True),
    # Packs
    Label('PACK 1 LABEL', 32.1, 63.1, text='PACK 1'),
    KorrySwitch('PACK 1', 32.1, 50.3, legends=FAULT_OFF, momentary=True),
    Label('PACK 2 LABEL', 280.5, 63.1, text='PACK 2'),
    KorrySwitch('PACK 2', 280.5, 51, legends=FAULT_OFF, momentary=True),
    # Synoptic: mixer line, packs, bleed duct
    Line('MIXER', (PACK_1, MIXER), (PACK_2, MIXER)),
    box('PACK 1 BOX', PACK_1, 53.3, 23.3, 7.6),
    Label('PACK 1 TITLE', PACK_1, 53.3, text='PACK 1'),
    Line('PACK 1 OUTLET', (PACK_1, MIXER), (PACK_1, 57.1)),
    Line('PACK 1 INLET', (PACK_1, 49.5), (PACK_1, DUCT)),
    box('PACK 2 BOX', PACK_2, 53.3, 23.3, 7.6),
    Label('PACK 2 TITLE', PACK_2, 53.3, text='PACK 2'),
    Line('PACK 2 OUTLET', (PACK_2, MIXER), (PACK_2, 57.1)),
    Line('PACK 2 INLET', (PACK_2, 49.5), (PACK_2, DUCT)),
    Line('DUCT LEFT', (PACK_1, DUCT), (RAM_AIR - 5.3, DUCT)),
    Arc('DUCT HOP', (RAM_AIR, DUCT), 5.3, start=0, angle=180),
    Line('DUCT CENTER', (RAM_AIR + 5.3, DUCT), (X_BLEED - 4.8, DUCT)),
    Arc('X BLEED VALVE', (X_BLEED, DUCT), 4.8),
    Line('DUCT RIGHT', (X_BLEED + 4.8, DUCT), (PACK_2, DUCT)),
    Label('X BLEED TITLE', X_BLEED, 54.8, text='X BLEED'),
    # Ram air, under the duct and into the mixer line
    bracket('RAM AIR BRACKET', 102.3, 126.3),
    Label('RAM AIR LABEL', RAM_AIR, LABELS, text='RAM AIR'),
    Arrow('RAM AIR ARROW', (RAM_AIR, BRACKET + 4.1), (RAM_AIR, 56.7)),
    Line('RAM AIR OUTLET', (RAM_AIR, 56.7), (RAM_AIR, MIXER)),
    Line('RAM AIR INLET', (RAM_AIR, BRACKET), (RAM_AIR, BRACKET + 4.1)),
    # Bleed sources and engine starts
    *bleed('ENG 1 BLEED', PACK_1, 52.7, 78.4, 'ENG 1 BLEED'),
    *start('START 1', 88.6),
    *bleed('GND HP', GND_HP, 126, 142.6, 'GND HP'),
    *bleed('APU BLEED', APU_BLEED, 144.9, 168.9, 'APU BLEED'),
    *start('START 2', 220.1),
    *bleed('ENG 2 BLEED', PACK_2, 231.2, 257.7, 'ENG 2 BLEED'),
    # Bottom row
    KorrySwitch('ENG 1 BLEED', PACK_1, 20.8, legends=FAULT_OFF, momentary=True),
    KorrySwitch('RAM AIR', RAM_AIR, 20.8, legends=(None, ('ON', WHITE)), momentary=True, guard='clear'),
    KorrySwitch('APU BLEED', APU_BLEED, 20.8, legends=('FAULT', 'ON'), momentary=True),
    RotarySelector('X BLEED', X_BLEED, 20.8, ['SHUT', 'AUTO', 'OPEN'], span=130),
    KorrySwitch('ENG 2 BLEED', PACK_2, 20.8, legends=FAULT_OFF, momentary=True),
]

PANEL = Panel(
    project='a320-overhead-air-cond',
    title='A320 overhead AIR COND panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
    # The controller is fixed behind this panel's board, on standoffs
    carries=HOLE_SPAN,
)
