"""MobiFlight's configuration of the controller, written from the panels' circuits: its devices and its project.

MobiFlight takes two files. The Arduino's devices (`.mfmc`, XML) are uploaded onto it: the shift registers, the pots
and the dimming lines, on their pins. The project (`.mfproj`, JSON) links each input and output of those devices to
the simulator. Both are written as MobiFlight 11.4 saves them.

A panel's links to an aircraft are `Binding`s, by component id: what the component's contacts or knob send, and the
variable that lights each of its legends, in the simulator's calculator code (RPN). Which input reads which contact
comes from the panel's circuit, so a link names a control, never a number.

When it starts, MobiFlight has the Arduino send every open contact's release, then every closed one's press, so that
the simulator follows the toggles and the rotary selectors. A pushbutton's release must then do nothing unless it was
pressed.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from xml.sax.saxutils import quoteattr

from panel.commons.electronics import INPUT_CHAINS, POTS, Assignment, PanelCircuit

SCHEMA_VERSION = '0.11'  # the project files', of MobiFlight 11.4
_UUID_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, 'https://github.com/gehel/a320-cockpit/mobiflight')

# MobiFlight's limits on a device's name, which the Arduino stores in its EEPROM
NAME_LENGTH = 16
RESERVED = ':.;,#/|'

# MobiFlight gives each board a serial number of its own. The project can't know it: MobiFlight links a project to the
# one board connected of the same name, whatever its serial, as long as it looks like one of its own
SERIAL = 'SN-000-000'

# A toggle's lever closes the contact opposite it: up, the one on pin 3 (C), at the bottom of its footprint
UP, DOWN = 'C', 'A'

# A pot's reading, 0 to 1023, falls as its knob turns clockwise: its terminals are above its shaft on the boards, which
# puts the PT01's terminal 1, its counterclockwise end, on +5V. It turns 280°, and reads linearly from 5 to 95 % of
# that (its datasheet). `@` is the reading, in an input's command
POT_MAX = 1023
POT_FRACTION = f'{POT_MAX} @ - {POT_MAX} /'  # 0 counterclockwise to 1 clockwise
POT_TURN = 280.0
POT_LINEAR = (0.05, 0.95)
_POT_START, _POT_END = (POT_TURN * end for end in POT_LINEAR)
POT_ANGLE = f'{POT_FRACTION} {_POT_END - _POT_START:g} * {_POT_START:g} +'  # degrees clockwise from its stop


@dataclass(frozen=True)
class Binding:
    """What a component does in the simulator, in calculator code."""

    press: Mapping[str, str] = field(default_factory=dict)  # by contact, once it closes
    release: Mapping[str, str] = field(default_factory=dict)  # by contact, once it opens
    turn: str | None = None  # a knob's, with `@` for its reading
    lights: Mapping[str, str] = field(default_factory=dict)  # by legend: lit when it isn't 0


def _set(variable: str, value: int) -> str:
    return f'{value} (>L:{variable})'


def _lights(lights: Mapping[str, str]) -> dict[str, str]:
    return {legend: f'(L:{variable})' for legend, variable in lights.items()}


def push(variable: str, **lights: str) -> Binding:
    """A pushbutton whose variable is 0 or 1, in or out: each push flips it. `lights` are its legends' variables."""
    return Binding(press={'PUSH': f'(L:{variable}) ! (>L:{variable})'}, lights=_lights(lights))


def hold(variable: str, **lights: str) -> Binding:
    """A pushbutton whose variable counts its presses and its releases: odd while it is held.

    It counts a press only when it is out, and a release only when it is in, so the releases MobiFlight sends at the
    start don't count.
    """

    def count(when: str) -> str:
        return f'(L:{variable}) s0 2 % 0 {when} if{{ l0 ++ (>L:{variable}) }}'

    return Binding(press={'PUSH': count('==')}, release={'PUSH': count('!=')}, lights=_lights(lights))


def toggle(variable: str, *values: int) -> Binding:
    """A toggle, its variable's values from its lowest position up: two, or three."""
    if len(values) == 2:
        down, up = values
        return Binding(press={UP: _set(variable, up)}, release={UP: _set(variable, down)})
    down, middle, up = values
    return Binding(
        press={DOWN: _set(variable, down), UP: _set(variable, up)},
        release={DOWN: _set(variable, middle), UP: _set(variable, middle)},
    )


