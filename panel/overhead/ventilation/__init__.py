"""VENTILATION, ENG and WIPER: the bottom of the overhead panel's right lane, stacked into one panel.

As in the MSFS overhead (msfs-overhead.png), top to bottom: VENTILATION; ENG,
its MAN START pushbuttons on its left half and the right half empty past a
line; and the first officer's WIPER and RAIN RPLNT side by side. On the side
lanes' grid (see panel.overhead.side), with a little more room between the
sections for the board's I/O map. The guarded pushbuttons are Korrys under guards,
and the round RAIN RPLNT pushbutton a PushButton.
"""

from panel.commons import Component, KorrySwitch, Label, Line, Polyline, PushButton, RotarySelector
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import GRID, KORRY, ROW, WIDTH, separator, title

panel_x = WIDTH
panel_y = 120

FAULT_OVRD = ('FAULT', 'OVRD')
SECTION = ROW + 2  # a little more room than the grid's, for the board's I/O map
VENTILATION_TOP = panel_y
ENG_TOP = VENTILATION_TOP - SECTION
WIPER_TOP = ENG_TOP - SECTION
WIPER_ROW = WIPER_TOP - 26  # the selector's position labels take more room than a Korry's

eng = GRID[:2]
MAN_START = (eng[0] + eng[1]) / 2, ENG_TOP - 7.3  # over the engines' numbers, between the ends of a bracket
ENG_SEPARATOR = WIDTH / 2 + 1  # clear of ENG 2's guard
WIPER = 45
RAIN_RPLNT = GRID[2]

components: list[Component] = [
    # VENTILATION
    title('VENTILATION TITLE', 'VENTILATION', VENTILATION_TOP),
    KorrySwitch('BLOWER', GRID[0], VENTILATION_TOP - KORRY, text='BLOWER', legends=FAULT_OVRD, momentary=True),
    KorrySwitch('EXTRACT', GRID[1], VENTILATION_TOP - KORRY, text='EXTRACT', legends=FAULT_OVRD, momentary=True),
    Line('VENTILATION SEPARATOR', (110, VENTILATION_TOP - 30), (110, VENTILATION_TOP - 12)),
    KorrySwitch('CAB FANS', GRID[3], VENTILATION_TOP - KORRY, text='CAB FANS', legends=(None, 'OFF'), momentary=True),
    separator('VENTILATION LINE', ENG_TOP),
    # ENG MAN START: its name over the line between the pushbuttons and the empty right half
    title('ENG TITLE', 'ENG', ENG_TOP, x=ENG_SEPARATOR),
    Line('ENG SEPARATOR', (ENG_SEPARATOR, ENG_TOP - 9), (ENG_SEPARATOR, ENG_TOP - 33)),
    *[
        KorrySwitch(
            f'ENG {n} MAN START', x, ENG_TOP - KORRY, text=str(n), legends=(None, 'ON'), momentary=True, guard='clear'
        )
        for n, x in zip((1, 2), eng, strict=True)
    ],
    Label('MAN START', *MAN_START, text='MAN START'),
    Polyline(
        'MAN START 1',
        [(eng[0] - 9, MAN_START[1] - 2.5), (eng[0] - 9, MAN_START[1]), (MAN_START[0] - 13, MAN_START[1])],
    ),
    Polyline(
        'MAN START 2',
        [(MAN_START[0] + 13, MAN_START[1]), (eng[1] + 9, MAN_START[1]), (eng[1] + 9, MAN_START[1] - 2.5)],
    ),
    separator('ENG LINE', WIPER_TOP),
    # The first officer's WIPER and RAIN RPLNT
    title('WIPER TITLE', 'WIPER', WIPER_TOP, x=WIPER),
    RotarySelector('F/O WIPER', WIPER, WIPER_ROW, ['OFF', 'SLOW', 'FAST']),
    title('RAIN RPLNT TITLE', 'RAIN RPLNT', WIPER_TOP, x=RAIN_RPLNT),
    PushButton('F/O RAIN RPLNT', RAIN_RPLNT, WIPER_ROW),
]

PANEL = Panel(
    project='a320-overhead-ventilation',
    title='A320 overhead VENTILATION, ENG and WIPER panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
