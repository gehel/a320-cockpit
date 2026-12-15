"""RCDR, OXYGEN, CALLS, RAIN RPLNT and WIPER: the bottom of the overhead panel's left lane, stacked into one panel.

As in the MSFS overhead (msfs-overhead.png), top to bottom, the captain's
RAIN RPLNT and WIPER side by side, on the side lanes' grid (see
panel.overhead.side), with more room between the sections for the cables'
pinouts on the board's back. The round pushbuttons are PushButtons: CVR ERASE
and TEST, CALLS, RAIN RPLNT, and under a guard, in a square housing, MASK MAN ON
(msfs-left-covers-up.png). The other guarded pushbuttons are Korrys, and the
PASSENGER light a KorryLight.
"""

from panel.commons import WHITE, Component, KorryLight, KorrySwitch, Label, Line, PushButton, RotarySelector
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import GRID, KORRY, ROW, UPPER_LABEL, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 164

SECTION = ROW + 4
RCDR_TOP = panel_y
OXYGEN_TOP = RCDR_TOP - SECTION
CALLS_TOP = OXYGEN_TOP - SECTION
WIPER_TOP = CALLS_TOP - SECTION
WIPER_ROW = WIPER_TOP - 26  # the selector's position labels take more room than a Korry's

rcdr = GRID[1:]
calls = columns(5)
RAIN_RPLNT = GRID[1]
WIPER = 105

components: list[Component] = [
    # RCDR, its name over CVR ERASE
    title('RCDR TITLE', 'RCDR', RCDR_TOP, x=rcdr[1]),
    KorrySwitch('GND CTL', rcdr[0], RCDR_TOP - KORRY, text='GND CTL', legends=(None, 'ON'), momentary=True),
    PushButton('CVR ERASE', rcdr[1], RCDR_TOP - KORRY, text='CVR ERASE'),
    PushButton('CVR TEST', rcdr[2], RCDR_TOP - KORRY, text='CVR TEST'),
    separator('RCDR LINE', OXYGEN_TOP),
    # OXYGEN, its name over PASSENGER
    title('OXYGEN TITLE', 'OXYGEN', OXYGEN_TOP, x=GRID[2]),
    KorrySwitch(
        'HIGH ALT LANDING',
        GRID[0],
        OXYGEN_TOP - KORRY,
        text='LANDING',
        legends=(None, 'ON'),
        momentary=True,
        guard='red',
    ),
    Label('HIGH ALT LANDING LABEL', GRID[0], OXYGEN_TOP - KORRY + UPPER_LABEL, text='HIGH ALT'),
    PushButton(
        'MASK MAN ON',
        GRID[1],
        OXYGEN_TOP - KORRY,
        text='MASK MAN ON',
        text_right='AUTO',
        text_right_direction='ttb',
        guard='red',
    ),
    KorryLight('PASSENGER', GRID[2], OXYGEN_TOP - KORRY, text='PASSENGER', legends=('SYS ON', None)),
    Line('OXYGEN SEPARATOR', (109, OXYGEN_TOP - 30), (109, OXYGEN_TOP - 12)),
    KorrySwitch('CREW SUPPLY', GRID[3], OXYGEN_TOP - KORRY, text='CREW SUPPLY', legends=(None, 'OFF'), momentary=True),
    separator('OXYGEN LINE', CALLS_TOP),
    # CALLS
    title('CALLS TITLE', 'CALLS', CALLS_TOP),
    *[
        PushButton(f'CALLS {call}', x, CALLS_TOP - KORRY, text=call)
        for call, x in zip(('MECH', 'ALL', 'FWD', 'AFT'), calls, strict=False)
    ],
    KorrySwitch(
        'CALLS EMER',
        calls[4],
        CALLS_TOP - KORRY,
        text='EMER',
        legends=('CALL', ('ON', WHITE)),
        momentary=True,
        guard='clear',
    ),
    separator('CALLS LINE', WIPER_TOP),
    # The captain's RAIN RPLNT and WIPER
    title('RAIN RPLNT TITLE', 'RAIN RPLNT', WIPER_TOP, x=RAIN_RPLNT),
    PushButton('CAPT RAIN RPLNT', RAIN_RPLNT, WIPER_ROW),
    title('WIPER TITLE', 'WIPER', WIPER_TOP, x=WIPER),
    RotarySelector('CAPT WIPER', WIPER, WIPER_ROW, ['OFF', 'SLOW', 'FAST']),
]

PANEL = Panel(
    project='a320-overhead-calls',
    title='A320 overhead RCDR, OXYGEN, CALLS and WIPER panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
