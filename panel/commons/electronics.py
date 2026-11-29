"""Electrical design of a panel board, from the panel description to parts and nets.

A panel board carries the toggle switches, Korry switches and pots mounted
through its faceplate. It reads the switches through 74HC165 input shift
registers, lights the Korry LEDs and the backlight through TLC5917 LED drivers,
and connects to the controller board (the Arduino) with three cables:

- an input ribbon (2x5): up to two chains of four 74HC165, 64 inputs. On a
  panel with 7-segment displays, the second chain's lines carry a MAX7219
  chain instead, and the panel has at most 32 inputs;
- an output ribbon (2x5): the TLC5917 chain, its two dimming lines (Korry LEDs
  and backlight are dimmed separately) and three pots;
- a 2-pin 12 V power cable for the backlight.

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

from panel.commons import Component, FlipSwitch, KorrySwitch, Potentiometer, RotarySelector, SevenSegmentDisplay
from panel.commons.kicad.schematic import Circuit, Part

# Cable pinouts, shared by the panel boards and the controller board
INPUT_CABLE = {
    '1': '+5V',
    '2': 'GND',
    '3': 'IN_A_CLK',
    '4': 'IN_A_LATCH',
    '5': 'IN_A_DATA',
    '6': 'GND',
    '7': 'IN_B_CLK',
    '8': 'IN_B_LATCH',
    '9': 'IN_B_DATA',
    '10': 'GND',
}
OUTPUT_CABLE = {
    '1': '+5V',
    '2': 'GND',
    '3': 'LED_CLK',
    '4': 'LED_LATCH',
    '5': 'LED_DATA',
    '6': 'ANNUN_OE',
    '7': 'BACKLIGHT_OE',
    '8': 'POT_C',
    '9': 'POT_A',
    '10': 'POT_B',
}
POWER_CABLE = {'1': '+12V', '2': 'GND'}

INPUT_CHAINS = ('A', 'B')
CHIPS_PER_CHAIN = 4  # MobiFlight's limit for an input shift register
POTS = ('POT_A', 'POT_B', 'POT_C')

FOOTPRINTS = {
    'toggle': 'a320:ToggleSwitch_MTS-102_SPDT',
    'korry': 'a320:Korry Switch',
    'pot': 'a320:Potentiometer_Bourns_PTV09A-1_Single_Vertical',
    'rotary': 'a320:rotary_switch_1P12T',
    'dip16': 'Package_DIP:DIP-16_W7.62mm',
    'dip24': 'Package_DIP:DIP-24_W7.62mm',
    'digit': 'Display_7Segment:Sx39-1xxxxx',
    'resistor_network': 'Resistor_THT:R_Array_SIP9',
    'resistor': 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal',
    'capacitor': 'Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm',
    'electrolytic': 'Capacitor_THT:CP_Radial_D5.0mm_P2.00mm',
    'led': 'LED_THT:LED_D3.0mm',
    'ribbon': 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical',
    'power': 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical',
}

# 74HC165: parallel inputs D0..D7, serial in (DS), out (Q7), load (~PL), clock (CP), enable (~CE)
SR_INPUTS = ('11', '12', '13', '14', '3', '4', '5', '6')
# TLC5917: outputs OUT0..OUT7
LED_OUTPUTS = ('5', '6', '7', '8', '9', '10', '11', '12')
# Korry switch LEDs: upper and lower cathodes and anodes
KORRY_CATHODES = ('1', '9')
KORRY_ANODES = ('2', '10')
# TLC5917 current: I = 15 * 1.25 V / R-EXT, about 12 mA with 1.6k
REXT = '1.6k'
# 7-segment displays: MAX7219 chips on the input cable's second chain lines (pin -> net)
DISPLAY_LINES = {'7': 'DISP_CLK', '8': 'DISP_CS', '9': 'DISP_DIN'}
DIGITS_PER_DRIVER = 8
# MAX7219 pins: segments and digit lines DIG_0 to DIG_7
MAX7219_SEGMENTS = {'A': '14', 'B': '16', 'C': '20', 'D': '23', 'E': '21', 'F': '15', 'G': '17', 'DP': '22'}
MAX7219_DIGITS = ('2', '11', '6', '7', '3', '10', '5', '8')
# MAX7219 segment current set by RSET to V+: about 20 mA with 27k
RSET = '27k'
# Kingbright SC39-11 single digit, common cathode: segment pins and the two cathode pins
DIGIT = 'Display_Character:SC39-11EWA'
DIGIT_SEGMENTS = {'A': '10', 'B': '9', 'C': '7', 'D': '5', 'E': '4', 'F': '2', 'G': '1', 'DP': '6'}
DIGIT_CATHODES = ('3', '8')
# Toggle switch type by (positions, momentary)
SWITCH_TYPES = {(2, False): 'ON-ON', (2, True): 'ON-(ON)', (3, False): 'ON-OFF-ON', (3, True): '(ON)-OFF-(ON)'}


@dataclass(frozen=True)
class Backlight:
    """Panel backlight: LED strings on 12 V, one LED driver output per string."""

    strings: int
    leds_per_string: int


@dataclass(frozen=True)
class Assignment:
    device: str  # MobiFlight device: 'IN_A', 'IN_B', 'LED', or an analog line
    number: int  # MobiFlight pin number within the device
    component: str
    signal: str  # contact or LED name


@dataclass
class PanelCircuit(Circuit):
    assignments: list[Assignment] = field(default_factory=list)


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
    if isinstance(component, KorrySwitch):
        return [('PUSH', '4')]
    if isinstance(component, RotarySelector):
        # Positions on pins 1 to n, common on 13
        return [(position, str(i + 1)) for i, position in enumerate(component.positions)]
    return []


def _leds(component: Component) -> list[tuple[str, str]]:
    """The (signal name, cathode pin) LEDs of a component."""
    if isinstance(component, KorrySwitch):
        return [(legend, pin) for legend, pin in zip(component.legends, KORRY_CATHODES, strict=True) if legend]
    return []


def panel_circuit(
    project: str,
    title: str,
    components: Sequence[Component],
    backlight: Backlight | None = None,
    generator: str = '',
) -> PanelCircuit:
    refs = _Refs()
    parts: list[Part] = []
    assignments: list[Assignment] = []
    inputs: list[tuple[str, str, str]] = []  # (net, component id, signal)
    outputs: list[tuple[str, str, str]] = []
    pots: list[tuple[str, str]] = []  # (net, component id)

    # Panel components
    for component in components:
        nets: dict[str, str] = {}
        for signal, pin in _contacts(component):
            nets[pin] = net_name(component.id, signal)
            inputs.append((nets[pin], component.id, signal))
        for signal, pin in _leds(component):
            nets[pin] = net_name(component.id, signal)
            outputs.append((nets[pin], component.id, signal))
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
                )
            )
        elif isinstance(component, KorrySwitch):
            nets['3'] = 'GND'
            for legend, anode in zip(component.legends, KORRY_ANODES, strict=True):
                if legend:
                    nets[anode] = '+5V'
            parts.append(
                Part(refs.next('SW'), 'a320:Korry_Switch', component.id, FOOTPRINTS['korry'], nets, 'Korry switches')
            )
        elif isinstance(component, RotarySelector):
            nets['13'] = 'GND'
            parts.append(
                Part(
                    refs.next('SW'),
                    'Switch:SW_Rotary_1x12',
                    component.id,
                    FOOTPRINTS['rotary'],
                    nets,
                    'Rotary selectors',
                    {'Positions': ' / '.join(component.positions)},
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
                )
            )

    if len({net for net, _, _ in inputs + outputs}) != len(inputs) + len(outputs):
        raise ValueError('component ids collide once turned into net names')

    # Backlight: strings of LEDs from +12V to a driver output
    backlight_outputs: list[tuple[str, str, str]] = []
    if backlight:
        for string in range(backlight.strings):
            anode = '+12V'
            for led in range(backlight.leds_per_string):
                last = led == backlight.leds_per_string - 1
                cathode = f'BACKLIGHT_{string}' if last else f'BACKLIGHT_{string}_{led}'
                parts.append(
                    Part(
                        refs.next('D'), 'Device:LED', 'LED', FOOTPRINTS['led'], {'2': anode, '1': cathode}, 'Backlight'
                    )
                )
                anode = cathode
            backlight_outputs.append((f'BACKLIGHT_{string}', 'Backlight', f'string {string}'))

    # Input shift registers: the second chain's lines go to the displays, if any
    displays = [c for c in components if isinstance(c, SevenSegmentDisplay)]
    chains = INPUT_CHAINS[:1] if displays else INPUT_CHAINS
    chips = math.ceil(len(inputs) / 8)
    if chips > CHIPS_PER_CHAIN * len(chains):
        limit = 8 * CHIPS_PER_CHAIN * len(chains)
        raise ValueError(f'{len(inputs)} inputs: the input cable carries at most {limit} on this panel')
    used_cable: set[str] = {'+5V', 'GND'}
    remaining = list(inputs)
    for chain in chains:
        count = min(CHIPS_PER_CHAIN, math.ceil(len(remaining) / 8))
        if count == 0:
            break
        prefix = f'IN_{chain}'
        used_cable |= {f'{prefix}_CLK', f'{prefix}_LATCH', f'{prefix}_DATA'}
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
            network = {'1': '+5V'}
            for bit, pin in enumerate(SR_INPUTS):
                if remaining:
                    net, component_id, signal = remaining.pop(0)
                    assignments.append(Assignment(prefix, 8 * module + bit, component_id, signal))
                else:
                    net = f'{prefix}_{8 * module + bit}_UNUSED'
                nets[pin] = net
                network[str(bit + 2)] = net
            parts.append(Part(ref, '74xx:74HC165', '74HC165', FOOTPRINTS['dip16'], nets, 'Input shift registers'))
            parts.append(
                Part(
                    refs.next('RN'),
                    'Device:R_Network08',
                    '10k',
                    FOOTPRINTS['resistor_network'],
                    network,
                    'Input shift registers',
                )
            )
            parts.append(_decoupling(refs, 'Input shift registers'))

    # LED drivers: Korry LEDs first, then the backlight, each group with its own dimming line
    groups = [('ANNUN_OE', outputs), ('BACKLIGHT_OE', backlight_outputs)]
    led_chain: list[tuple[str, list[tuple[str, str, str]]]] = []
    for oe, group in groups:
        for start in range(0, len(group), 8):
            led_chain.append((oe, group[start : start + 8]))
    for module, (oe, leds) in enumerate(led_chain):
        ref = refs.next('U')
        used_cable |= {'LED_CLK', 'LED_LATCH', 'LED_DATA', oe}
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
        for bit, (net, component_id, signal) in enumerate(leds):
            nets[LED_OUTPUTS[bit]] = net
            assignments.append(Assignment('LED', 8 * module + bit, component_id, signal))
        parts.append(Part(ref, 'Driver_LED:TLC5917', 'TLC5917', FOOTPRINTS['dip16'], nets, 'LED drivers'))
        parts.append(
            Part(
                refs.next('R'),
                'Device:R',
                REXT,
                FOOTPRINTS['resistor'],
                {'1': f'{ref}_REXT', '2': 'GND'},
                'LED drivers',
            )
        )
        parts.append(_decoupling(refs, 'LED drivers'))

    _displays(displays, refs, parts, assignments)

    for net, component_id in pots:
        used_cable.add(net)
        assignments.append(Assignment(net, 0, component_id, 'wiper'))

    # Cables and power
    cables = [
        ('Input cable', INPUT_CABLE, FOOTPRINTS['ribbon'], 'Connector_Generic:Conn_02x05_Odd_Even'),
        ('Output cable', OUTPUT_CABLE, FOOTPRINTS['ribbon'], 'Connector_Generic:Conn_02x05_Odd_Even'),
    ]
    if backlight:
        cables.append(('Power', POWER_CABLE, FOOTPRINTS['power'], 'Connector_Generic:Conn_01x02'))
    for value, pinout, footprint, lib_id in cables:
        nets = {pin: net for pin, net in pinout.items() if net in used_cable or net in ('+12V',)}
        if pinout is INPUT_CABLE and displays:
            nets.update(DISPLAY_LINES)
        parts.append(Part(refs.next('J'), lib_id, value, footprint, nets, 'Cables'))
    parts.append(
        Part(
            refs.next('C'), 'Device:C_Polarized', '10u', FOOTPRINTS['electrolytic'], {'1': '+5V', '2': 'GND'}, 'Cables'
        )
    )
    rails = ['+5V', 'GND']
    if backlight:
        parts.append(
            Part(
                refs.next('C'),
                'Device:C_Polarized',
                '10u',
                FOOTPRINTS['electrolytic'],
                {'1': '+12V', '2': 'GND'},
                'Cables',
            )
        )
        rails.append('+12V')
    for rail in rails:
        parts.append(Part(refs.next('#FLG'), 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': rail}, 'Cables'))

    order = [
        'Cables',
        'Toggle switches',
        'Korry switches',
        'Rotary selectors',
        'Potentiometers',
        'Input shift registers',
        'LED drivers',
        'Displays',
        'Backlight',
    ]
    parts.sort(key=lambda part: order.index(part.section))
    return PanelCircuit(project, title, parts, generator, assignments)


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
            '1': 'DISP_DIN' if module == 0 else f'DISP_SERIAL_{module}',
            '13': 'DISP_CLK',
            '12': 'DISP_CS',
            '18': f'{ref}_ISET',
            '19': '+5V',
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
                part = Part(refs.next('DS'), DIGIT, display.id, FOOTPRINTS['digit'], digit_nets, 'Displays')
                part.fields['Digit'] = str(digit + 1)
                parts.append(part)
                assignments.append(Assignment('DISPLAY', 8 * module + line, display.id, f'digit {digit + 1}'))
        parts.append(Part(ref, 'Driver_LED:MAX7219', 'MAX7219', FOOTPRINTS['dip24'], nets, 'Displays'))
        parts.append(
            Part(refs.next('R'), 'Device:R', RSET, FOOTPRINTS['resistor'], {'1': f'{ref}_ISET', '2': '+5V'}, 'Displays')
        )
        parts.append(_decoupling(refs, 'Displays'))
        parts.append(
            Part(
                refs.next('C'),
                'Device:C_Polarized',
                '10u',
                FOOTPRINTS['electrolytic'],
                {'1': '+5V', '2': 'GND'},
                'Displays',
            )
        )


def _decoupling(refs: _Refs, section: str) -> Part:
    return Part(refs.next('C'), 'Device:C', '100n', FOOTPRINTS['capacitor'], {'1': '+5V', '2': 'GND'}, section)


def _modules(count: int) -> str:
    return f'{count} module' if count == 1 else f'{count} modules'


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
            '',
            '| Input | Component | Contact |',
            '| ---: | --- | --- |',
        ]
        lines += [f'| {a.number} | {a.component} | {a.signal} |' for a in by_device[device]]

    if 'LED' in by_device:
        modules = sum(1 for part in circuit.parts if part.lib_id == 'Driver_LED:TLC5917')
        lines += [
            '',
            '## Output shift register',
            '',
            f'Output cable `LED_LATCH`, `LED_CLK`, `LED_DATA`; {_modules(modules)} (TLC5917).',
            'Dim the Korry LEDs with a PWM output on `ANNUN_OE` and the backlight on `BACKLIGHT_OE` (active low).',
            '',
            '| Output | Component | LED |',
            '| ---: | --- | --- |',
        ]
        lines += [f'| {a.number} | {a.component} | {a.signal} |' for a in by_device['LED']]

    if 'DISPLAY' in by_device:
        modules = sum(1 for part in circuit.parts if part.lib_id == 'Driver_LED:MAX7219')
        lines += [
            '',
            '## 7-segment displays',
            '',
            f"LED 7-segment (MAX7219), {_modules(modules)}, on the input cable's second chain lines:",
            '`IN_B_DATA` is DIN, `IN_B_CLK` is CLK, `IN_B_LATCH` is CS.',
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
    return '\n'.join(lines) + '\n'
