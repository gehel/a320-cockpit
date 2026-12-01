"""Controller board: the Arduino Mega 2560 Pro running MobiFlight, with a port for each panel.

Each port mirrors its panel's cables (see panel.commons.electronics): the same
connectors and pinouts, so the cables are straight. Arduino pins are only
allocated to the lines the panels use. The dimming lines are shared: one PWM
pin dims every panel's Korry annunciators, as the A320's ANN LT switch, and
one every backlight, as OVHD INTEG LT. Each port's other lines take a run of
adjacent digital pins, the ports alternating between the module's two long
headers, and its pots adjacent analog pins.

Power: the Arduino runs from the PC's USB, its 5 V pin left unconnected. The
panels' 5 V comes from a 1.5 A switching regulator on the 12 V input: the
Korry LEDs of four panels draw about 0.9 A, more than a USB port supplies. The
two 5 V supplies never meet, only their grounds. Protections:

- Every line between the Arduino and a port goes through its own 4.7k 1/4 W
  resistor. When one side is powered and the other isn't, the PC on and
  the 12 V off or the other way round, no more than about 1 mA flows into the
  unpowered side's clamp diodes: the panels' chips don't power the Arduino and
  the PC's USB port, nor the Arduino the panels' chips.
- The 12 V input has a resettable fuse, a Schottky diode against a reversed
  plug, and a TVS diode against spikes: an overvoltage makes it conduct, which
  trips the fuse.

The board: the Arduino in the middle, each port's connectors above or below
it, by its pins, and its resistors between them; the power input on
the left, its jack opening on the bottom edge. The pin map and the panels'
MobiFlight I/O maps are printed on the back, each port's by its connectors.
"""

from __future__ import annotations

import importlib
import math
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from panel.commons.electronics import DATASHEETS, FOOTPRINTS, POTS, PWM_LINES, Cable, map_blocks
from panel.commons.geometry import Box
from panel.commons.kicad.board import Board, Placement, Text, text_extent
from panel.commons.kicad.footprints import Footprints, Pad
from panel.commons.kicad.schematic import POWER_NETS, Circuit, Part
from panel.commons.kicad.symbols import Libraries
from panel.commons.layout import IO_TEXT_SIZE, IO_TEXT_THICKNESS, ORIGIN, BackSide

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

# Arduino pins. The dimming lines, shared by every port, on PWM pins. The module's two long headers, each a run of
# digital pins in the order they sit in: D0/D1 are the USB serial port, D13 drives the module's LED.
DIMMING_PINS = {'ANNUN_OE': 'D2', 'BACKLIGHT_OE': 'D3'}
HEADERS = (
    [f'D{n}' for n in range(4, 32) if n != 13],  # along the module's power pins
    [f'D{n}' for n in range(32, 54)],  # along its analog pins, and around its end
)
ANALOG_PINS = [f'A{n}' for n in range(16)]
SERIES = '4.7k'  # each line's series resistor: under 1 mA into a powered-down side's clamp diodes

# Board layout, in mm
HOLE_INSET = 5.0  # mounting hole centers from the board's edges
CORNER = 2 * HOLE_INSET + 1  # kept free for the holes, left and right of the rows
MARGIN = 3.0  # board edge to parts
GAP = 3.0  # between parts
LABEL_GAP = 4.0  # between a port's connectors and its resistors: its name goes there
RESISTOR_GAP = 1.5  # between the rows of a port's resistors
PORT_GAP = 8.0  # between ports
TEXT_STEP = 5.0  # the board widens by this until the text on its back fits


@dataclass(frozen=True)
class Port:
    number: int
    panel: str  # the panel's title
    cables: tuple[Cable, ...]
    io_map: tuple[tuple[str, ...], ...] = ()  # the panel's MobiFlight I/O map, in blocks for the silkscreen

    @property
    def lines(self) -> list[str]:
        """The lines it uses, its cables' signals, in order."""
        return [line for cable in self.cables for line in cable.signals]

    @property
    def own_lines(self) -> list[str]:
        """The lines it doesn't share with the other ports: all but the dimming lines."""
        return [line for line in self.lines if line not in PWM_LINES]