def selector(variable: str, **values: int) -> Binding:
    """A rotary selector, its variable's value at each of its positions.

    Only the position it reaches counts: between two, every contact is open, and the variable keeps its value.
    """
    return Binding(press={position: _set(variable, value) for position, value in values.items()})


def light(**lights: str) -> Binding:
    """A light without a switch."""
    return Binding(lights=_lights(lights))


def knob(command: str) -> Binding:
    return Binding(turn=command)


@dataclass(frozen=True)
class PanelLinks:
    """A panel on the controller, and its links to the aircraft."""

    port: int
    circuit: PanelCircuit
    bindings: Mapping[str, Binding]
    pins: Mapping[str, str]  # the Arduino pin of each of its cables' lines

    def __post_init__(self) -> None:
        components = {a.component for a in self.linked}
        if components != self.bindings.keys():
            raise ValueError(f'{self.circuit.title}: {sorted(components ^ self.bindings.keys())} linked or wired only')
        for component, binding in self.bindings.items():
            wired = [a for a in self.linked if a.component == component]
            contacts = {a.signal for a in wired if a.device.startswith('IN_')}
            legends = {a.signal for a in wired if a.device == 'LED'}
            pot = any(a.device in POTS for a in wired)
            if ({*binding.press, *binding.release}, {*binding.lights}, bool(binding.turn)) != (contacts, legends, pot):
                raise ValueError(f'{component}: its link has other contacts, lights or knob than its circuit')

    @property
    def linked(self) -> list[Assignment]:
        """The inputs, outputs and pots to link: not the backlight's, nor a light's contact, which nothing presses."""
        return [a for a in self.circuit.assignments if a.component != 'Backlight' and a.detail != 'unused']

    @property
    def backlight(self) -> list[int]:
        """The backlight strings' outputs."""
        return [a.number for a in self.circuit.assignments if a.component == 'Backlight']

    def device(self, line: str) -> str:
        """A device's name, after the port, as the controller's back prints it: `P4 IN_A`."""
        return device_name(f'P{self.port} {line}')


def device_name(name: str) -> str:
    if len(name) > NAME_LENGTH or set(name) & set(RESERVED):
        raise ValueError(f"{name!r}: MobiFlight's devices take names of {NAME_LENGTH} characters, none of {RESERVED}")
    return name


def pin_number(pin: str) -> int:
    """MobiFlight's number for a Mega's pin: D42 is 42, and A0 54."""
    return int(pin[1:]) + (54 if pin.startswith('A') else 0)


def devices(board: str, panels: Sequence[PanelLinks], dimming: Mapping[str, str]) -> str:
    """The Arduino's devices, to upload: a .mfmc file. It names the board, which the project looks for."""
    items: list[tuple[str, dict[str, object]]] = [
        ('Output', {'Name': device_name(line), 'Pin': pin_number(pin)}) for line, pin in dimming.items()
    ]
    for panel in panels:
        chains = [
            *[('InputShiftRegister', f'IN_{chain}', '74xx:74HC165') for chain in INPUT_CHAINS],
            ('ShiftRegister', 'LED', 'Driver_LED:TLC5917'),
        ]
        for kind, line, chip in chains:
            if f'{line}_CLK' not in panel.pins:
                continue
            modules = sum(
                1 for part in panel.circuit.parts if part.lib_id == chip and f'{line}_CLK' in part.nets.values()
            )
            pins = {
                name: pin_number(panel.pins[f'{line}_{signal}'])
                for name, signal in (('LatchPin', 'LATCH'), ('ClockPin', 'CLK'), ('DataPin', 'DATA'))
            }
            items.append((kind, {'Name': panel.device(line), **pins, 'NumModules': modules}))
        items += [
            ('AnalogInput', {'Name': panel.device(line), 'Pin': pin_number(panel.pins[line]), 'Sensitivity': 5})
            for line in POTS
            if line in panel.pins
        ]
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">',
        '  <ModuleType>MobiFlight Mega</ModuleType>',
        f'  <ModuleName>{device_name(board)}</ModuleName>',
        '  <PowerSavingTime>600</PowerSavingTime>',
        *[
            f'  <{kind} {" ".join(f"{name}={quoteattr(str(value))}" for name, value in attributes.items())} />'
            for kind, attributes in items
        ],
        '</Config>',
    ]
    return '\n'.join(lines) + '\n'


