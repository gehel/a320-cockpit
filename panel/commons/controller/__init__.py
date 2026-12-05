"""Controller board: the Arduino Mega 2560 Pro running MobiFlight, with a port for each panel.

Each port mirrors its panel's cables (see panel.commons.electronics): the same
connectors and pinouts, so the cables are straight. Arduino pins are only
allocated to the lines the panels use. The dimming lines are shared: one PWM
pin dims every panel's Korry annunciators, as the A320's ANN LT switch, and
one every backlight, as OVHD INTEG LT. Each port's other lines take a run of
adjacent digital pins, the ports alternating between the module's two long
headers, and its pots adjacent analog pins.

Power: the Arduino runs from the PC's USB, and its 5 V powers the panels'
logic on the ribbons: their chips, buttons and pots. The Arduino's pins then
only meet chips it powers itself, so neither side can power the other through
them when only one is on, and the pots share its ADC's reference. The panels'
Korry LEDs and display drivers draw too much for a USB port: a switching
regulator on the 12 V input powers them, on the power cables, with the
backlight's 12 V. The 12 V input has a resettable fuse, a Schottky diode
against a reversed plug, and a TVS diode against spikes: an overvoltage makes
it conduct, which trips the fuse.

The board: the Arduino in the middle, each port's connectors above or below
it, by its pins; the power input on
the left, its jack opening on the bottom edge. The pin map and the panels'
MobiFlight I/O maps are printed on the back, each port's by its connectors.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from panel.commons.electronics import (
    BARCODE,
    DATASHEETS,
    FOOTPRINTS,
    POTS,
    PWM_LINES,
    RAILS,
    Cable,
    add_part_numbers,
    map_blocks,
)
from panel.commons.geometry import Box, Point
from panel.commons.kicad.board import Board, Placement, Text, text_extent
from panel.commons.kicad.footprints import Footprints, Pad
from panel.commons.kicad.schematic import Circuit, Part
from panel.commons.kicad.symbols import Libraries
from panel.commons.kicad.version import VERSION_TEXT
from panel.commons.layout import IO_TEXT_SIZE, IO_TEXT_THICKNESS, ORIGIN, TEXT_SIZE, BackSide, version_beside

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

# Board layout, in mm. The board has a fixed size: the AIR COND board carries it, on standoffs into holes that match
# its own, in its corners
SIZE = (225.0, 96.0)
HOLE_INSET = 5.0  # mounting hole centers from the board's edges
HOLE_SPAN = (SIZE[0] - 2 * HOLE_INSET, SIZE[1] - 2 * HOLE_INSET)  # between the holes' centers, across and down
CORNER = 2 * HOLE_INSET + 1  # kept free for the holes, left and right of the rows
MARGIN = 3.0  # board edge to parts
GAP = 3.0  # between parts
LABEL_GAP = 4.0  # between a port's connectors and the Arduino: its name goes there
PORT_GAP = 8.0  # between ports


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
    """A port line's net: the rails and the shared dimming lines are every port's."""
    return line if line in RAILS or line in PWM_LINES else f'P{port}_{line}'


def circuit() -> Circuit:
    libraries = Libraries()
    arduino_pins = libraries[ARDUINO].pins
    arduino_nets = {pin.number: 'GND' for pin in arduino_pins if pin.name == 'GND'}
    # The Arduino's 5 V, from the PC's USB, powers the panels' logic
    arduino_nets.update({pin.number: '+5V' for pin in arduino_pins if pin.name == '5V'})
    arduino_nets.update({pin: _net(number, line) for (number, line), pin in port_pins().items()})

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
        # The panels' LED supply
        Part(
            'U1',
            'Converter_DCDC:OKI-78SR-5_1.5-W36-C',
            'OKI-78SR-5/1.5',
            'Converter_DCDC:Converter_DCDC_Murata_OKI-78SR_Vertical',
            {'1': '+12V', '2': 'GND', '3': '+5VL'},
            'Power',
        ),
        Part('C1', 'Device:C_Polarized', '10u', FOOTPRINTS['electrolytic'], {'1': '+12V', '2': 'GND'}, 'Power'),
        Part('C2', 'Device:C_Polarized', '10u', FOOTPRINTS['electrolytic'], {'1': '+5VL', '2': 'GND'}, 'Power'),
        Part('#FLG1', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+12V'}, 'Power'),
        Part('#FLG2', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'}, 'Power'),
        Part('#FLG3', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+5V'}, 'Power'),  # from the PC's USB
        *connectors,
        *[
            Part(f'H{n}', 'Mechanical:MountingHole', 'MountingHole', FOOTPRINTS['screw'], {}, 'Mounting')
            for n in range(1, 5)
        ],
        Part('QR1', BARCODE, 'JLCPCB_Barcode', FOOTPRINTS['barcode'], {}, 'Marking'),
    ]
    for part in parts:
        if part.datasheet is None and part.footprint in DATASHEETS:
            part.datasheet = DATASHEETS[part.footprint]
    add_part_numbers(parts)
    return Circuit(PROJECT, 'A320 cockpit controller', parts, generator='python -m panel.commons.controller')


def board(circuit: Circuit, footprints: Footprints | None = None) -> Board:
    """The controller board: the Arduino in the middle, each port's connectors by its pins."""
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

    # Each port's connectors in a row, centered on its pins, by the Arduino
    groups = []
    for port in ports():
        connectors = [p.ref for p in circuit.parts if p.section == 'Ports' and p.value.startswith(f'P{port.number} ')]
        groups.append((port, connectors, _row_width(connectors, keepout)))
    connector_height = max(keepout(ref).max_y - keepout(ref).min_y for _, refs, _ in groups for ref in refs)

    left = CORNER + column + PORT_GAP
    arduino = keepout('A1')
    pads = {pad.number: pad for pad in footprints[parts['A1'].footprint].pads}
    sides = {header: [group for group in groups if port_header(group[0].number) == header] for header in (0, 1)}
    arduino_y = MARGIN + (connector_height + LABEL_GAP if sides[1] else 0)
    side_width = sum(width + PORT_GAP for _, _, width in sides[0])
    arduino_x = left + max(0.0, (side_width - (arduino.max_x - arduino.min_x)) / 4)
    arduino_box = put('A1', arduino_x, arduino_y)
    origin_x = places['A1'][0]

    labels: list[tuple[str, float, float]] = []
    centers: list[tuple[Port, tuple[float, float]]] = []  # each port's group, where its maps go
    for header, side in sides.items():
        if header == 1:
            connector_y, label_y = MARGIN, MARGIN + connector_height + LABEL_GAP / 2
        else:
            connector_y, label_y = arduino_box.max_y + LABEL_GAP, arduino_box.max_y + LABEL_GAP / 2
        x = left
        for port, connectors, width in sorted(side, key=lambda group: _pins_x(group[0], pads)):
            start = max(x, origin_x + _pins_x(port, pads) - width / 2)
            _put_row(connectors, start, connector_y, put, keepout)
            labels.append((f'P{port.number}', start + width / 2, label_y))
            centers.append((port, (start + width / 2, label_y)))
            x = start + width + PORT_GAP
    ports_bottom = (arduino_box.max_y + LABEL_GAP + connector_height) if sides[0] else arduino_box.max_y
    width, height = SIZE
    if (needed := max(ports_bottom, power_bottom) + MARGIN) > height:
        raise ValueError(f'the parts take {needed} mm, more than the board, {height} mm tall')

    # The 12 V jack opens on the bottom edge
    put(jack, CORNER, height - (keepout(jack).max_y - keepout(jack).min_y))
    through = [box.shift(*places[ref]).grow(0.5) for ref in places for box in footprints[parts[ref].footprint].through]

    barcode = next(ref for ref, part in parts.items() if part.footprint == FOOTPRINTS['barcode'])

    def texts_on(width: float) -> tuple[list[tuple[list[str], float, float]], Point, Point, Point] | None:
        """The pin map and the I/O maps on the back of a board `width` wide, each port's by its connectors, clear
        of the pads that come through and of the holes' screws, then the title, bottom left as read on the back,
        and beside it the square where JLCPCB prints its barcode, clear of the parts, with the boards' version and
        commit: None if they don't fit."""
        holes = [Box.around(x, y, 3.45) for x, y in _holes(width, height)]
        parts_boxes = [keepout(ref).shift(*places[ref]) for ref in places]
        back = BackSide(Box(0, 0, width, height), parts_boxes + holes, through + holes)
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
        half_width = len(circuit.title) * TEXT_SIZE * 0.5
        title = back.find(Box.around(0, 0, half_width, TEXT_SIZE * 0.8), (width, height), text=True)
        version = version_beside(keepout(barcode))
        square = back.find(keepout(barcode), title, label=version) if title else None
        return (placed, title, square, version.shift(*square).center) if title and square else None

    if max(keepout(ref).shift(*places[ref]).max_x for ref in places) + CORNER > width:
        raise ValueError(f'the parts are wider than the board, {width} mm')
    if (texts := texts_on(width)) is None:
        raise ValueError(
            f'the pin map, the I/O maps, the title and the barcode are too much for the back of the board, {width} mm'
            ' wide'
        )
    blocks, title, places[barcode], version = texts
    for n, hole in enumerate(_holes(width, height), 1):
        places[f'H{n}'] = hole

    ox, oy = ORIGIN
    return Board(
        {ref: Placement(round(ox + px, 4), round(oy + py, 4), ref == barcode) for ref, (px, py) in places.items()},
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
            for lines, bx, by in blocks
        ]
        + [
            Text(text, round(ox + x, 4), round(oy + y, 4), back=True)
            for text, (x, y) in ((circuit.title, title), (VERSION_TEXT, version))
        ],
    )


Keepout = Callable[[str], Box]


def _row_width(refs: list[str], keepout: Keepout) -> float:
    return sum(keepout(ref).max_x - keepout(ref).min_x for ref in refs) + GAP * max(0, len(refs) - 1)


def _put_row(refs: list[str], x: float, y: float, put: Callable[[str, float, float], Box], keepout: Keepout) -> None:
    for ref in refs:
        x = put(ref, x, y).max_x + GAP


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
    from panel.commons.controller.cables import cable_table  # it lays out the panels, which import this package

    lines += ['', *cable_table()]
    return '\n'.join(lines) + '\n'
