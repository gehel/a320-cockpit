"""The overhead's panels, lane by lane: each lane a stack on its own two rails, built and planned.

As in the A320, the forward overhead has three lanes side by side: the center
one, and a narrower one each side (see panel.overhead.side), each top to
bottom. The aft overhead's panels go above the center lane, on its rails.

The built panels are the described ones. The others are planned: what each of
their rows of controls will hold, counted on the aviationhunt.com reference
pages (see TODO.md), and an estimated height: as many rows as the lights
panel's, our densest, at its pitch.

`python -m panel.overhead` draws them to overview.svg.
"""

from pathlib import Path

from panel.commons.overview import Overview, PlannedPanel, Section, Stack
from panel.overhead import adirs, air_cond, calls, cargo_smoke, elec, fire_hyd_fuel, gpws, lights, side, ventilation

OVERVIEW = Path(__file__).resolve().parent / 'overview.svg'

LIGHTS_ROWS = 3  # the lights panel's rows of controls
ROW_HEIGHT = lights.PANEL.height / LIGHTS_ROWS
CENTER_WIDTH = lights.PANEL.width


def planned(title: str, rows: list[str], controls: int, width: int) -> PlannedPanel:
    """A panel to design, as tall as as many rows of the lights panel."""
    return PlannedPanel(title, tuple(rows), controls, width, round(len(rows) * ROW_HEIGHT))


LEFT = Stack('Left lane', (Section('Forward overhead', (adirs.PANEL, gpws.PANEL, calls.PANEL)),))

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
                planned('ELT, CKPT DOOR, DATA LOADING', ['ELT, CKPT DOOR, DATA LOADING'], 9, CENTER_WIDTH),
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
                    '3rd ACP',
                    [
                        'transmission keys, RESET, ON VOICE, INT/RAD',
                        'reception knobs, VHF to PA',
                        'reception knobs, VOR to ADF',
                    ],
                    25,
                    side.WIDTH,
                ),
                cargo_smoke.PANEL,
                ventilation.PANEL,
            ),
        ),
    ),
)

OVERHEAD = Overview(
    title='A320 overhead: the panels on their rails, lane by lane',
    stacks=(LEFT, CENTER, RIGHT),
    notes=(
        f'Planned heights are estimates, from the lights panel: each row of controls as tall as one of its'
        f' {LIGHTS_ROWS} ({lights.PANEL.height} mm). A panel takes its own size once it is described.',
        "The forward overhead's lanes line up at its top; the aft overhead's panels go above the center lane, on"
        ' its rails. Not counted: the circuit breaker panels (CB PNL).',
    ),
)
