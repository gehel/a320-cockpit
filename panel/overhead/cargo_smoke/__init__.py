"""FLT CTL, CARGO HEAT and CARGO SMOKE: the middle of the overhead panel's right lane, stacked into one panel.

As in the MSFS overhead (msfs-overhead.png), top to bottom, under the 3rd
audio control and radio management panels (still to do), on the side lanes'
grid (see panel.overhead.side), with a little more room between the sections
for the board's I/O map.

CARGO HEAT has its controls on its right half, past a line: HOT AIR, AFT ISOL
VALVE and, under them, the AFT compartment's temperature knob. CARGO SMOKE is
the two-agent one: the compartments' SMOKE lights, the TEST pushbutton between
them, two DISCH lights down the middle (DISCH over AGENT 2, then DISCH 1 over
DISCH 2, all amber, as msfs-overhead-lights.png shows them), and low on each
side the compartment's guarded discharge control, AGENT1 or AGENT2. The round
TEST pushbutton is a PushButton, the lights KorryLights, and the discharge
controls momentary three-position toggles: up for AGENT1, down for AGENT2. Their
guards are flat covers hinged at their outer side, notched around the lever
(msfs-cargo-smoke-guards.png): their blocks, either side of the hinge, reach
further down than the toggles' rings, so the panel has room under them.
"""

from panel.commons import (
    AMBER,
    RED,
    Component,
    FlipSwitch,
    KorryLight,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    Potentiometer,
    PushButton,
)
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.side import FLT_CTL, GRID, KORRY, ROW, WIDTH, separator, title

panel_x = WIDTH
panel_y = 202  # room under the discharge toggles for their guards' blocks

FAULT_OFF = ('FAULT', 'OFF')
SECTION = ROW + 2  # a little more room than the grid's, for the board's I/O map
FLT_CTL_TOP = panel_y
CARGO_HEAT_TOP = FLT_CTL_TOP - SECTION
CARGO_SMOKE_TOP = CARGO_HEAT_TOP - 72  # the AFT knob under the Korrys

# CARGO HEAT: the AFT knob between HOT AIR and AFT ISOL VALVE, its name boxed over it
AFT = (GRID[2] + GRID[3]) / 2
AFT_KNOB = CARGO_HEAT_TOP - 56
AFT_BOX = CARGO_HEAT_TOP - 40
# CARGO SMOKE: FWD, the middle and AFT; three rows down the middle
SMOKE = (30, WIDTH / 2, 120)
SMOKE_ROWS = (CARGO_SMOKE_TOP - KORRY, CARGO_SMOKE_TOP - 47, CARGO_SMOKE_TOP - 72)
# Beside each discharge control, up and down: on the forward one's right, as its labels, and mirrored on the aft
# one's left, ending AGENT_X from its center
AGENTS = (('AGENT1', 7.5), ('AGENT2', -7.5))
AGENT_X = 21.2

components: list[Component] = [
    # FLT CTL, the first officer's side
    title('FLT CTL TITLE', 'FLT CTL', FLT_CTL_TOP),
    *[
        KorrySwitch(computer, x, FLT_CTL_TOP - KORRY, text=computer, legends=FAULT_OFF, momentary=True)
        for computer, x in zip(('ELAC 2', 'SEC 2', 'SEC 3', 'FAC 2'), FLT_CTL, strict=True)
    ],
    separator('FLT CTL LINE', CARGO_HEAT_TOP),
    # CARGO HEAT: its name over the line, the controls right of it
    title('CARGO HEAT TITLE', 'CARGO HEAT', CARGO_HEAT_TOP),
    Line('CARGO HEAT SEPARATOR', (WIDTH / 2, CARGO_HEAT_TOP - 9), (WIDTH / 2, CARGO_SMOKE_TOP + 4)),
    KorrySwitch('CARGO HOT AIR', GRID[2], CARGO_HEAT_TOP - KORRY, text='HOT AIR', legends=FAULT_OFF, momentary=True),
    KorrySwitch(
        'AFT ISOL VALVE', GRID[3], CARGO_HEAT_TOP - KORRY, text='AFT ISOL VALVE', legends=FAULT_OFF, momentary=True
    ),
    Polyline(
        'AFT BOX',
        [(AFT - 6, AFT_BOX - 3), (AFT + 6, AFT_BOX - 3), (AFT + 6, AFT_BOX + 3), (AFT - 6, AFT_BOX + 3)],
        closed=True,
    ),
    Label('AFT BOX LABEL', AFT, AFT_BOX, text='AFT'),
    Line('AFT INDEX', (AFT, AFT_BOX - 3), (AFT, AFT_KNOB + 9)),
    Potentiometer(
        'CARGO HEAT AFT', AFT, AFT_KNOB, text_bottom_left='COLD', text_bottom_right='HOT', knob='temperature'
    ),
    separator('CARGO HEAT LINE', CARGO_SMOKE_TOP),
    # CARGO SMOKE
    title('CARGO SMOKE TITLE', 'CARGO SMOKE', CARGO_SMOKE_TOP),
    KorryLight('CARGO SMOKE FWD', SMOKE[0], SMOKE_ROWS[0], text='FWD', legends=(('SMOKE', RED), None)),
    PushButton('CARGO SMOKE TEST', SMOKE[1], SMOKE_ROWS[0], text='TEST'),
    KorryLight('CARGO SMOKE AFT', SMOKE[2], SMOKE_ROWS[0], text='AFT', legends=(('SMOKE', RED), None)),
    KorryLight('CARGO DISCH AGENT 2', SMOKE[1], SMOKE_ROWS[1], legends=('DISCH', ('AGENT 2', AMBER))),
    KorryLight('CARGO DISCH', SMOKE[1], SMOKE_ROWS[2], legends=(('DISCH 1', AMBER), ('DISCH 2', AMBER))),
    FlipSwitch(
        'CARGO FWD DISCH',
        SMOKE[0],
        SMOKE_ROWS[2],
        text_right_up=AGENTS[0][0],
        text_right_down=AGENTS[1][0],
        positions=3,
        momentary=True,
        guard='red',
    ),
    FlipSwitch('CARGO AFT DISCH', SMOKE[2], SMOKE_ROWS[2], positions=3, momentary=True, guard='red', hinge='right'),
    *[Label(f'CARGO AFT DISCH {agent}', SMOKE[2] - AGENT_X, SMOKE_ROWS[2] + dy, text=agent) for agent, dy in AGENTS],
]

PANEL = Panel(
    project='a320-overhead-cargo-smoke',
    title='A320 overhead FLT CTL, CARGO HEAT and CARGO SMOKE panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
