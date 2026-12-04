"""The overhead's panels, lane by lane: each lane a stack on its own two rails, built and planned.

As in the A320, the forward overhead has three lanes side by side: the center
one, and a narrower one each side (see panel.overhead.side), each top to
bottom. The aft overhead's panels go above the center lane, on its rails.

The lanes hold the panels of the MSFS overhead (msfs-overhead.png), in its
order. The built panels are the described ones. The others are planned: what
each of their rows of controls will hold, counted on the screenshot or, for the
aft overhead it doesn't show, on the aviationhunt.com reference pages (see
TODO.md), and an estimated height: as many rows as the lights panel's, our
densest, at its pitch. The blank plate the screenshot has under the 3rd RMP is
left out.

`python -m panel.overhead` draws them to overview.svg, every faceplate with its markings, lists their controls in
controls.md, and lays their Korrys' legends out on legends.svg, to print.
"""

from pathlib import Path

from panel.commons.overview import Overview, PlannedPanel, Section, Stack
from panel.overhead import adirs, air_cond, calls, cargo_smoke, elec, fire_hyd_fuel, gpws, lights, side, ventilation

OVERVIEW = Path(__file__).resolve().parent / 'overview.svg'
CONTROLS = Path(__file__).resolve().parent / 'controls.md'
LEGENDS = Path(__file__).resolve().parent / 'legends.svg'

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
        Section(
            'Forward overhead',
            (
                planned('CKPT DOOR BK UP', ['CKPT DOOR BK UP (NORM, BK UP, OFF), CTL'], 2, CENTER_WIDTH),
                fire_hyd_fuel.PANEL,
                elec.PANEL,
                air_cond.PANEL,
                lights.PANEL,
            ),
        ),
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
                planned(
                    '3rd RMP',
                    [
                        'ACTIVE and STBY/CRS displays, transfer key',
                        'VHF 1 to 3, HF 1, HF 2 and AM keys, SEL light, tuning knob',
                        'NAV, VOR, LS, GLS, ADF and BFO keys, ON/OFF switch',
                    ],
                    18,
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
