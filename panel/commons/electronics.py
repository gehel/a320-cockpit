"""Electrical design of a panel board, from the panel description to parts and nets.

A panel board carries the toggle switches, Korry switches and pots mounted
through its faceplate. It reads the switches through 74HC165 input shift
registers, lights the Korry LEDs and the backlight through TLC5917 LED drivers,
and connects to the controller board (the Arduino) with up to three cables,
each carrying only the lines the panel uses:

- an input ribbon: +5 V, ground, and the lines of each 74HC165 chain (up to
  two chains of four, 64 inputs) and of the MAX7219 display chain;
- an output ribbon: +5 V, ground, the TLC5917 chain, its two dimming lines
  (Korry LEDs and backlight are dimmed separately) and up to three pots;
- a 2-pin 12 V power cable for the backlight.

Ribbons use the smallest 2-row IDC header that fits (2x3 to 2x5), padded with
ground; the controller board's ports mirror them.

MobiFlight supports these chips: each 74HC165 chain is an "input shift
register" device, the TLC5917 chain an "output shift register" device, the
MAX7219 chain an "LED 7-segment" device. Its firmware numbers the pins of a
chain 8 * module + pin, module 0 being the chip wired to the cable. It writes
a display's text from its highest digit line down, so digits are wired left
to right on descending DIG lines.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from panel.commons import (
    Component,
    FirePushButton,
    FlipSwitch,
    KorryLight,
    KorrySwitch,
    Potentiometer,
    PushButton,
    RotarySelector,
    SevenSegmentDisplay,
)
from panel.commons.geometry import Point
from panel.commons.kicad.schematic import Circuit, Part

INPUT_CHAINS = ('A', 'B')
CHIPS_PER_CHAIN = 4  # MobiFlight's limit for an input shift register
POTS = ('POT_A', 'POT_B', 'POT_C')

# Datasheets of the parts placed with a generic symbol, by footprint. The toggle switch, an MTS-102 sold
# under many brands, has no manufacturer's datasheet; generic resistors, capacitors, LEDs and headers have none.
DATASHEETS = {
    'a320:Potentiometer_Bourns_PTV09A-1_Single_Vertical': 'https://www.sameskydevices.com/product/resource/pt01-d130d-b103.pdf',
    'Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical': 'https://www.jst-mfg.com/product/pdf/eng/eXH.pdf',
    'Connector_BarrelJack:BarrelJack_GCT_DCJ200-10-A_Horizontal': 'https://gct.co/files/drawings/dcj200-10.pdf',
    'Button_Switch_THT:SW_PUSH_6mm_H13mm': 'https://www.sameskydevices.com/product/resource/ts02.pdf',
}


# What to order, as (manufacturer, part number), by symbol and value: a None value stands for any, where the symbol
# tells the part. All of them sold by DigiKey (checked in 2026-12). The Korry and toggle switches, the rotary
# selectors and the Arduino have none: they come from elsewhere.
PART_NUMBERS: dict[tuple[str, str | None], tuple[str, str]] = {
    ('74xx:74HC165', None): ('Texas Instruments', 'SN74HC165N'),
    ('Driver_LED:TLC5917', None): ('Texas Instruments', 'TLC5917IN'),
    ('Driver_LED:MAX7219', None): ('Analog Devices', 'MAX7219CNG+'),
    ('Display_Character:SC39-11EWA', None): ('Kingbright', 'SC39-11EWA'),
    ('Device:LED', None): ('TT Electronics/Optek', 'OVLAW4CB7'),  # the backlight's: 3 mm, white, 45°
    # A round pushbutton's: 6 x 6 mm tactile, its actuator 13 mm high, 260 gf, long crimped pins
    ('Switch:SW_Push', None): ('Same Sky', 'TS02-66-130-BK-260-LCR-D'),
    # A pot: 10k linear, on the same holes as Bourns' PTV09A-4030F-B103, often out of stock. It has no bushing: the
    # board holds it. Its 6 mm D shaft is 30 mm long from the board, 12 mm past the faceplate's front, for the knob
    ('Device:R_Potentiometer_MountingPin', None): ('Same Sky', 'PT01-D130D-B103'),
    # 1/4 W carbon film, 5 %
    ('Device:R', '10k'): ('Yageo', 'CFR-25JB-52-10K'),
    ('Device:R', '1.6k'): ('Yageo', 'CFR-25JB-52-1K6'),
    ('Device:R', '4.7k'): ('Yageo', 'CFR-25JB-52-4K7'),
    ('Device:R', '27k'): ('Yageo', 'CFR-25JB-52-27K'),
    ('Device:C', '100n'): ('KEMET', 'C320C104K5R5TA7301'),  # 50 V, X7R, 2.54 mm pitch
    ('Device:C_Polarized', '10u'): ('Würth Elektronik', '860020472003'),  # 25 V, Ø5 mm, 2 mm pitch
    # Box headers for the ribbons, and the power cable's header
    ('Connector_Generic:Conn_02x03_Odd_Even', None): ('Würth Elektronik', '61200621621'),
    ('Connector_Generic:Conn_02x04_Odd_Even', None): ('Würth Elektronik', '61200821621'),
    ('Connector_Generic:Conn_02x05_Odd_Even', None): ('Würth Elektronik', '61201021621'),
    ('Connector_Generic:Conn_01x03', None): ('JST', 'B3B-XH-A(LF)(SN)'),
    # The controller's 12 V input and LED supply. The jack's pin is Ø2 mm, for a 5.5/2.1 mm plug
    ('Connector:Barrel_Jack_Switch', None): ('GCT', 'DCJ200-10-A-K1-K'),
    ('Device:Polyfuse', '0ZRE0150FF'): ('Bel Fuse', '0ZRE0150FF1A'),
    ('Diode:1N5822', None): ('Vishay', '1N5822-E3/54'),
    ('Device:D_TVS', 'P6KE18CA'): ('Littelfuse', 'P6KE18CA-B'),  # -B: in bulk, the same diode as on tape
    ('Converter_DCDC:OKI-78SR-5_1.5-W36-C', None): ('Murata Power Solutions', 'OKI-78SR-5/1.5-W36-C'),
}

# Their pages on digikey.ch, by part number, and the cables' parts': the parts' `DigiKey` field, in the schematics and
# on the boards, and a column of the controller's cables.csv
DIGIKEY_PAGES = {
    'SN74HC165N': 'https://www.digikey.ch/en/products/detail/texas-instruments/SN74HC165N/376966',
    'TLC5917IN': 'https://www.digikey.ch/en/products/detail/texas-instruments/TLC5917IN/1906417',
    'SC39-11EWA': 'https://www.digikey.ch/en/products/detail/kingbright/SC39-11EWA/3084564',
    'TS02-66-130-BK-260-LCR-D': 'https://www.digikey.ch/en/products/detail/same-sky-formerly-cui-devices/TS02-66-130-BK-260-LCR-D/15634333',
    'PT01-D130D-B103': 'https://www.digikey.ch/en/products/detail/same-sky-formerly-cui-devices/PT01-D130D-B103/15903929',
    '61200621621': 'https://www.digikey.ch/en/products/detail/w%C3%BCrth-elektronik/61200621621/4846913',
    '0ZRE0150FF1A': 'https://www.digikey.ch/en/products/detail/bel-fuse-inc/0ZRE0150FF1A/6230306',
    '1N5822-E3/54': 'https://www.digikey.ch/en/products/detail/vishay-general-semiconductor-diodes-division/1N5822-E3-54/1023526',
    'P6KE18CA-B': 'https://www.digikey.ch/en/products/detail/littelfuse-inc/P6KE18CA-B/715692',
    'OKI-78SR-5/1.5-W36-C': 'https://www.digikey.ch/en/products/detail/murata-power-solutions-inc/OKI-78SR-5-1-5-W36-C/2259781',
    # The cables'
    '71600-006LF': 'https://www.digikey.ch/en/products/detail/amphenol-cs-fci/71600-006LF/1302571',
    '71600-008LF': 'https://www.digikey.ch/en/products/detail/amphenol-cs-fci/71600-008LF/1523262',
    '71600-010LF': 'https://www.digikey.ch/en/products/detail/amphenol-cs-fci/71600-010LF/1002054',
    '3302/10 300SF': 'https://www.digikey.ch/en/products/detail/3m/3302-10-300SF/145766',
    'XHP-3': 'https://www.digikey.ch/en/products/detail/jst-sales-america-inc/XHP-3/1651017',
    'ASXHSXH22K203': 'https://www.digikey.ch/en/products/detail/jst-sales-america-inc/ASXHSXH22K203/9961918',
    'ASXHSXH22K254': 'https://www.digikey.ch/en/products/detail/jst-sales-america-inc/ASXHSXH22K254/9961919',
    'SXH-001T-P0.6': 'https://www.digikey.ch/en/products/detail/jst-sales-america-inc/SXH-001T-P0-6/26213115',  # by 100
}

FOOTPRINTS = {
    'toggle': 'a320:ToggleSwitch_MTS-102_SPDT',
    'korry': 'a320:Korry Switch',
    'fire': 'a320:Fire Switch',
    'pushbutton': 'Button_Switch_THT:SW_PUSH_6mm_H13mm',
    'pot': 'a320:Potentiometer_Bourns_PTV09A-1_Single_Vertical',
    'rotary': 'a320:rotary_switch_Lorlin_CK',
    'dip16': 'Package_DIP:DIP-16_W7.62mm',
    'dip24': 'Package_DIP:DIP-24_W7.62mm',
    'digit': 'a320:Sx39-1xxxxx',  # KiCad's, with a 3D model
    'resistor': 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal',  # 1/4 W
    'capacitor': 'Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm',
    'electrolytic': 'Capacitor_THT:CP_Radial_D5.0mm_P2.00mm',
    'led': 'LED_THT:LED_D3.0mm',
    'power': 'Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical',
    'screw': 'MountingHole:MountingHole_3.2mm_M3',
    'barcode': 'a320:JLCPCB_Barcode_5x5mm',
}
# The square where JLCPCB prints its 2D barcode, on every board's back
BARCODE = 'a320:JLCPCB_Barcode'
# Ribbon connectors: 2-row IDC headers, by pin count
RIBBON_SIZES = (6, 8, 10)
# Dimming lines, on PWM pins of the controller (the pots go to analog pins)
PWM_LINES = ('ANNUN_OE', 'BACKLIGHT_OE')

# Pull-up resistor of each used 74HC165 input (1/4 W)
PULL_UP = '10k'
# 74HC165: parallel inputs D0..D7, serial in (DS), out (Q7), load (~PL), clock (CP), enable (~CE)
SR_INPUTS = ('11', '12', '13', '14', '3', '4', '5', '6')
# TLC5917: outputs OUT0..OUT7
LED_OUTPUTS = ('5', '6', '7', '8', '9', '10', '11', '12')
# Korry switch LEDs: upper and lower cathodes and anodes
KORRY_CATHODES = ('1', '9')
KORRY_ANODES = ('2', '10')
# Where the board says which colour of LED goes in, beside each LED (footprint coordinates, y down), and how
KORRY_COLOUR_MARKS = ((5.75, -5.0), (5.75, 5.08))
COLOUR_CODES = {'red': 'RED', 'amber': 'AMB', 'green': 'GRN', 'blue': 'BLU', 'white': 'WHT'}
# The FIRE pushbutton's four red LEDs, in series from +12V, by their (anode, cathode) pins: upper left, lower left,
# lower right, then upper right, whose cathode goes to the driver's output. Four red LEDs take about 8 V, which leaves
# the TLC5917 its headroom. Beside each, as a Korry's, the board says it is red.
FIRE_LEDS = (('2', '1'), ('10', '9'), ('20', '19'), ('12', '11'))
FIRE_COLOUR_MARKS = ((-15.75, -5.0), (-15.75, 5.08), (15.75, 5.08), (15.75, -5.0))
# TLC5917 current: I = 15 * 1.25 V / R-EXT, about 12 mA with 1.6k
REXT = '1.6k'
# 7-segment displays: MAX7219 chips on their own lines of the input ribbon
DISPLAY_LINES = ('DISP_DIN', 'DISP_CLK', 'DISP_CS')
DIGITS_PER_DRIVER = 8
# MAX7219 pins: segments and digit lines DIG_0 to DIG_7
MAX7219_SEGMENTS = {'A': '14', 'B': '16', 'C': '20', 'D': '23', 'E': '21', 'F': '15', 'G': '17', 'DP': '22'}
MAX7219_DIGITS = ('2', '11', '6', '7', '3', '10', '5', '8')
# MAX7219 segment current set by RSET to V+: about 20 mA with 27k
RSET = '27k'
# On each display line from the Arduino, by the MAX7219s: they run from the power cable's +5VL, so with the 12 V off
# the Arduino's lines would feed them through their inputs' clamp diodes. Under 1 mA then.
DISPLAY_SERIES = '4.7k'
# Kingbright SC39-11 single digit, common cathode: segment pins and the two cathode pins
DIGIT = 'Display_Character:SC39-11EWA'
DIGIT_PITCH = 10.5  # mm, as the faceplate's display_digit_pitch
SILK_LINES = 12  # at most, in a block of text printed on a board's back
DIGIT_SEGMENTS = {'A': '10', 'B': '9', 'C': '7', 'D': '5', 'E': '4', 'F': '2', 'G': '1', 'DP': '6'}
DIGIT_CATHODES = ('3', '8')
# Lorlin CK rotary switch symbol by number of ways: each has a fixed stop on its last way
ROTARY_SWITCHES = {3: 'a320:SW_Rotary_4x3', 12: 'Switch:SW_Rotary_1x12'}
# Toggle switch type by (positions, momentary)
SWITCH_TYPES = {(2, False): 'ON-ON', (2, True): 'ON-(ON)', (3, False): 'ON-OFF-ON', (3, True): '(ON)-OFF-(ON)'}


@dataclass(frozen=True)
class Backlight:
    """Panel backlight: LEDs spread over the board about `pitch` mm apart, in strings on 12 V.

    Each string takes one LED driver output. Three white LEDs (about 3 V each)
    leave the TLC5917 enough headroom on 12 V.
    """

    pitch: float = 30
    leds_per_string: int = 3


# The supply rails. +5V is the Arduino's, from the PC's USB, on the ribbons: the panels' chips, buttons and pots, so
# that the Arduino's pins meet chips it powers itself, and the pots share its ADC's reference. +5VL is the controller's
# regulator's, on the power cable: the Korry LEDs, and the display drivers, which feed their segments' current.
RAILS = ('+5V', '+5VL', '+12V', 'GND')


@dataclass(frozen=True)
class Cable:
    """A cable to the controller board: the line on each of its connector's pins, pin 1 first."""

    name: str
    lines: tuple[str, ...]

    @property
    def pinout(self) -> dict[str, str]:
        return {str(pin): line for pin, line in enumerate(self.lines, 1)}

    @property
    def signals(self) -> list[str]:
        return [line for line in self.lines if line not in RAILS]

    @property
    def lib_id(self) -> str:
        if self == POWER:
            return f'Connector_Generic:Conn_01x{len(self.lines):02d}'
        return f'Connector_Generic:Conn_02x{len(self.lines) // 2:02d}_Odd_Even'

    @property
    def footprint(self) -> str:
        if self == POWER:
            return FOOTPRINTS['power']
        return f'Connector_IDC:IDC-Header_2x{len(self.lines) // 2:02d}_P2.54mm_Vertical'


