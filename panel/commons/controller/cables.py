"""The cables from the controller's ports to the panels, their lengths estimated from where the boards sit.

The controller is fixed behind the panel that carries it (AIR COND), on standoffs into its board: its parts to the
rear, flipped top to bottom, so that the row of ports by its bottom edge faces up. In the lane, every panel's board
sits as far behind its faceplate, the controller STANDOFF further. A cable runs along the boards, square to their
edges, and from the panels' boards to the controller's: one that starts under the controller leaves by its nearest
edge. CABLE_SLACK is added for the plugs, which leave their headers straight, and for some play.

Each ribbon is cut from 10-conductor ribbon, split to its header's width, with an IDC socket pressed on each end,
pin 1 on the same side: each port mirrors its panel's pinout. Each power cable is two JST XH housings and three
pre-crimped leads, or, longer than the longest lead, three 22 AWG wires cut to length like a ribbon, with a crimped
contact on each end. `bom_rows` lists their parts for the BoM, one row each, as KiBot aggregates them.
"""

from __future__ import annotations

import importlib
import math
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING

from panel.commons.controller import PANELS, SIZE, board, circuit
from panel.commons.electronics import DIGIKEY_PAGES, POWER, Cable
from panel.commons.geometry import Point
from panel.commons.layout import ORIGIN

if TYPE_CHECKING:
    from panel.commons.panel import Panel

STANDOFF = 30.0  # mm, between the carrying board and the controller: the carrier's plugged ribbons stand 18 mm tall
BOARD_THICKNESS = 1.6
CABLE_SLACK = 50.0
RIBBON_STEP = 10.0  # ribbons are cut to this
FOOT = 304.8  # ribbon is sold by the foot

# What a cable is made of, as (manufacturer, part number, description)
IDC_SOCKETS = {
    n: ('Amphenol ICC (FCI)', f'71600-{n:03d}LF', f'IDC socket, 2x{n // 2}, 2.54 mm, polarized, strain relief')
    for n in (6, 8, 10)
}
RIBBON = ('3M', '3302/10 300SF', 'Flat ribbon cable, 10 conductors, 28 AWG, 1.27 mm, by the foot')
XH_HOUSING = ('JST', 'XHP-3', 'JST XH housing, 3 positions, 2.5 mm')
XH_LEADS = {
    length: ('JST', f'ASXHSXH22K{length}', f'JST XH pre-crimped lead, 22 AWG, {length} mm')
    for length in (51, 102, 152, 203, 254, 305)
}
# A longer power cable's contacts, crimped onto 22 AWG wire
XH_CONTACT = ('JST', 'SXH-001T-P0.6', 'JST XH crimp contact, 22 to 28 AWG')


@dataclass(frozen=True)
class Run:
    """A cable from a panel's connector to its port on the controller."""

    port: int
    panel: str  # the panel's title
    cable: Cable
    length: float  # mm: the ribbon's cut, the power leads', or a longer power cable's wires'

    @property
    def parts(self) -> list[tuple[str, str, str]]:
        """What it is made of: the sockets, or the housings and leads, or their contacts for wires cut to length (the
        ribbon is counted for all runs, the wire left out)."""
        if self.cable == POWER:
            wires = len(self.cable.pinout)
            lead = XH_LEADS.get(int(self.length))
            return [XH_HOUSING] * 2 + ([lead] * wires if lead else [XH_CONTACT] * 2 * wires)
        return [IDC_SOCKETS[len(self.cable.pinout)]] * 2


def _lane_tops(module: str) -> dict[str, float]:
    """The top of each panel in the lane of the panel `module`, down from the lane's top, in mm."""
    from panel.overhead.lanes import OVERHEAD  # imports the panels, the carrier among them, which import this package

    for stack in OVERHEAD.stacks:
        modules = [getattr(panel, 'module', None) for panel in stack.panels]
        if module in modules:
            tops, top = {}, 0.0
            for panel in stack.panels:
                tops[getattr(panel, 'module', panel.title)] = top
                top += panel.height
            return tops
    raise ValueError(f'{module} is in no lane')


def _carrier() -> Panel:
    """The panel whose board carries the controller."""
    from panel.commons.panel import all_panels

    (carrier,) = [panel for panel in all_panels() if panel.carries]
    return carrier


def _length(path: float, cable: Cable) -> float:
    """A cable's length for a `path` mm long: the power leads as sold, else cut to RIBBON_STEP."""
    needed = path + CABLE_SLACK
    fitting = [length for length in XH_LEADS if length >= needed]
    if cable == POWER and fitting:
        return float(min(fitting))
    return math.ceil(needed / RIBBON_STEP) * RIBBON_STEP


