"""The overhead's panels, lane by lane: each lane a stack on its own two rails, built and planned.

As in the A320, the forward overhead has three lanes side by side: the center
one, where our panels are, and a narrower one each side. The aft overhead's
panels go above the center lane, on its rails.

The built panels are the described ones. The others are planned: what each of
their rows of controls will hold, counted on the aviationhunt.com reference
pages (see TODO.md), and an estimated size, from the lights panel, our densest:
each row as tall as one of its three, and a side lane as wide as the most
controls in a side panel's row, at its pitch.

`python -m panel.overhead` draws them to overview.svg.
"""

from pathlib import Path

from panel.commons.overview import Overview, PlannedPanel, Section, Stack
from panel.overhead import air_cond, elec, fire_hyd_fuel, lights

OVERVIEW = Path(__file__).resolve().parent / 'overview.svg'

# The lights panel: 3 rows of controls, 30 mm apart in a row, the first 20 mm in from the side
LIGHTS_ROWS = 3
ROW_HEIGHT = lights.PANEL.height / LIGHTS_ROWS
PITCH = 30
SIDE = 20
CENTER_WIDTH = lights.PANEL.width
SIDE_CONTROLS = 5  # the most in a side panel's row: GPWS, CARGO SMOKE
SIDE_WIDTH = (SIDE_CONTROLS - 1) * PITCH + 2 * SIDE


def planned(title: str, rows: list[str], controls: int, width: int = SIDE_WIDTH) -> PlannedPanel:
    """A panel to design, as tall as as many rows of the lights panel."""
    return PlannedPanel(title, tuple(rows), controls, width, round(len(rows) * ROW_HEIGHT))


LEFT = Stack(
    'Left lane',
    (
        Section(
            'Forward overhead',
            (
                planned('ADIRS', ['ADR 1 to 3, ON BAT light', 'IR 1 to 3', 'IR 1 to 3 MODE selectors'], 10),
                planned(
                    'FLT CTL, EVAC, EMER ELEC PWR, GPWS',
                    [
                        'FLT CTL: ELAC 1, SEC 1, FAC 1',
                        'EVAC: COMMAND, HORN SHUT OFF, CAPT/PURS',
                        'EMER ELEC PWR: MAN ON, GEN TEST, GEN 1 LINE',
                        'GPWS: SYS, G/S, FLAP MODE, LDG FLAP 3, TERR',
                    ],
                    14,
                ),
                planned(
                    'RCDR, OXYGEN, CALLS, WIPER',
                    [
                        'RCDR: GND CTL, CVR ERASE, CVR TEST',
                        'OXYGEN: CREW SUPPLY, PASSENGER, MASK MAN ON',
                        'CALLS: MECH, FWD, AFT, EMER',
                        'WIPER, RAIN RPLNT',
                    ],
                    12,
                ),
            ),
        ),
    ),
)

CENTER = Stack(
    'Center lane',
    (
        Section(
            'Aft overhead',
            (
                planned(
                    'MAINT',
                    [
                        'FADEC GND PWR, BLUE PUMP OVRD, HYD LEAK MEASUREMENT VALVES',
                        'APU TEST and RESET, OXY TMR RESET, SVCE INT OVRD, AVIONICS COMPT LT',
                    ],
                    12,
                    CENTER_WIDTH,
                ),
                planned(
                    '3rd ACP, ELT, CKPT DOOR, DATA LOADING',
                    [
                        '3rd ACP: transmission keys, RESET, ON VOICE, INT/RAD',
                        '3rd ACP: reception knobs, VHF to PA',
                        '3rd ACP: reception knobs, VOR to ADF',
                        'ELT, CKPT DOOR, DATA LOADING',
                    ],
                    34,
                    CENTER_WIDTH,
                ),
            ),
        ),
        Section('Forward overhead', (fire_hyd_fuel.PANEL, elec.PANEL, air_cond.PANEL, lights.PANEL)),
    ),
    aligned=1,
)

RIGHT = Stack(
    'Right lane',
    (
        Section(
            'Forward overhead',
            (
                planned(
                    'FLT CTL, VENTILATION, CARGO SMOKE',
                    [
                        'FLT CTL: ELAC 2, SEC 2, SEC 3, FAC 2',
                        'VENTILATION: BLOWER, EXTRACT, CAB FANS',
                        'CARGO SMOKE: SMOKE, TEST, DISCH 1 and 2',
                    ],
                    12,
                ),
                planned('ENG MAN START, WIPER', ['ENG 1 and 2 MAN START', 'WIPER, RAIN RPLNT'], 4),
            ),
        ),
    ),
)

OVERHEAD = Overview(
    title='A320 overhead: the panels on their rails, lane by lane',
    stacks=(LEFT, CENTER, RIGHT),
    notes=(
        f'Planned sizes are estimates, from the lights panel: each row of controls as tall as one of its'
        f' {LIGHTS_ROWS} ({lights.PANEL.height} mm), and a side lane as wide as {SIDE_CONTROLS} controls {PITCH} mm'
        f' apart, {SIDE} mm from its sides ({SIDE_WIDTH} mm). A panel takes its own size once it is described.',
        "The forward overhead's lanes line up at its top; the aft overhead's panels go above the center lane, on"
        ' its rails. Not counted: the circuit breaker panels (CB PNL).',
    ),
)