def ribbon(name: str, signals: Sequence[str]) -> Cable:
    """A ribbon with +5 V and ground on pins 1 and 2, then the signals, padded with ground."""
    lines = ['+5V', 'GND', *signals]
    size = next((size for size in RIBBON_SIZES if size >= len(lines)), None)
    if size is None:
        raise ValueError(f'{name} ribbon: {len(signals)} signals, at most {RIBBON_SIZES[-1] - 2}')
    return Cable(name, tuple(lines + ['GND'] * (size - len(lines))))


# The power cable: the backlight's 12 V and the LEDs' 5 V, from the controller's power input
POWER = Cable('Power', ('+12V', '+5VL', 'GND'))


@dataclass(frozen=True)
class Assignment:
    device: str  # MobiFlight device: 'IN_A', 'IN_B', 'LED', or an analog line
    number: int  # MobiFlight pin number within the device
    component: str
    signal: str  # contact or LED name
    detail: str = ''  # an input's action (latching, momentary or unused), an LED's colour


@dataclass
class PanelCircuit(Circuit):
    assignments: list[Assignment] = field(default_factory=list)
    cables: list[Cable] = field(default_factory=list)


def net_name(component_id: str, signal: str) -> str:
    base = re.sub(r'[^A-Za-z0-9]+', '_', component_id).strip('_').upper()
    return f'{base}_{signal.upper()}'


