"""FLT CTL, CARGO SMOKE, VENTILATION, ENG and WIPER: the overhead panel's right lane, stacked into one panel.

As in the A320, top to bottom (the 3rd audio control panel above it is still
to do), the first officer's WIPER and RAIN RPLNT side by side. Laid out after
the aviationhunt.com reference pictures (a320-flight-control-panel,
a320-cargo-smoke-panel, a320-ventilation-control-panel,
a320-engine-manual-start-panel, a320-wiper-panel), on the side lanes' grid
(see panel.overhead.side), with a little more room between the sections for
the board's I/O map. The guarded pushbuttons are plain Korrys, the TEST
pushbutton a Korry without lights, and the SMOKE lights Korrys.
"""

from panel.commons import Component, KorrySwitch, Label, Line, Polyline, RotarySelector
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import KORRY, ROW, WIDTH, columns, separator, title

panel_x = WIDTH
panel_y = 196

FAULT_OFF = ('FAULT', 'OFF')
FAULT_OVRD = ('FAULT', 'OVRD')
PLAIN = (None, None)
SECTION = ROW + 2  # a little more room than the grid's, for the board's I/O map
FLT_CTL_TOP = panel_y
CARGO_SMOKE_TOP = FLT_CTL_TOP - SECTION
VENTILATION_TOP = CARGO_SMOKE_TOP - SECTION
ENG_TOP = VENTILATION_TOP - SECTION
WIPER_TOP = ENG_TOP - SECTION
WIPER_ROW = WIPER_TOP - 26  # the selector's position labels take more room than a Korry's

cargo = columns(5)
eng = columns(2)
MAN_START = ENG_TOP - KORRY + 11.5  # MAN START, between the engines' numbers

components: list[Component] = [
    # FLT CTL, the first officer's side
    title('FLT CTL TITLE', 'FLT CTL', FLT_CTL_TOP),
    *[
        KorrySwitch(computer, x, FLT_CTL_TOP - KORRY, text=computer, legends=FAULT_OFF)
        for computer, x in zip(('ELAC 2', 'SEC 2', 'SEC 3', 'FAC 2'), columns(4), strict=True)
    ],
    separator('FLT CTL LINE', CARGO_SMOKE_TOP),
    # CARGO SMOKE: the agent's discharge pushbuttons each side, the compartments' lights and the test between
    title('CARGO SMOKE TITLE', 'CARGO SMOKE', CARGO_SMOKE_TOP),
    KorrySwitch('CARGO DISCH FWD', cargo[0], CARGO_SMOKE_TOP - KORRY, text='DISCH', legends=PLAIN),
    KorrySwitch('CARGO SMOKE FWD', cargo[1], CARGO_SMOKE_TOP - KORRY, text='FWD', legends=('SMOKE', 'DISCH')),
    KorrySwitch('CARGO SMOKE TEST', cargo[2], CARGO_SMOKE_TOP - KORRY, text='TEST', legends=PLAIN),
    KorrySwitch('CARGO SMOKE AFT', cargo[3], CARGO_SMOKE_TOP - KORRY, text='AFT', legends=('SMOKE', 'DISCH')),
    KorrySwitch('CARGO DISCH AFT', cargo[4], CARGO_SMOKE_TOP - KORRY, text='DISCH', legends=PLAIN),
    separator('CARGO SMOKE LINE', VENTILATION_TOP),
    # VENTILATION
    title('VENTILATION TITLE', 'VENTILATION', VENTILATION_TOP),
    *[
        KorrySwitch(
            fan,
            x,
            VENTILATION_TOP - KORRY,
            text=fan,
            text_right='AUTO',
            text_right_direction='ttb',
            legends=FAULT_OVRD,
        )
        for fan, x in (('BLOWER', 34), ('EXTRACT', 66))
    ],
    Line('VENTILATION SEPARATOR', (92, VENTILATION_TOP - 30), (92, VENTILATION_TOP - 12)),
    KorrySwitch('CAB FANS', 114, VENTILATION_TOP - KORRY, text='CAB FANS', legends=(None, 'OFF')),
    separator('VENTILATION LINE', ENG_TOP),
    # ENG MAN START
    title('ENG TITLE', 'ENG', ENG_TOP),
    *[
        KorrySwitch(f'ENG {n} MAN START', x, ENG_TOP - KORRY, text=str(n), legends=(None, 'ON'))
        for n, x in zip((1, 2), eng, strict=True)
    ],
    Label('MAN START', WIDTH / 2, MAN_START, text='MAN START'),
    Polyline('MAN START 1', [(eng[0] - 12, MAN_START - 2.5), (eng[0] - 12, MAN_START), (eng[0] - 3, MAN_START)]),
    Polyline('MAN START 2', [(eng[1] + 3, MAN_START), (eng[1] + 12, MAN_START), (eng[1] + 12, MAN_START - 2.5)]),
    separator('ENG LINE', WIPER_TOP),
    # The first officer's WIPER and RAIN RPLNT
    title('WIPER TITLE', 'WIPER', WIPER_TOP, x=45),
    RotarySelector('F/O WIPER', 45, WIPER_ROW, ['OFF', 'SLOW', 'FAST']),
    title('RAIN RPLNT TITLE', 'RAIN RPLNT', WIPER_TOP, x=105),
    KorrySwitch('F/O RAIN RPLNT', 105, WIPER_ROW, legends=PLAIN),
]

PANEL = Panel(
    project='a320-overhead-cargo-smoke',
    title='A320 overhead FLT CTL, CARGO SMOKE, VENTILATION, ENG and WIPER panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
