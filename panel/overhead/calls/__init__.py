"""OXYGEN, CALLS, RAIN RPLNT and WIPER: the bottom of the overhead panel's left lane, stacked into one panel.

As in the A320, top to bottom, the captain's RAIN RPLNT and WIPER side by
side. Laid out after the aviationhunt.com reference pictures
(a320-oxygen-control-panel, a320-calls-panel, a320-wiper-panel), on the side
lanes' grid (see panel.overhead.side). The guarded pushbuttons are plain
Korrys, the round pushbuttons Korrys without lights, and the PASSENGER light a
Korry.
"""

from panel.commons import Component, KorrySwitch, Line, RotarySelector
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import KORRY, ROW, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 116

PLAIN = (None, None)
OXYGEN_TOP = panel_y
CALLS_TOP = OXYGEN_TOP - ROW
WIPER_TOP = CALLS_TOP - ROW
WIPER_ROW = WIPER_TOP - 26  # the selector's position labels take more room than a Korry's

oxygen = columns(3)
calls = columns(4)

components: list[Component] = [
    # OXYGEN
    title('OXYGEN TITLE', 'OXYGEN', OXYGEN_TOP),
    KorrySwitch(
        'MASK MAN ON',
        oxygen[0],
        OXYGEN_TOP - KORRY,
        text='MASK MAN ON',
        text_right='AUTO',
        text_right_direction='ttb',
        legends=PLAIN,
    ),
    KorrySwitch('PASSENGER', oxygen[1], OXYGEN_TOP - KORRY, text='PASSENGER', legends=('SYS ON', None)),
    Line('OXYGEN SEPARATOR', (88, OXYGEN_TOP - 30), (88, OXYGEN_TOP - 12)),
    KorrySwitch('CREW SUPPLY', oxygen[2], OXYGEN_TOP - KORRY, text='CREW SUPPLY', legends=(None, 'OFF')),
    separator('OXYGEN LINE', CALLS_TOP),
    # CALLS
    title('CALLS TITLE', 'CALLS', CALLS_TOP),
    *[
        KorrySwitch(f'CALLS {call}', x, CALLS_TOP - KORRY, text=call, legends=PLAIN)
        for call, x in zip(('MECH', 'FWD', 'AFT'), calls, strict=False)
    ],
    KorrySwitch('CALLS EMER', calls[3], CALLS_TOP - KORRY, text='EMER', legends=('CALL', 'ON')),
    separator('CALLS LINE', WIPER_TOP),
    # The captain's RAIN RPLNT and WIPER
    title('RAIN RPLNT TITLE', 'RAIN RPLNT', WIPER_TOP, x=45),
    KorrySwitch('CAPT RAIN RPLNT', 45, WIPER_ROW, legends=PLAIN),
    title('WIPER TITLE', 'WIPER', WIPER_TOP, x=105),
    RotarySelector('CAPT WIPER', 105, WIPER_ROW, ['OFF', 'SLOW', 'FAST']),
]

PANEL = Panel(
    project='a320-overhead-calls',
    title='A320 overhead OXYGEN, CALLS and WIPER panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