@dataclass
class _Refs:
    counters: dict[str, int] = field(default_factory=dict)

    def next(self, prefix: str) -> str:
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        return f'{prefix}{self.counters[prefix]}'


def _contacts(component: Component) -> list[tuple[str, str]]:
    """The (signal name, pin) inputs of a switch."""
    if isinstance(component, FlipSwitch):
        # Common on B; a 2-position switch only needs one side
        return [('A', '1'), ('C', '3')] if component.positions == 3 else [('C', '3')]
    if isinstance(component, (KorrySwitch, FirePushButton)):
        return [('PUSH', '4')]  # a FIRE pushbutton's left switch
    if isinstance(component, PushButton):
        return [('PUSH', '1')]
    if isinstance(component, RotarySelector):
        # Positions on pins 1 to n, common on 13: the 1P12T's pole, or the first pole of a multi-pole switch
        return [(position, str(i + 1)) for i, position in enumerate(component.positions)]
    return []


def _action(component: Component) -> str:
    """Whether a switch's inputs stay on, as a toggle's or selector's position or a latched Korry, or not."""
    if isinstance(component, KorryLight):
        return 'unused'
    if isinstance(component, (PushButton, FirePushButton)):
        return 'momentary'
    if isinstance(component, (FlipSwitch, KorrySwitch)) and component.momentary:
        return 'momentary'
    return 'latching'


