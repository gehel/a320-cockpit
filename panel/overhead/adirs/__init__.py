"""COCKPIT DOOR VIDEO and ADIRS: the top of the overhead panel's left lane, stacked into one panel.

As in the MSFS overhead (msfs-overhead.png): the COCKPIT DOOR VIDEO
pushbutton, on the right; the ADIRS panel (its ON BAT light, then IR 1, 3 and
2, their mode selectors and ADR 1, 3 and 2, in three columns); and a blank
strip, which leaves the board room for its I/O map. Laid out on the side
lanes' grid (see panel.overhead.side).
"""

from panel.commons import Component, KorryLight, KorrySwitch, Label, Line, RotarySelector
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import KORRY, ROW, UPPER_LABEL, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 187

FAULT_OFF = ('FAULT', 'OFF')
DOOR_VIDEO_TOP = panel_y
ADIRS_TOP = DOOR_VIDEO_TOP - ROW
BLANK_TOP = ADIRS_TOP - 121
# IR 1, 3 and 2, left to right, as their ADRs and mode selectors: 45 mm apart, for the selectors' position labels
IRS = list(zip((1, 3, 2), columns(3, 45), strict=True))
DOOR_VIDEO = IRS[-1][1]  # over IR 2

components: list[Component] = [
    # COCKPIT DOOR VIDEO: its name on two lines, a line on its left
    KorrySwitch(
        'COCKPIT DOOR VIDEO',
        DOOR_VIDEO,
        DOOR_VIDEO_TOP - KORRY,
        text='DOOR VIDEO',
        legends=(None, 'OFF'),
        momentary=True,
    ),
    Label('COCKPIT DOOR VIDEO LABEL', DOOR_VIDEO, DOOR_VIDEO_TOP - KORRY + UPPER_LABEL, text='COCKPIT'),
    Line('COCKPIT DOOR VIDEO BAR', (DOOR_VIDEO - 15, DOOR_VIDEO_TOP - 4), (DOOR_VIDEO - 15, DOOR_VIDEO_TOP - 31)),
    separator('DOOR VIDEO LINE', ADIRS_TOP),
    # ADIRS
    title('ADIRS TITLE', 'ADIRS', ADIRS_TOP),
    KorryLight('ON BAT', WIDTH / 2, ADIRS_TOP - KORRY, legends=('ON BAT', None)),
    *[KorrySwitch(f'IR {n}', x, ADIRS_TOP - 50, text=f'IR{n}', legends=FAULT_OFF, momentary=True) for n, x in IRS],
    *[RotarySelector(f'IR {n} MODE', x, ADIRS_TOP - 80, ['OFF', 'NAV', 'ATT']) for n, x in IRS],
    *[KorrySwitch(f'ADR {n}', x, ADIRS_TOP - 107, text=f'ADR{n}', legends=FAULT_OFF, momentary=True) for n, x in IRS],
    separator('ADIRS LINE', BLANK_TOP),
]

PANEL = Panel(
    project='a320-overhead-adirs',
    title='A320 overhead COCKPIT DOOR VIDEO and ADIRS panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