def project(
    name: str,
    board: str,
    aircraft: tuple[str, str],
    panels: Sequence[PanelLinks],
    dimming: Mapping[str, str],
    backlight: str,
) -> str:
    """The project that links the devices to the simulator: a .mfproj file.

    `aircraft` is HubHop's vendor and name, `dimming` how far each dimming line dims its lights, 0 (full) to 255 (off),
    and `backlight` the code that lights the backlight. All of it goes in one config: MobiFlight runs only the one
    whose tab is open.
    """
    items = [item for panel in panels for item in _items(board, panel, backlight)]
    items += [
        _output(board, line, code, {'Type': 'Output', 'Pin': line, 'Brightness': 255, 'PwmMode': True})
        for line, code in dimming.items()
    ]
    vendor, model = aircraft
    document = {
        'Name': name,
        'ConfigFiles': [{'Label': board, 'ReferenceOnly': False, 'EmbedContent': True, 'ConfigItems': items}],
        'Sim': 'msfs',
        'Aircraft': [{'Name': model, 'Vendor': vendor}],
        'Features': {'FSUIPC': False, 'ProSim': False},
        '_version': SCHEMA_VERSION,
    }
    return json.dumps(document, indent=2, ensure_ascii=False) + '\n'


def _items(board: str, panel: PanelLinks, backlight: str) -> Iterable[dict[str, object]]:
    for a in panel.linked:
        binding = panel.bindings[a.component]
        if a.device == 'LED':
            yield _output(board, f'{a.component}: {a.signal}', binding.lights[a.signal], _lit(panel, [a.number]))
        elif a.device in POTS:
            assert binding.turn
            device = {'Type': 'AnalogInput', 'Name': panel.device(a.device)}
            yield _input(board, a.component, device, {'analog': {'onChange': _action(binding.turn)}})
        else:
            position = {UP: 'up', DOWN: 'down'}.get(a.signal, a.signal)
            name = a.component if a.signal == 'PUSH' else f'{a.component}: {position}'
            actions = {'onPress': binding.press.get(a.signal), 'onRelease': binding.release.get(a.signal)}
            button = {event: _action(command) for event, command in actions.items() if command}
            device = {'Type': 'Button', 'Name': f'{panel.device(a.device)}:{a.number}'}
            yield _input(board, name, device, {'button': button})
    if panel.backlight:
        yield _output(board, f'Backlight: port {panel.port}', backlight, _lit(panel, panel.backlight))


def _lit(panel: PanelLinks, numbers: Iterable[int]) -> dict[str, object]:
    pins = '|'.join(f'Output {number}' for number in numbers)
    return {'Type': 'ShiftRegister', 'Address': panel.device('LED'), 'Pin': pins, 'Brightness': 255, 'PWM': False}


def _action(command: str) -> dict[str, str]:
    return {'Type': 'MSFS2020CustomInputAction', 'Command': command}


def _input(board: str, name: str, device: Mapping[str, str], actions: Mapping[str, object]) -> dict[str, object]:
    return {**_item(board, 'InputConfigItem', name, device), **actions}


def _output(board: str, name: str, code: str, device: Mapping[str, object]) -> dict[str, object]:
    return {
        **_item(board, 'OutputConfigItem', name, device),
        'Source': {'Type': 'SimConnectSource', 'SimConnectValue': {'Value': code, 'VarType': 2}},  # 2: code
        'TestValue': {'type': 1, 'Float64': 1.0},
    }


def _item(board: str, kind: str, name: str, device: Mapping[str, object]) -> dict[str, object]:
    return {
        'Type': kind,
        'GUID': str(uuid.uuid5(_UUID_NAMESPACE, f'{board}/{name}/{json.dumps(device, sort_keys=True)}')),
        'Active': True,
        'Name': name,
        'Controller': {'Name': board, 'Serial': SERIAL},
        'Device': device,
    }
