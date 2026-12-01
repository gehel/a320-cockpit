"""ADIRS and FLT CTL: the top of the overhead panel's left lane, stacked into one panel.

As in the A320: the ADIRS panel (its ON BAT light, then IR 1, 3 and 2, their
mode selectors and ADR 1, 3 and 2, in three columns), a blank strip, and the
captain's side FLT CTL panel. The blank strip leaves the board room for its I/O
map. Laid out after the aviationhunt.com reference
pictures (a320-adirs-control-panel, a320-flight-control-panel), on the side
lanes' grid (see panel.overhead.side).
"""

from panel.commons import Component, KorrySwitch, RotarySelector
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import KORRY, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 187

FAULT_OFF = ('FAULT', 'OFF')
ADIRS_TOP = panel_y
BLANK_TOP = ADIRS_TOP - 121
FLT_CTL_TOP = BLANK_TOP - 30
# IR 1, 3 and 2, left to right, as their ADRs and mode selectors: 45 mm apart, for the selectors' position labels
IRS = list(zip((1, 3, 2), columns(3, 45), strict=True))

components: list[Component] = [
    # ADIRS
    title('ADIRS TITLE', 'ADIRS', ADIRS_TOP),
    KorrySwitch('ON BAT', WIDTH / 2, ADIRS_TOP - KORRY, legends=('ON BAT', None)),
    *[KorrySwitch(f'IR {n}', x, ADIRS_TOP - 50, text=f'IR{n}', legends=FAULT_OFF) for n, x in IRS],
    *[RotarySelector(f'IR {n} MODE', x, ADIRS_TOP - 80, ['OFF', 'NAV', 'ATT']) for n, x in IRS],
    *[KorrySwitch(f'ADR {n}', x, ADIRS_TOP - 107, text=f'ADR{n}', legends=FAULT_OFF) for n, x in IRS],
    separator('ADIRS LINE', BLANK_TOP),
    separator('BLANK LINE', FLT_CTL_TOP),
    # FLT CTL, the captain's side
    title('FLT CTL TITLE', 'FLT CTL', FLT_CTL_TOP),
    *[
        KorrySwitch(computer, x, FLT_CTL_TOP - KORRY, text=computer, legends=FAULT_OFF)
        for computer, x in zip(('ELAC 1', 'SEC 1', 'FAC 1'), columns(3), strict=True)
    ],
]

PANEL = Panel(
    project='a320-overhead-adirs',
    title='A320 overhead ADIRS and FLT CTL panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
