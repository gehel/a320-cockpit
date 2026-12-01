"""EVAC, EMER ELEC PWR, GPWS and RCDR: the middle of the overhead panel's left lane, stacked into one panel.

As in the A320, top to bottom. Laid out after the aviationhunt.com reference
pictures (a320-evacuation-panel, a320-emergency-electric-power-panel,
a320-gpws-control-panel, a320-voice-recorder-panel), on the side lanes' grid
(see panel.overhead.side), with a little more room between the sections for
the board's I/O map. The guarded pushbuttons are plain Korrys, and the
round pushbuttons (HORN SHUT OFF, the tests, CVR ERASE) Korrys without lights.
"""

from panel.commons import Component, FlipSwitch, KorrySwitch, Line
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import KORRY, ROW, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 160

FAULT_OFF = ('FAULT', 'OFF')
PLAIN = (None, None)
SECTION = ROW + 2
EVAC_TOP = panel_y
EMER_ELEC_TOP = EVAC_TOP - SECTION - 8  # the toggle switch's labels take more room than a Korry's
GPWS_TOP = EMER_ELEC_TOP - SECTION
RCDR_TOP = GPWS_TOP - SECTION

evac = columns(3)
emer_elec = columns(4)
gpws = columns(5)
rcdr = columns(3)

components: list[Component] = [
    # EVAC
    title('EVAC TITLE', 'EVAC', EVAC_TOP),
    KorrySwitch('EVAC COMMAND', evac[0], EVAC_TOP - 24, text='COMMAND', legends=('EVAC', 'ON')),
    KorrySwitch('HORN SHUT OFF', evac[1], EVAC_TOP - 24, text='HORN SHUT OFF', legends=PLAIN),
    FlipSwitch('CAPT & PURS', evac[2], EVAC_TOP - 24, text_top_2='CAPT & PURS', text_bottom='CAPT'),
    separator('EVAC LINE', EMER_ELEC_TOP),
    # EMER ELEC PWR
    title('EMER ELEC TITLE', 'EMER ELEC PWR', EMER_ELEC_TOP),
    KorrySwitch('EMER GEN TEST', emer_elec[0], EMER_ELEC_TOP - KORRY, text='EMER GEN TEST', legends=PLAIN),
    Line('EMER ELEC SEPARATOR', (49, EMER_ELEC_TOP - 30), (49, EMER_ELEC_TOP - 12)),
    KorrySwitch('GEN 1 LINE', emer_elec[1], EMER_ELEC_TOP - KORRY, text='GEN 1 LINE', legends=('SMOKE', 'OFF')),
    KorrySwitch('RAT & EMER GEN', emer_elec[2], EMER_ELEC_TOP - KORRY, text='RAT & EMER GEN', legends=('FAULT', None)),
    KorrySwitch(
        'EMER ELEC MAN ON',
        emer_elec[3],
        EMER_ELEC_TOP - KORRY,
        text='MAN ON',
        text_right='AUTO',
        text_right_direction='ttb',
        legends=PLAIN,
    ),
    separator('EMER ELEC LINE', GPWS_TOP),
    # GPWS
    title('GPWS TITLE', 'GPWS', GPWS_TOP),
    KorrySwitch('GPWS TERR', gpws[0], GPWS_TOP - KORRY, text='TERR', legends=FAULT_OFF),
    Line('GPWS SEPARATOR', (36, GPWS_TOP - 30), (36, GPWS_TOP - 12)),
    KorrySwitch('GPWS SYS', gpws[1], GPWS_TOP - KORRY, text='SYS', legends=FAULT_OFF),
    KorrySwitch('G/S MODE', gpws[2], GPWS_TOP - KORRY, text='G/S MODE', legends=(None, 'OFF')),
    KorrySwitch('FLAP MODE', gpws[3], GPWS_TOP - KORRY, text='FLAP MODE', legends=(None, 'OFF')),
    KorrySwitch('LDG FLAP 3', gpws[4], GPWS_TOP - KORRY, text='LDG FLAP 3', legends=(None, 'ON')),
    separator('GPWS LINE', RCDR_TOP),
    # RCDR
    title('RCDR TITLE', 'RCDR', RCDR_TOP),
    KorrySwitch(
        'GND CTL',
        rcdr[0],
        RCDR_TOP - KORRY,
        text='GND CTL',
        text_right='AUTO',
        text_right_direction='ttb',
        legends=(None, 'ON'),
    ),
    KorrySwitch('CVR ERASE', rcdr[1], RCDR_TOP - KORRY, text='CVR ERASE', legends=PLAIN),
    KorrySwitch('CVR TEST', rcdr[2], RCDR_TOP - KORRY, text='CVR TEST', legends=PLAIN),
]

PANEL = Panel(
    project='a320-overhead-gpws',
    title='A320 overhead EVAC, EMER ELEC PWR, GPWS and RCDR panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
