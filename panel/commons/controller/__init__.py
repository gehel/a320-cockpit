"""Controller board: the Arduino Mega 2560 Pro running MobiFlight, with a port for each panel.

Each port mirrors its panel's cables (see panel.commons.electronics): the same
connectors and pinouts, so the cables are straight. Arduino pins are only
allocated to the lines the panels use: digital pins for the shift register
and display chains, PWM pins for the dimming lines, analog pins for the pots.

The Arduino runs from USB. The panels' 5 V comes from a 1.5 A switching
regulator on the 12 V input instead: the Korry LEDs of four panels draw about
0.9 A, more than USB can supply.

The board has the ports' connectors in a row along its top edge, port by
port, and below them the 12 V input, its regulator and the Arduino. The pin
map is printed on the back, right of the Arduino.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from panel.commons.electronics import DATASHEETS, FOOTPRINTS, POTS, PWM_LINES, Cable
from panel.commons.kicad.board import Board, Placement, Text, text_extent
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.schematic import POWER_NETS, Circuit, Part
from panel.commons.kicad.symbols import Libraries
from panel.commons.layout import IO_TEXT_SIZE, IO_TEXT_THICKNESS, ORIGIN

PROJECT = 'a320-controller'
PCB_DIR = Path(__file__).resolve().parent / 'pcb'

# The panels on the ports, top to bottom in the overhead panel
PANELS = (
    'panel.overhead.fire_hyd_fuel',
    'panel.overhead.elec',
    'panel.overhead.air_cond',
    'panel.overhead.lights',
)

ARDUINO = 'arduino-library:Clone_Mega2560_Pro_Socket'

# Arduino pins, in allocation order. D0/D1 are the USB serial port; the PWM pins D2-D13 are kept for dimming.
DIGITAL_PINS = [f'D{n}' for n in range(22, 54)] + [f'D{n}' for n in range(14, 22)]
PWM_PINS = [f'D{n}' for n in range(2, 14)]
ANALOG_PINS = [f'A{n}' for n in range(16)]

# Board layout, in mm
HOLE_INSET = 5.0  # mounting hole centers from the board's edges
CORNER = 2 * HOLE_INSET + 1  # kept free for the holes, left and right of the rows
MARGIN = 3.0  # board edge to parts
GAP = 3.0  # between parts
PORT_GAP = 8.0  # between ports


@dataclass(frozen=True)
class Port:
    number: int
    panel: str  # the panel's title
    cables: tuple[Cable, ...]


@cache
def ports() -> tuple[Port, ...]:
    """The ports, with the cables of the panel on each."""
    result = []
    for number, module in enumerate(PANELS, 1):
        panel = importlib.import_module(module).PANEL
        result.append(Port(number, panel.title, tuple(panel.circuit().cables)))
    return tuple(result)


@cache
def port_pins() -> dict[tuple[int, str], str]:
    """The Arduino pin of each (port, line), for every line a panel uses."""
    pools = {'digital': iter(DIGITAL_PINS), 'pwm': iter(PWM_PINS), 'analog': iter(ANALOG_PINS)}
    pins = {}
    for port in ports():
        for cable in port.cables:
            for line in cable.signals:
                kind = 'pwm' if line in PWM_LINES else 'analog' if line in POTS else 'digital'
                pin = next(pools[kind], None)
                if pin is None:
                    raise ValueError(f'port {port.number} {line}: no {kind} pin left on the Arduino')
                pins[port.number, line] = pin
    return pins


def _net(port: int, line: str) -> str:
    return line if line in POWER_NETS else f'P{port}_{line}'


def circuit() -> Circuit:
    libraries = Libraries()
    arduino_nets = {pin.number: 'GND' for pin in libraries[ARDUINO].pins if pin.name == 'GND'}
    for (number, line), pin in port_pins().items():
        arduino_nets[pin] = _net(number, line)

    connectors: list[Part] = []
    for port in ports():
        for cable in port.cables:
            nets = {pin: _net(port.number, line) for pin, line in cable.pinout.items()}
            part = Part(
                f'J{len(connectors) + 1}', cable.lib_id, f'P{port.number} {cable.name}', cable.footprint, nets, 'Ports'
            )
            part.fields['Panel'] = port.panel
            connectors.append(part)

    parts = [
        Part('A1', ARDUINO, 'Mega 2560 Pro', 'arduino-library:Clone_Mega2560_Pro_Socket', arduino_nets, 'Arduino'),
        Part(
            f'J{len(connectors) + 1}',
            'Connector:Barrel_Jack_Switch',
            '12V in',
            'Connector_BarrelJack:BarrelJack_GCT_DCJ200-10-A_Horizontal',
            {'1': '+12V', '2': 'GND'},
            'Power',
        ),
        Part(
            'U1',
            'Converter_DCDC:OKI-78SR-5_1.5-W36-C',
            'OKI-78SR-5/1.5',
            'Converter_DCDC:Converter_DCDC_Murata_OKI-78SR_Vertical',
            {'1': '+12V', '2': 'GND', '3': '+5V'},
            'Power',
        ),
        Part('C1', 'Device:C_Polarized', '10u', FOOTPRINTS['electrolytic'], {'1': '+12V', '2': 'GND'}, 'Power'),
        Part('C2', 'Device:C_Polarized', '10u', FOOTPRINTS['electrolytic'], {'1': '+5V', '2': 'GND'}, 'Power'),
        Part('#FLG1', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+12V'}, 'Power'),
        Part('#FLG2', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'}, 'Power'),
        *connectors,
        *[
            Part(f'H{n}', 'Mechanical:MountingHole', 'MountingHole', FOOTPRINTS['screw'], {}, 'Mounting')
            for n in range(1, 5)
        ],
    ]
    for part in parts:
        part.datasheet = DATASHEETS.get(part.footprint)
    return Circuit(PROJECT, 'A320 cockpit controller', parts, generator='python -m panel.commons.controller')


def board(circuit: Circuit, footprints: Footprints | None = None) -> Board:
    """The controller board: the ports' connectors in a row along the top, the power input and the Arduino below."""
    footprints = footprints or Footprints()
    parts = {part.ref: part for part in circuit.parts}
    places: dict[str, tuple[float, float]] = {}
    labels: list[tuple[str, float]] = []

    def put(ref: str, x: float, y: float) -> tuple[float, float]:
        """Put a part's keepout's top-left corner at (x, y): its size."""
        box = footprints[parts[ref].footprint].keepout
        places[ref] = (x - box.min_x, y - box.min_y)
        return box.max_x - box.min_x, box.max_y - box.min_y

    # The ports, in a row
    x, bottom = CORNER, MARGIN
    connectors = [part for part in circuit.parts if part.section == 'Ports']
    for port in ports():
        start = x
        for part in connectors:
            if part.value.startswith(f'P{port.number} '):
                width, height = put(part.ref, x, MARGIN)
                x += width + GAP
                bottom = max(bottom, MARGIN + height)
        labels.append((f'P{port.number}', (start + x - GAP) / 2))
        x += PORT_GAP - GAP
    right = x - PORT_GAP

    # Power and the Arduino, below
    top = bottom + 5
    x = CORNER
    rows: list[tuple[str, float]] = []
    for ref in ('J13', 'U1', 'C1', 'C2', 'A1'):
        width, height = put(ref, x, top)
        rows.append((ref, height))
        x += width + GAP

    # The pin map on the back, right of the Arduino. Read from the back, the board is mirrored:
    # P1 comes first, rightmost from the front. A block grows left of its anchor, and down.
    blocks: list[tuple[list[str], float]] = []
    for lines in reversed(pin_blocks()):
        block_width, block_height = text_extent(lines, IO_TEXT_SIZE)
        blocks.append((lines, x + block_width))
        rows.append(('', block_height))
        x += block_width + GAP
    right = max(right, x - GAP)
    height = top + max(h for _, h in rows) + MARGIN
    width = right + CORNER
    # The 12 V jack opens on the bottom edge
    jack = footprints[parts['J13'].footprint].keepout
    places['J13'] = (places['J13'][0], height - jack.max_y)

    holes = [(HOLE_INSET, HOLE_INSET), (width - HOLE_INSET, HOLE_INSET)]
    holes += [(HOLE_INSET, height - HOLE_INSET), (width - HOLE_INSET, height - HOLE_INSET)]
    for n, (hx, hy) in enumerate(holes, 1):
        places[f'H{n}'] = (hx, hy)

    ox, oy = ORIGIN
    return Board(
        {ref: Placement(round(ox + px, 4), round(oy + py, 4)) for ref, (px, py) in places.items()},
        (ox, oy, round(ox + width, 4), round(oy + height, 4)),
        [Text(label, round(ox + lx, 4), round(oy + bottom + 2, 4)) for label, lx in labels]
        + [
            Text(
                '\n'.join(lines),
                round(ox + bx, 4),
                round(oy + top, 4),
                back=True,
                size=IO_TEXT_SIZE,
                thickness=IO_TEXT_THICKNESS,
                block=True,
            )
            for lines, bx in blocks
        ],
    )