def _leds(component: Component) -> list[tuple[str, str, str]]:
    """The (signal name, cathode pin, colour) LEDs of a component."""
    if isinstance(component, KorrySwitch):
        return [(light[0], pin, light[1]) for light, pin in zip(component.lights, KORRY_CATHODES, strict=True) if light]
    if isinstance(component, FirePushButton):
        return [('FIRE', FIRE_LEDS[-1][1], 'red')]
    return []


def panel_circuit(
    project: str,
    title: str,
    components: Sequence[Component],
    backlight: Backlight | None = None,
    generator: str = '',
    leds: Sequence[Point] = (),
    screws: Sequence[Point] = (),
) -> PanelCircuit:
    """The board of a panel: `leds` and `screws` are the positions of the backlight LEDs and mounting holes."""
    refs = _Refs()
    parts: list[Part] = []
    assignments: list[Assignment] = []
    inputs: list[tuple[str, str, str, str]] = []  # (net, component id, signal, action)
    outputs: list[tuple[str, str, str, str]] = []  # (net, component id, signal, colour)
    pots: list[tuple[str, str]] = []  # (net, component id)
    contacts: dict[str, tuple[Part, str]] = {}  # each input net's switch, and the pin it's on

    # Panel components
    for component in components:
        count = len(parts)
        nets: dict[str, str] = {}
        for signal, pin in _contacts(component):
            nets[pin] = net_name(component.id, signal)
            inputs.append((nets[pin], component.id, signal, _action(component)))
        for signal, pin, colour in _leds(component):
            nets[pin] = net_name(component.id, signal)
            outputs.append((nets[pin], component.id, signal, colour))
        if isinstance(component, FlipSwitch):
            nets['2'] = 'GND'
            kind = SWITCH_TYPES[component.positions, component.momentary]
            parts.append(
                Part(
                    refs.next('SW'),
                    'Switch:SW_SPDT',
                    component.id,
                    FOOTPRINTS['toggle'],
                    nets,
                    'Toggle switches',
                    {'Type': kind},
                    position=(component.x, component.y),
                )
            )
        elif isinstance(component, KorrySwitch):
            nets['3'] = 'GND'
            for legend, anode in zip(component.legends, KORRY_ANODES, strict=True):
                if legend:
                    nets[anode] = '+5VL'
            parts.append(
                Part(
                    refs.next('SW'),
                    'a320:Korry_Switch',
                    component.id,
                    FOOTPRINTS['korry'],
                    nets,
                    'Korry switches',
                    # Its switch, the LEDs' colours, upper / lower, and on the board, beside each LED, which one goes in
                    {
                        'Type': 'momentary' if component.momentary else 'latching',
                        'LEDs': ' / '.join(light[1] if light else 'none' for light in component.lights),
                    },
                    position=(component.x, component.y),
                    marks=tuple(
                        (COLOUR_CODES[light[1]], *at)
                        for light, at in zip(component.lights, KORRY_COLOUR_MARKS, strict=True)
                        if light
                    ),
                )
            )
        elif isinstance(component, FirePushButton):
            nets['3'] = 'GND'
            anode = '+12V'
            for index, (anode_pin, cathode_pin) in enumerate(FIRE_LEDS):
                nets[anode_pin] = anode
                if index < len(FIRE_LEDS) - 1:
                    anode = nets[cathode_pin] = f'{net_name(component.id, "LED")}_{index + 1}'
            parts.append(
                Part(
                    refs.next('SW'),
                    'a320:Fire_Switch',
                    component.id,
                    FOOTPRINTS['fire'],
                    nets,
                    'FIRE pushbuttons',
                    {'Type': 'momentary', 'LEDs': 'red, 4 in series'},
                    position=(component.x, component.y),
                    marks=tuple((COLOUR_CODES['red'], *at) for at in FIRE_COLOUR_MARKS),
                )
            )
        elif isinstance(component, PushButton):
            nets['2'] = 'GND'
            parts.append(
                Part(
                    refs.next('SW'),
                    'Switch:SW_Push',
                    component.id,
                    FOOTPRINTS['pushbutton'],
                    nets,
                    'Pushbuttons',
                    {'Type': 'momentary'},
                    position=(component.x, component.y),
                )
            )
        elif isinstance(component, RotarySelector):
            nets['13'] = 'GND'
            parts.append(
                Part(
                    refs.next('SW'),
                    ROTARY_SWITCHES[len(component.positions)],
                    component.id,
                    FOOTPRINTS['rotary'],
                    nets,
                    'Rotary selectors',
                    {'Positions': ' / '.join(component.positions)},
                    position=(component.x, component.y),
                )
            )
        elif isinstance(component, Potentiometer):
            if len(pots) == len(POTS):
                raise ValueError(f'{component.id}: the output cable carries at most {len(POTS)} pots')
            net = POTS[len(pots)]
            pots.append((net, component.id))
            nets = {'1': 'GND', '2': net, '3': '+5V', 'MP': 'GND'}
            parts.append(
                Part(
                    refs.next('RV'),
                    'Device:R_Potentiometer_MountingPin',
                    component.id,
                    FOOTPRINTS['pot'],
                    nets,
                    'Potentiometers',
                    {'Resistance': '10k'},
                    position=(component.x, component.y),
                )
            )
        if len(parts) > count:
            switch = parts[-1]
            contacts.update({switch.nets[pin]: (switch, pin) for _, pin in _contacts(component)})

    if len({net for net, *_ in inputs + outputs}) != len(inputs) + len(outputs):
        raise ValueError('component ids collide once turned into net names')

    # Backlight: strings of LEDs from +12V to a driver output
    backlight_outputs: list[tuple[str, str, str, str]] = []
    if backlight:
        per_string = backlight.leds_per_string
        if len(leds) % per_string:
            raise ValueError(f'{len(leds)} backlight LEDs: not a whole number of strings of {per_string}')
        for string in range(len(leds) // per_string):
            anode = '+12V'
            for led in range(per_string):
                last = led == per_string - 1
                cathode = f'BACKLIGHT_{string}' if last else f'BACKLIGHT_{string}_{led}'
                parts.append(
                    Part(
                        refs.next('D'),
                        'Device:LED',
                        'LED',
                        FOOTPRINTS['led'],
                        {'2': anode, '1': cathode},
                        'Backlight',
                        position=leds[string * per_string + led],
                    )
                )
                anode = cathode
            backlight_outputs.append((f'BACKLIGHT_{string}', 'Backlight', f'string {string}', ''))

    # Input shift registers
    chips = math.ceil(len(inputs) / 8)
    if chips > CHIPS_PER_CHAIN * len(INPUT_CHAINS):
        raise ValueError(f'{len(inputs)} inputs: a panel has at most {8 * CHIPS_PER_CHAIN * len(INPUT_CHAINS)}')
    input_lines: list[str] = []
    output_lines: list[str] = []
    remaining = list(inputs)
    for chain in INPUT_CHAINS:
        count = min(CHIPS_PER_CHAIN, math.ceil(len(remaining) / 8))
        if count == 0:
            break
        prefix = f'IN_{chain}'
        input_lines += [f'{prefix}_CLK', f'{prefix}_LATCH', f'{prefix}_DATA']
        for module in range(count):
            data = f'{prefix}_DATA' if module == 0 else f'{prefix}_SERIAL_{module}'
            serial_in = 'GND' if module == count - 1 else f'{prefix}_SERIAL_{module + 1}'
            ref = refs.next('U')
            nets = {
                '1': f'{prefix}_LATCH',
                '2': f'{prefix}_CLK',
                '15': 'GND',
                '10': serial_in,
                '9': data,
                '16': '+5V',
                '8': 'GND',
            }
            pull_ups: list[str] = []
            for bit, pin in enumerate(SR_INPUTS):
                if remaining:
                    net, component_id, signal, action = remaining.pop(0)
                    assignments.append(Assignment(prefix, 8 * module + bit, component_id, signal, action))
                    pull_ups.append(net)
                else:
                    net = '+5V'  # An unused input reads as released
                nets[pin] = net
            parts.append(Part(ref, '74xx:74HC165', '74HC165', FOOTPRINTS['dip16'], nets, 'Input shift registers'))
            # Each pull-up next to the switch it pulls up, wired to its contact
            for net in pull_ups:
                switch, pin = contacts[net]
                parts.append(
                    Part(
                        refs.next('R'),
                        'Device:R',
                        PULL_UP,
                        FOOTPRINTS['resistor'],
                        {'1': '+5V', '2': net},
                        switch.section,
                        near=switch.ref,
                        attached=(switch.ref, pin),
                    )
                )
            parts.append(_decoupling(refs, 'Input shift registers', ref))

    # LED drivers: Korry LEDs first, then the backlight, each group with its own dimming line
    groups = [('ANNUN_OE', outputs), ('BACKLIGHT_OE', backlight_outputs)]
    led_chain: list[tuple[str, list[tuple[str, str, str, str]]]] = []
    for oe, group in groups:
        for start in range(0, len(group), 8):
            led_chain.append((oe, group[start : start + 8]))
    if led_chain:
        output_lines += ['LED_CLK', 'LED_LATCH', 'LED_DATA']
        output_lines += [oe for oe, group in groups if group]
    for module, (oe, driven) in enumerate(led_chain):
        ref = refs.next('U')
        nets = {
            '2': 'LED_DATA' if module == 0 else f'LED_SERIAL_{module}',
            '3': 'LED_CLK',
            '4': 'LED_LATCH',
            '13': oe,
            '15': f'{ref}_REXT',
            '16': '+5V',
            '1': 'GND',
        }
        if module < len(led_chain) - 1:
            nets['14'] = f'LED_SERIAL_{module + 1}'
        for bit, (net, component_id, signal, colour) in enumerate(driven):
            nets[LED_OUTPUTS[bit]] = net
            assignments.append(Assignment('LED', 8 * module + bit, component_id, signal, colour))
        parts.append(Part(ref, 'Driver_LED:TLC5917', 'TLC5917', FOOTPRINTS['dip16'], nets, 'LED drivers'))
        parts.append(
            Part(
                refs.next('R'),
                'Device:R',
                REXT,
                FOOTPRINTS['resistor'],
                {'1': f'{ref}_REXT', '2': 'GND'},
                'LED drivers',
                near=ref,
                attached=(ref, '15'),
            )
        )
        parts.append(_decoupling(refs, 'LED drivers', ref))

    displays = [c for c in components if isinstance(c, SevenSegmentDisplay)]
    _displays(displays, refs, parts, assignments)
    if displays:
        input_lines += DISPLAY_LINES

    for net, component_id in pots:
        output_lines.append(net)
        assignments.append(Assignment(net, 0, component_id, 'wiper'))

    # Cables and power
    cables = []
    if input_lines:
        cables.append(ribbon('Inputs', input_lines))
    if output_lines:
        cables.append(ribbon('Outputs', output_lines))
    if backlight or any(rail in part.nets.values() for part in parts for rail in ('+5VL', '+12V')):
        cables.append(POWER)
    connectors = {}
    for cable in cables:
        connectors[cable.name] = refs.next('J')
        parts.append(
            Part(connectors[cable.name], cable.lib_id, f'{cable.name} cable', cable.footprint, cable.pinout, 'Cables')
        )
    parts.append(
        Part(
            refs.next('C'),
            'Device:C_Polarized',
            '10u',
            FOOTPRINTS['electrolytic'],
            {'1': '+5V', '2': 'GND'},
            'Cables',
            near=next(iter(connectors.values()), None),
        )
    )
    rails = ['+5V', 'GND']
    if POWER in cables:
        for rail in ('+12V', '+5VL'):
            parts.append(
                Part(
                    refs.next('C'),
                    'Device:C_Polarized',
                    '10u',
                    FOOTPRINTS['electrolytic'],
                    {'1': rail, '2': 'GND'},
                    'Cables',
                    near=connectors[POWER.name],
                )
            )
            rails.append(rail)
    for position in screws:
        parts.append(
            Part(
                refs.next('H'),
                'Mechanical:MountingHole',
                'MountingHole',
                FOOTPRINTS['screw'],
                {},
                'Mounting',
                position=position,
            )
        )
    parts.append(Part(refs.next('QR'), BARCODE, 'JLCPCB_Barcode', FOOTPRINTS['barcode'], {}, 'Marking'))
    for rail in rails:
        parts.append(Part(refs.next('#FLG'), 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': rail}, 'Cables'))

    order = [
        'Cables',
        'Toggle switches',
        'Korry switches',
        'FIRE pushbuttons',
        'Pushbuttons',
        'Rotary selectors',
        'Potentiometers',
        'Input shift registers',
        'LED drivers',
        'Displays',
        'Backlight',
        'Mounting',
        'Marking',
    ]
    parts.sort(key=lambda part: order.index(part.section))
    for part in parts:
        part.datasheet = DATASHEETS.get(part.footprint)
    add_part_numbers(parts)
    return PanelCircuit(project, title, parts, generator, assignments, cables)


def add_part_numbers(parts: list[Part]) -> None:
    """Give each part what to order, from PART_NUMBERS: its `Manufacturer` and `MPN` fields, and its `DigiKey` page."""
    for part in parts:
        found = PART_NUMBERS.get((part.lib_id, part.value)) or PART_NUMBERS.get((part.lib_id, None))
        if found:
            part.fields['Manufacturer'], part.fields['MPN'] = found
            if found[1] in DIGIKEY_PAGES:
                part.fields['DigiKey'] = DIGIKEY_PAGES[found[1]]


def _displays(
    displays: list[SevenSegmentDisplay], refs: _Refs, parts: list[Part], assignments: list[Assignment]
) -> None:
    """MAX7219 chips for the displays, a display never spanning two chips."""
    drivers: list[list[SevenSegmentDisplay]] = []
    for display in displays:
        if not drivers or sum(d.digits for d in drivers[-1]) + display.digits > DIGITS_PER_DRIVER:
            drivers.append([])
        drivers[-1].append(display)
    for module, group in enumerate(drivers):
        ref = refs.next('U')
        prefix = f'DISP_{module}'
        nets = {
            '1': 'DISP_CHAIN_DIN' if module == 0 else f'DISP_SERIAL_{module}',
            '13': 'DISP_CHAIN_CLK',
            '12': 'DISP_CHAIN_CS',
            '18': f'{ref}_ISET',
            '19': '+5VL',  # it feeds the segments' current
            '4': 'GND',
            '9': 'GND',
        }
        if module < len(drivers) - 1:
            nets['24'] = f'DISP_SERIAL_{module + 1}'
        nets.update({pin: f'{prefix}_SEG_{segment}' for segment, pin in MAX7219_SEGMENTS.items()})
        # Left to right on descending digit lines, as MobiFlight fills them
        line = sum(d.digits for d in group)
        for display in group:
            for digit in range(display.digits):
                line -= 1
                cathode = f'{prefix}_DIG_{line}'
                nets[MAX7219_DIGITS[line]] = cathode
                digit_nets = {pin: f'{prefix}_SEG_{segment}' for segment, pin in DIGIT_SEGMENTS.items()}
                digit_nets.update(dict.fromkeys(DIGIT_CATHODES, cathode))
                # Behind the display's window, centered on it
                x = display.x + (digit - (display.digits - 1) / 2) * DIGIT_PITCH
                part = Part(
                    refs.next('DS'),
                    DIGIT,
                    display.id,
                    FOOTPRINTS['digit'],
                    digit_nets,
                    'Displays',
                    position=(x, display.y),
                )
                part.fields['Digit'] = str(digit + 1)
                parts.append(part)
                assignments.append(Assignment('DISPLAY', 8 * module + line, display.id, f'digit {digit + 1}'))
        parts.append(Part(ref, 'Driver_LED:MAX7219', 'MAX7219', FOOTPRINTS['dip24'], nets, 'Displays'))
        if module == 0:
            # The lines from the Arduino, each through its resistor, by the first chip
            for cable_line, input_pin in (('DISP_DIN', '1'), ('DISP_CLK', '13'), ('DISP_CS', '12')):
                parts.append(
                    Part(
                        refs.next('R'),
                        'Device:R',
                        DISPLAY_SERIES,
                        FOOTPRINTS['resistor'],
                        {'1': nets[input_pin], '2': cable_line},
                        'Displays',
                        near=ref,
                        attached=(ref, input_pin),
                    )
                )
        parts.append(
            Part(
                refs.next('R'),
                'Device:R',
                RSET,
                FOOTPRINTS['resistor'],
                {'1': f'{ref}_ISET', '2': '+5VL'},
                'Displays',
                near=ref,
                attached=(ref, '18'),
            )
        )
        parts.append(_decoupling(refs, 'Displays', ref, rail='+5VL'))
        parts.append(
            Part(
                refs.next('C'),
                'Device:C_Polarized',
                '10u',
                FOOTPRINTS['electrolytic'],
                {'1': '+5VL', '2': 'GND'},
                'Displays',
                near=ref,
            )
        )


def _decoupling(refs: _Refs, section: str, near: str, rail: str = '+5V') -> Part:
    return Part(
        refs.next('C'), 'Device:C', '100n', FOOTPRINTS['capacitor'], {'1': rail, '2': 'GND'}, section, near=near
    )


def _modules(count: int) -> str:
    return f'{count} module' if count == 1 else f'{count} modules'


@dataclass(frozen=True)
class SilkBlock:
    """A block of text printed on a board's back: a cable's pinout next to its connector, or a part of the I/O map."""

    lines: tuple[str, ...]  # a title, then the entries
    near: str  # the connector of the cable it's about, on the panel's board


def map_blocks(circuit: PanelCircuit, max_lines: int = SILK_LINES) -> list[SilkBlock]:
    """The MobiFlight I/O map in short blocks of text for the silkscreen: inputs, outputs, displays and pots.

    The controller board prints them, under the panel's port. A section longer than `max_lines` entries is split
    in several blocks, each with the section's title.
    """
    return [block for block in _silk_blocks(circuit, max_lines) if not block.lines[0].endswith(' CABLE')]


def cable_blocks(circuit: PanelCircuit, max_lines: int = SILK_LINES) -> list[SilkBlock]:
    """Each cable's pinout, for the silkscreen next to its connector on the panel's board."""
    return [block for block in _silk_blocks(circuit, max_lines) if block.lines[0].endswith(' CABLE')]


def _silk_blocks(circuit: PanelCircuit, max_lines: int) -> list[SilkBlock]:
    """The I/O map's sections, then the cables' pinouts, in blocks of at most `max_lines` entries."""
    connectors = {
        cable.name: part.ref
        for cable in circuit.cables
        for part in circuit.parts
        if part.lib_id == cable.lib_id and part.value == f'{cable.name} cable'
    }
    by_device: dict[str, list[Assignment]] = {}
    for assignment in circuit.assignments:
        by_device.setdefault(assignment.device, []).append(assignment)

    sections: list[tuple[str, list[str], str]] = []  # title, entries, cable
    for chain in INPUT_CHAINS:
        entries = [f'{a.number} {a.component} {a.signal}' for a in by_device.get(f'IN_{chain}', [])]
        if entries:
            sections.append((f'INPUTS {chain}', entries, 'Inputs'))
    leds = by_device.get('LED', [])
    entries = [f'{a.number} {a.component} {a.signal}' for a in leds if a.component != 'Backlight']
    backlight = [a.number for a in leds if a.component == 'Backlight']
    if backlight:
        entries.append(f'{backlight[0]}-{backlight[-1]} BACKLIGHT')
    if entries:
        sections.append(('OUTPUTS', entries, 'Outputs'))
    digits: dict[str, list[int]] = {}
    for a in by_device.get('DISPLAY', []):
        digits.setdefault(a.component, []).append(a.number)
    if digits:
        entries = [f'{n[0] // 8}: {" ".join(str(d % 8) for d in n)} {component}' for component, n in digits.items()]
        sections.append(('DISPLAYS', entries, 'Inputs'))
    analog = [f'{a.device} {a.component}' for a in circuit.assignments if a.device in POTS]
    if analog:
        sections.append(('ANALOG', analog, 'Outputs'))
    for cable in circuit.cables:
        entries = [f'{pin} {line}' for pin, line in cable.pinout.items()]
        sections.append((f'{connectors[cable.name]} {cable.name.upper()} CABLE', entries, cable.name))

    blocks = []
    for title, entries, cable_name in sections:
        for start in range(0, len(entries), max_lines):
            blocks.append(SilkBlock((title, *entries[start : start + max_lines]), connectors[cable_name]))
    return blocks


def io_map(circuit: PanelCircuit) -> str:
    """MobiFlight configuration for the panel, as Markdown."""
    lines = [
        f'# {circuit.title}: MobiFlight I/O map',
        '',
        f'Generated by `{circuit.generator}`: do not edit by hand. The Arduino pins behind each line of the cables',
        'are in the controller board pin map.',
    ]
    by_device: dict[str, list[Assignment]] = {}
    for assignment in circuit.assignments:
        by_device.setdefault(assignment.device, []).append(assignment)

    for chain in INPUT_CHAINS:
        device = f'IN_{chain}'
        if device not in by_device:
            continue
        modules = sum(
            1 for part in circuit.parts if part.lib_id == '74xx:74HC165' and part.nets['2'] == f'{device}_CLK'
        )
        lines += [
            '',
            f'## Input shift register {chain}',
            '',
            f'Input cable `{device}_LATCH`, `{device}_CLK`, `{device}_DATA`; {_modules(modules)} (74HC165).',
            'An input reads low while on: a latching one stays on (a latched pushbutton, a toggle or selector',
            "position), a momentary one only while held; a light's is unused.",
            '',
            '| Input | Component | Contact | Action |',
            '| ---: | --- | --- | --- |',
        ]
        lines += [f'| {a.number} | {a.component} | {a.signal} | {a.detail} |' for a in by_device[device]]

    if 'LED' in by_device:
        modules = sum(1 for part in circuit.parts if part.lib_id == 'Driver_LED:TLC5917')
        lines += [
            '',
            '## Output shift register',
            '',
            f'Output cable `LED_LATCH`, `LED_CLK`, `LED_DATA`; {_modules(modules)} (TLC5917).',
            'Dim the Korry LEDs with a PWM output on `ANNUN_OE` and the backlight on `BACKLIGHT_OE` (active low).',
            '',
            '| Output | Component | LED | Colour |',
            '| ---: | --- | --- | --- |',
        ]
        lines += [f'| {a.number} | {a.component} | {a.signal} | {a.detail} |' for a in by_device['LED']]

    if 'DISPLAY' in by_device:
        modules = sum(1 for part in circuit.parts if part.lib_id == 'Driver_LED:MAX7219')
        lines += [
            '',
            '## 7-segment displays',
            '',
            f'LED 7-segment (MAX7219), {_modules(modules)}: input cable `DISP_DIN`, `DISP_CLK`, `DISP_CS`.',
            '',
            '| Component | Module | Digits, left to right |',
            '| --- | ---: | --- |',
        ]
        digits: dict[str, list[int]] = {}
        for a in by_device['DISPLAY']:
            digits.setdefault(a.component, []).append(a.number)
        for component, numbers in digits.items():
            lines.append(f'| {component} | {numbers[0] // 8} | {", ".join(str(n % 8) for n in numbers)} |')

    analog = [a for a in circuit.assignments if a.device in POTS]
    if analog:
        lines += ['', '## Analog inputs', '', '| Line | Component |', '| --- | --- |']
        lines += [f'| `{a.device}` | {a.component} |' for a in analog]
    lines += [
        '',
        '## Cables',
        '',
        'Straight cables: each pin of the panel connector goes to the same pin of the controller port.',
        '',
        '| Cable | Connector | Pinout |',
        '| --- | --- | --- |',
    ]
    for cable in circuit.cables:
        connector = cable.footprint.split(':')[1]
        pinout = ', '.join(f'{pin} `{line}`' for pin, line in cable.pinout.items())
        lines.append(f'| {cable.name} | {connector} | {pinout} |')
    return '\n'.join(lines) + '\n'