@cache
def runs() -> tuple[Run, ...]:
    """Every cable, port by port, with its length."""
    carrier = _carrier()
    tops = _lane_tops(carrier.module)
    # The controller's center in the lane, x right and y down as seen from the front
    mounts = carrier.layout().mounts
    center_x = sum(x for x, _ in mounts) / len(mounts)
    center_y = tops[carrier.module] + carrier.height - sum(y for _, y in mounts) / len(mounts)
    half_w, half_h = SIZE[0] / 2, SIZE[1] / 2
    controller = circuit()
    places = board(controller).placements
    ox, oy = ORIGIN

    def on_controller(ref: str) -> Point:
        # Flipped top to bottom: its left stays on the left, its top goes down
        place = places[ref]
        return center_x + place.x - ox - half_w, center_y - (place.y - oy - half_h)

    result = []
    for number, module in enumerate(PANELS, 1):
        panel = importlib.import_module(module).PANEL
        placements = panel.board_layout().placements
        connectors = {part.value: part.ref for part in panel.circuit().parts if part.ref.startswith('J')}
        for cable in panel.circuit().cables:
            place = placements[connectors[f'{cable.name} cable']]
            px, py = place.x - ox, tops[module] + place.y - oy
            cx, cy = on_controller(next(p.ref for p in controller.parts if p.value == f'P{number} {cable.name}'))
            rise = STANDOFF + BOARD_THICKNESS  # both connectors stand as tall off their boards
            if abs(px - center_x) < half_w and abs(py - center_y) < half_h:
                # Under the controller: out by the edge nearest its port, then back over to it
                edge = center_y - half_h if cy < center_y else center_y + half_h
                path = abs(px - cx) + abs(py - edge) + abs(edge - cy) + rise
            else:
                path = abs(px - cx) + abs(py - cy) + rise
            result.append(Run(number, panel.title, cable, _length(path, cable)))
    return tuple(result)


def ribbon_feet() -> int:
    """The ribbon to buy, in feet: every ribbon's cut, and a few mm for each."""
    total = sum(run.length + 5 for run in runs() if run.cable != POWER)
    return math.ceil(total / FOOT)


def bom_rows() -> list[dict[str, str]]:
    """The cables' parts, one row each, as KiBot aggregates a CSV file into the BoM: Reference and Value first."""
    rows = []
    counts: dict[str, int] = {}

    def row(prefix: str, value: str, part: str, item: tuple[str, str, str]) -> None:
        counts[prefix] = counts.get(prefix, 0) + 1
        manufacturer, mpn, description = item
        rows.append(
            {
                'Reference': f'{prefix}{counts[prefix]}',
                'Value': value,
                'Part': part,
                'Description': description,
                'Manufacturer': manufacturer,
                'MPN': mpn,
                'DigiKey': DIGIKEY_PAGES.get(mpn, ''),
            }
        )

    for run in runs():
        for item in run.parts:
            if item in IDC_SOCKETS.values():
                positions = next(n for n, socket in IDC_SOCKETS.items() if socket == item)
                row('XS', f'2x{positions // 2}', 'IDC_Socket', item)
            elif item == XH_HOUSING:
                row('XH', '1x3', 'XH_Housing', item)
            elif item == XH_CONTACT:
                row('XC', 'crimp', 'XH_Contact', item)
            else:
                row('WL', f'{int(run.length)} mm', 'XH_Lead', item)
    for _ in range(ribbon_feet()):
        row('WR', '10 conductors, 1 ft', 'Ribbon', RIBBON)
    return rows


def bom_csv() -> str:
    rows = bom_rows()
    header = list(rows[0])
    lines = [','.join(header)] + [','.join(_csv(row[key]) for key in header) for row in rows]
    return '\n'.join(lines) + '\n'


def _csv(value: str) -> str:
    return f'"{value}"' if ',' in value or '"' in value else value


def cable_table() -> list[str]:
    """The cables, as a Markdown section of the pin map."""
    lines = [
        '## Cables',
        '',
        f"The controller sits behind the {_carrier().title.removeprefix('A320 overhead ')}'s board, on four "
        f'{STANDOFF:g} mm M3 standoffs into its holes: its parts to the rear, flipped top to bottom, so that its 12 V '
        'jack is at the top. The lengths are estimated from where the connectors sit, with '
        f'{CABLE_SLACK:g} mm to spare. Each ribbon is cut from 10-conductor ribbon and split to its header, an IDC '
        'socket pressed on each end, pin 1 on the same side; each power cable is two JST XH housings and three '
        f'pre-crimped leads, or, longer than the longest lead ({max(XH_LEADS)} mm), three 22 AWG wires with a '
        'contact crimped on each end.',
        '',
        '| Port | Panel | Cable | Header | Length |',
        '| ---: | --- | --- | --- | ---: |',
    ]
    for run in runs():
        positions = len(run.cable.pinout)
        header = f'1x{positions} JST XH' if run.cable == POWER else f'2x{positions // 2} IDC'
        lines.append(f'| {run.port} | {run.panel} | {run.cable.name} | {header} | {run.length:g} mm |')
    lines += ['', f'Ribbon: {ribbon_feet()} ft of 10-conductor ribbon, for all of them.']
    return lines