def pin_blocks() -> list[list[str]]:
    """The pin map in short blocks for the silkscreen, a block per port: each line and its Arduino pin."""
    pins = port_pins()
    blocks = []
    for port in ports():
        name = port.panel.removeprefix('A320 overhead ').removesuffix(' panel').upper()
        lines = [f'P{port.number} {name}']
        lines += [f'{line} {pins[port.number, line]}' for cable in port.cables for line in cable.signals]
        blocks.append(lines)
    return blocks


def pin_map() -> str:
    """The Arduino pin behind each cable line, as Markdown, for the MobiFlight configuration."""
    lines = [
        '# A320 cockpit controller: pin map',
        '',
        "Generated by `python -m panel.commons.controller`: do not edit by hand. Each panel's MobiFlight I/O map",
        '(`io-map.md` next to its PCB) says which inputs and outputs sit behind these lines.',
        '',
        '| Port | Panel | Cable | Line | Arduino pin |',
        '| ---: | --- | --- | --- | --- |',
    ]
    pins = port_pins()
    for port in ports():
        for cable in port.cables:
            for line in cable.signals:
                lines.append(f'| {port.number} | {port.panel} | {cable.name} | `{line}` | {pins[port.number, line]} |')
    used = set(pins.values())
    free = [pin for pin in DIGITAL_PINS + PWM_PINS + ANALOG_PINS if pin not in used]
    lines += ['', f'Free pins, for inputs MobiFlight reads directly (encoders): {", ".join(free)}.']
    return '\n'.join(lines) + '\n'
