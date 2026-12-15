"""FLT CTL, EVAC, EMER ELEC PWR and GPWS: the middle of the overhead panel's left lane, stacked into one panel.

As in the MSFS overhead (msfs-overhead.png), top to bottom, on the side lanes'
grid (see panel.overhead.side), with more room between the sections for the
cables' pinouts on the board's back. The round pushbuttons are PushButtons:
HORN SHUT OFF, and under a guard, in a square housing, EMER GEN TEST and MAN ON
(msfs-left-covers-up.png). The other guarded pushbuttons are Korrys.
"""

from panel.commons import RED, WHITE, Component, FlipSwitch, KorryLight, KorrySwitch, Line, PushButton
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import FLT_CTL, GRID, KORRY, ROW, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 172

FAULT_OFF = ('FAULT', 'OFF')
SECTION = ROW + 5
FLT_CTL_TOP = panel_y
EVAC_TOP = FLT_CTL_TOP - SECTION - 1  # room for the board's screw between FAC 1 and the line under it
EMER_ELEC_TOP = EVAC_TOP - SECTION - 7  # the toggle switch's labels take more room than a Korry's
GPWS_TOP = EMER_ELEC_TOP - SECTION
GPWS_ROW = GPWS_TOP - KORRY - 1  # room for the board's screws between the labels and the line over them

evac = GRID[1:]
gpws = columns(5)

components: list[Component] = [
    # FLT CTL, the captain's side: on the right, under the first officer's three last
    title('FLT CTL TITLE', 'FLT CTL', FLT_CTL_TOP),
    *[
        KorrySwitch(computer, x, FLT_CTL_TOP - KORRY, text=computer, legends=FAULT_OFF, momentary=True)
        for computer, x in zip(('ELAC 1', 'SEC 1', 'FAC 1'), FLT_CTL[1:], strict=True)
    ],
    separator('FLT CTL LINE', EVAC_TOP),
    # EVAC, its name over HORN SHUT OFF
    title('EVAC TITLE', 'EVAC', EVAC_TOP, x=evac[1]),
    KorrySwitch(
        'EVAC COMMAND',
        evac[0],
        EVAC_TOP - 24,
        text='COMMAND',
        legends=('EVAC', ('ON', WHITE)),
        momentary=True,
        guard='clear',
    ),
    PushButton('HORN SHUT OFF', evac[1], EVAC_TOP - 24, text='HORN SHUT OFF'),
    FlipSwitch('CAPT & PURS', evac[2], EVAC_TOP - 24, text_top_2='CAPT & PURS', text_bottom='CAPT'),
    separator('EVAC LINE', EMER_ELEC_TOP),
    # EMER ELEC PWR
    title('EMER ELEC TITLE', 'EMER ELEC PWR', EMER_ELEC_TOP),
    PushButton('EMER GEN TEST', GRID[0], EMER_ELEC_TOP - KORRY, text='EMER GEN TEST', guard='black'),
    Line('EMER ELEC SEPARATOR', (43, EMER_ELEC_TOP - 30), (43, EMER_ELEC_TOP - 12)),  # past EMER GEN TEST
    KorrySwitch(
        'GEN 1 LINE', GRID[1], EMER_ELEC_TOP - KORRY, text='GEN 1 LINE', legends=('SMOKE', 'OFF'), momentary=True
    ),
    KorryLight('RAT & EMER GEN', GRID[2], EMER_ELEC_TOP - KORRY, text='RAT & EMER GEN', legends=(('FAULT', RED), None)),
    PushButton(
        'EMER ELEC MAN ON',
        GRID[3],
        EMER_ELEC_TOP - KORRY,
        text='MAN ON',
        text_right='AUTO',
        text_right_direction='ttb',
        guard='red',
    ),
    separator('EMER ELEC LINE', GPWS_TOP),
    # GPWS
    title('GPWS TITLE', 'GPWS', GPWS_TOP),
    KorrySwitch('GPWS TERR', gpws[0], GPWS_ROW, text='TERR', legends=FAULT_OFF, momentary=True),
    Line('GPWS SEPARATOR', (36, GPWS_ROW - 8), (36, GPWS_ROW + 10)),
    KorrySwitch('GPWS SYS', gpws[1], GPWS_ROW, text='SYS', legends=FAULT_OFF, momentary=True),
    KorrySwitch('G/S MODE', gpws[2], GPWS_ROW, text='G/S MODE', legends=(None, 'OFF'), momentary=True),
    KorrySwitch('FLAP MODE', gpws[3], GPWS_ROW, text='FLAP MODE', legends=(None, 'OFF'), momentary=True),
    KorrySwitch('LDG FLAP 3', gpws[4], GPWS_ROW, text='LDG FLAP 3', legends=(None, ('ON', WHITE)), momentary=True),
]

PANEL = Panel(
    project='a320-overhead-gpws',
    title='A320 overhead FLT CTL, EVAC, EMER ELEC PWR and GPWS panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