@cache
def ports() -> tuple[Port, ...]:
    """The ports, with the cables of the panel on each, and its I/O map."""
    result = []
    for number, module in enumerate(PANELS, 1):
        panel = importlib.import_module(module).PANEL
        panel_circuit = panel.circuit()
        io_map = tuple(
            (f'P{number} {title}', *entries) for title, *entries in (block.lines for block in map_blocks(panel_circuit))
        )
        result.append(Port(number, panel.title, tuple(panel_circuit.cables), io_map))
    return tuple(result)


@cache
def port_header(number: int) -> int:
    """The header a port's digital pins are on: 0, along the power pins, or 1, along the analog pins."""
    pins = port_pins()
    port = ports()[number - 1]
    digital = [pins[number, line] for line in port.own_lines if line not in POTS]
    return 1 if digital and digital[0] in HEADERS[1] else 0


@cache
def port_pins() -> dict[tuple[int, str], str]:
    """The Arduino pin of each (port, line), for every line a panel uses.

    The ports alternate between the headers, each taking the next adjacent pins of one; the dimming lines go to
    their shared pins, the pots to the next analog pins.
    """
    free = [list(header) for header in HEADERS]
    analog = iter(ANALOG_PINS)
    pins = {}
    for index, port in enumerate(ports()):
        digital = [line for line in port.own_lines if line not in POTS]
        header = next((h for h in (index % 2, 1 - index % 2) if len(free[h]) >= len(digital)), None)
        if header is None:
            raise ValueError(f'port {port.number}: no run of {len(digital)} adjacent pins left on the Arduino')
        run, free[header] = free[header][: len(digital)], free[header][len(digital) :]
        pins.update({(port.number, line): pin for line, pin in zip(digital, run, strict=True)})
        for line in port.lines:
            if line in PWM_LINES:
                pins[port.number, line] = DIMMING_PINS[line]
            elif line in POTS:
                pin = next(analog, None)
                if pin is None:
                    raise ValueError(f'port {port.number} {line}: no analog pin left on the Arduino')
                pins[port.number, line] = pin
    return pins


def _net(port: int, line: str) -> str:
    """A port line's net, on the port's side of its series resistor."""
    return line if line in POWER_NETS or line in PWM_LINES else f'P{port}_{line}'


def _arduino_net(pin: str) -> str:
    """An Arduino pin's net, on its side of the series resistor."""
    return f'ARD_{pin}'


def circuit() -> Circuit:
    libraries = Libraries()
    pins = port_pins()
    arduino_nets = {pin.number: 'GND' for pin in libraries[ARDUINO].pins if pin.name == 'GND'}
    arduino_nets.update({pin: _arduino_net(pin) for pin in pins.values()})

    connectors: list[Part] = []
    resistors: list[Part] = []
    for port in ports():
        for cable in port.cables:
            nets = {pin: _net(port.number, line) for pin, line in cable.pinout.items()}
            part = Part(
                f'J{len(connectors) + 1}', cable.lib_id, f'P{port.number} {cable.name}', cable.footprint, nets, 'Ports'
            )
            part.fields['Panel'] = port.panel
            connectors.append(part)
        # The port's own lines, each through its resistor: the Arduino on pin 1, the port on pin 2
        for line in port.own_lines:
            nets = {'1': _arduino_net(pins[port.number, line]), '2': _net(port.number, line)}
            resistor = Part(
                f'R{len(resistors) + 1}', 'Device:R', SERIES, FOOTPRINTS['resistor'], nets, 'Series resistors'
            )
            resistor.fields['Port'] = f'P{port.number}'
            resistors.append(resistor)
    # The shared dimming lines, each through its own resistor, then to every port
    dimming = [
        Part(
            f'R{len(resistors) + n}',
            'Device:R',
            SERIES,
            FOOTPRINTS['resistor'],
            {'1': _arduino_net(DIMMING_PINS[line]), '2': line},
            'Series resistors',
        )
        for n, line in enumerate(PWM_LINES, 1)
    ]

    parts = [
        Part('A1', ARDUINO, 'Mega 2560 Pro', 'arduino-library:Clone_Mega2560_Pro_Socket', arduino_nets, 'Arduino'),
        *resistors,
        *dimming,
        Part(
            f'J{len(connectors) + 1}',
            'Connector:Barrel_Jack_Switch',
            '12V in',
            'Connector_BarrelJack:BarrelJack_GCT_DCJ200-10-A_Horizontal',
            {'1': '12V_IN', '2': 'GND'},
            'Power',
        ),
        Part(
            'F1',
            'Device:Polyfuse',
            '0ZRE0150FF',
            'Fuse:Fuse_BelFuse_0ZRE0150FF_L23.4mm_W5.3mm',
            {'1': '12V_IN', '2': '12V_FUSED'},
            'Power',
            {'Hold': '1.5 A'},
        ),
        Part(
            'D1',
            'Diode:1N5822',
            '1N5822',
            'Diode_THT:D_DO-201AD_P15.24mm_Horizontal',
            {'2': '12V_FUSED', '1': '+12V'},
            'Power',
        ),
        Part(
            'D2',
            'Device:D_TVS',
            'P6KE18CA',
            'Diode_THT:D_DO-15_P10.16mm_Horizontal',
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
        if part.datasheet is None and part.footprint in DATASHEETS:
            part.datasheet = DATASHEETS[part.footprint]
    return Circuit(PROJECT, 'A320 cockpit controller', parts, generator='python -m panel.commons.controller')


def board(circuit: Circuit, footprints: Footprints | None = None) -> Board:
    """The controller board: the Arduino in the middle, each port's connectors and resistors by its pins."""
    footprints = footprints or Footprints()
    parts = {part.ref: part for part in circuit.parts}
    places: dict[str, tuple[float, float]] = {}

    def keepout(ref: str) -> Box:
        return footprints[parts[ref].footprint].keepout

    def put(ref: str, x: float, y: float) -> Box:
        """Put a part's keepout's top-left corner at (x, y): its keepout there."""
        box = keepout(ref)
        places[ref] = (x - box.min_x, y - box.min_y)
        return box.shift(*places[ref])

    # The power input, in a column on the left
    power = ['F1', 'D1', 'D2', 'U1', 'C1', 'C2']
    jack = next(part.ref for part in circuit.parts if part.value == '12V in')
    column = max(keepout(ref).max_x - keepout(ref).min_x for ref in [*power, jack])
    y = MARGIN
    for ref in power:
        y = put(ref, CORNER, y).max_y + GAP
    power_bottom = y + keepout(jack).max_y - keepout(jack).min_y

    # Each port's connectors in a row, its resistors in a grid toward the Arduino, as wide, both centered on its pins
    resistor = footprints[FOOTPRINTS['resistor']].keepout
    resistor_width, resistor_height = resistor.max_x - resistor.min_x, resistor.max_y - resistor.min_y
    groups = []
    for port in ports():
        connectors = [p.ref for p in circuit.parts if p.section == 'Ports' and p.value.startswith(f'P{port.number} ')]
        resistors = [p.ref for p in circuit.parts if p.fields.get('Port') == f'P{port.number}']
        row = _row_width(connectors, keepout)
        columns = max(1, int((row + GAP) // (resistor_width + GAP)))
        width = max(row, columns * (resistor_width + GAP) - GAP)
        groups.append((port, connectors, resistors, columns, width))
    connector_height = max(keepout(ref).max_y - keepout(ref).min_y for _, refs, _, _, _ in groups for ref in refs)
    rows = max(math.ceil(len(resistors) / columns) for _, _, resistors, columns, _ in groups)
    resistors_height = rows * (resistor_height + RESISTOR_GAP) - RESISTOR_GAP
    dimming = [p.ref for p in circuit.parts if p.section == 'Series resistors' and 'Port' not in p.fields]

    left = CORNER + column + PORT_GAP
    arduino = keepout('A1')
    pads = {pad.number: pad for pad in footprints[parts['A1'].footprint].pads}
    sides = {header: [group for group in groups if port_header(group[0].number) == header] for header in (0, 1)}
    top_band = (connector_height + LABEL_GAP + resistors_height + GAP) if sides[1] else 0
    arduino_y = MARGIN + top_band
    arduino_x = left + max(0.0, (_side_width(sides[0], dimming, keepout) - (arduino.max_x - arduino.min_x)) / 4)
    arduino_box = put('A1', arduino_x, arduino_y)
    origin_x = places['A1'][0]

    labels: list[tuple[str, float, float]] = []
    centers: list[tuple[Port, tuple[float, float]]] = []  # each port's group, where its maps go
    for header, side in sides.items():
        # Read across: the resistors next to the Arduino, the connectors beyond
        if header == 1:
            connector_y, resistors_y = MARGIN, MARGIN + connector_height + LABEL_GAP
            label_y = connector_y + connector_height + LABEL_GAP / 2
        else:
            resistors_y = arduino_box.max_y + GAP
            connector_y = resistors_y + resistors_height + LABEL_GAP
            label_y = resistors_y + resistors_height + LABEL_GAP / 2
        x = left
        if header == 0 and dimming:
            # The dimming lines' resistors first: their pins, D2 and D3, are the leftmost
            for i, ref in enumerate(dimming):
                put(ref, x, resistors_y + i * (resistor_height + RESISTOR_GAP))
            x += resistor_width + PORT_GAP
        for port, connectors, resistors, columns, width in sorted(side, key=lambda group: _pins_x(group[0], pads)):
            center = origin_x + _pins_x(port, pads)
            start = max(x, center - width / 2)
            _put_row(connectors, start + (width - _row_width(connectors, keepout)) / 2, connector_y, put, keepout)
            grid = columns * (resistor_width + GAP) - GAP
            for i, ref in enumerate(resistors):
                column, row = i % columns, i // columns
                put(
                    ref,
                    start + (width - grid) / 2 + column * (resistor_width + GAP),
                    resistors_y + row * (resistor_height + RESISTOR_GAP),
                )
            labels.append((f'P{port.number}', start + width / 2, label_y))
            centers.append((port, (start + width / 2, label_y)))
            x = start + width + PORT_GAP
    ports_bottom = (
        (arduino_box.max_y + GAP + resistors_height + LABEL_GAP + connector_height) if sides[0] else arduino_box.max_y
    )
    height = max(ports_bottom, power_bottom) + MARGIN

    # The 12 V jack opens on the bottom edge
    put(jack, CORNER, height - (keepout(jack).max_y - keepout(jack).min_y))
    through = [box.shift(*places[ref]).grow(0.5) for ref in places for box in footprints[parts[ref].footprint].through]

    def texts_on(width: float) -> list[tuple[list[str], float, float]] | None:
        """The pin map and the I/O maps on the back of a board `width` wide, each port's by its connectors, clear
        of the pads that come through and of the holes' screws: None if they don't fit."""
        holes = [Box.around(x, y, 3.45) for x, y in _holes(width, height)]
        back = BackSide(Box(0, 0, width, height), [], through + holes)
        placed = []
        for port, target in centers:
            for lines in [_pin_block(port), *(list(block) for block in port.io_map)]:
                # Read on the back, a block grows from its anchor to the left of the board's front, and down
                text_width, text_height = text_extent(lines, IO_TEXT_SIZE)
                area = Box(-text_width, 0, 0, text_height).grow(0.5)
                anchor = back.find(area, target, text=True)
                if anchor is None:
                    return None
                placed.append((lines, *anchor))
                target = (anchor[0] - text_width - text_width / 2, anchor[1] + text_height / 2)
        return placed

    # The board widens until they fit
    width = max(keepout(ref).shift(*places[ref]).max_x for ref in places) + CORNER
    while (texts := texts_on(width)) is None:
        width += TEXT_STEP
    for n, hole in enumerate(_holes(width, height), 1):
        places[f'H{n}'] = hole

    ox, oy = ORIGIN
    return Board(
        {ref: Placement(round(ox + px, 4), round(oy + py, 4)) for ref, (px, py) in places.items()},
        (ox, oy, round(ox + width, 4), round(oy + height, 4)),
        [Text(label, round(ox + lx, 4), round(oy + ly, 4)) for label, lx, ly in labels]
        + [
            Text(
                '\n'.join(lines),
                round(ox + bx, 4),
                round(oy + by, 4),
                back=True,
                size=IO_TEXT_SIZE,
                thickness=IO_TEXT_THICKNESS,
                block=True,
            )
            for lines, bx, by in texts
        ],
    )


Keepout = Callable[[str], Box]


def _row_width(refs: list[str], keepout: Keepout) -> float:
    return sum(keepout(ref).max_x - keepout(ref).min_x for ref in refs) + GAP * max(0, len(refs) - 1)


def _put_row(refs: list[str], x: float, y: float, put: Callable[[str, float, float], Box], keepout: Keepout) -> None:
    for ref in refs:
        x = put(ref, x, y).max_x + GAP


def _side_width(
    side: list[tuple[Port, list[str], list[str], int, float]], dimming: list[str], keepout: Keepout
) -> float:
    """How wide a side's row is: its ports' groups, and the dimming resistors."""
    groups = sum(width + PORT_GAP for _, _, _, _, width in side)
    return groups + (max(keepout(ref).max_x - keepout(ref).min_x for ref in dimming) + PORT_GAP if dimming else 0)


def _pins_x(port: Port, pads: dict[str, Pad]) -> float:
    """The middle of a port's digital pins on the Arduino, in its footprint's coordinates."""
    pins = port_pins()
    xs = [pads[pins[port.number, line]].x for line in port.own_lines if line not in POTS]
    return (min(xs) + max(xs)) / 2 if xs else 0.0


def _holes(width: float, height: float) -> list[tuple[float, float]]:
    """The mounting holes, in the board's corners."""
    return [
        (HOLE_INSET, HOLE_INSET),
        (width - HOLE_INSET, HOLE_INSET),
        (HOLE_INSET, height - HOLE_INSET),
        (width - HOLE_INSET, height - HOLE_INSET),
    ]


def _pin_block(port: Port) -> list[str]:
    """A port's lines and their Arduino pins, for the silkscreen."""
    pins = port_pins()
    name = port.panel.removeprefix('A320 overhead ').removesuffix(' panel').upper()
    return [f'P{port.number} {name}', *[f'{line} {pins[port.number, line]}' for line in port.lines]]


def pin_blocks() -> list[list[str]]:
    """The pin map in short blocks for the silkscreen, a block per port: each line and its Arduino pin."""
    return [_pin_block(port) for port in ports()]


def pin_map() -> str:
    """The Arduino pin behind each cable line, as Markdown, for the MobiFlight configuration."""
    lines = [
        '# A320 cockpit controller: pin map',
        '',
        "Generated by `python -m panel.commons.controller`: do not edit by hand. Each panel's MobiFlight I/O map",
        '(`io-map.md` next to its PCB, also printed on the back of this board) says which inputs and outputs sit',
        "behind these lines. The dimming lines are shared: `ANNUN_OE` dims every panel's Korry annunciators,",
        '`BACKLIGHT_OE` every backlight, each a single MobiFlight PWM output.',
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
    free = [pin for pin in ['D13', *HEADERS[0], *HEADERS[1], *ANALOG_PINS] if pin not in used]
    lines += ['', f'Free pins, for inputs MobiFlight reads directly (encoders): {", ".join(free)}.']
    return '\n'.join(lines) + '\n'
