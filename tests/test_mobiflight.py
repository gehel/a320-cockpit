"""The MobiFlight configuration: it fits the controller, and its code does what each control says."""

import json
import math
from collections.abc import Callable
from typing import Any
from xml.etree import ElementTree

import pytest

from panel.commons.controller import DIMMING_PINS
from panel.commons.mobiflight import (
    NAME_LENGTH,
    POT_LINEAR,
    POT_MAX,
    POT_TURN,
    PanelLinks,
    device_name,
    pin_number,
)
from panel.mobiflight import BACKLIGHT, BOARD, DEVICES, DIMMING, PROJECT, files, links
from panel.overhead.air_cond.fenix import BINDINGS as AIR_COND
from panel.overhead.lights import LDG_ELEV_SCALE
from panel.overhead.lights.fenix import BINDINGS as LIGHTS

BINDINGS = AIR_COND | LIGHTS

BINARY: dict[str, Callable[[float, float], float]] = {
    '+': lambda a, b: a + b,
    '-': lambda a, b: a - b,
    '*': lambda a, b: a * b,
    '/': lambda a, b: a / b,
    '%': math.fmod,
    'max': max,
    'min': min,
    '==': lambda a, b: float(a == b),
    '!=': lambda a, b: float(a != b),
    '<': lambda a, b: float(a < b),
    '>': lambda a, b: float(a > b),
}
UNARY: dict[str, Callable[[float], float]] = {'!': lambda a: float(not a), '++': lambda a: a + 1, 'near': round}


def run(code: str, variables: dict[str, float], reading: int = 0) -> float | None:
    """Run calculator code on the simulator's variables, as MobiFlight sends it, and return what it leaves."""
    tokens = code.replace('@', str(reading)).split()
    stack: list[float] = []
    registers: dict[str, float] = {}
    skipping = taken = False
    for token in tokens:
        if token == 'if{':
            taken = bool(stack.pop())
            skipping = not taken
        elif token == 'els{':
            skipping = taken
        elif token == '}':
            skipping = False
        elif skipping:
            continue
        elif token.startswith('(>L:'):
            variables[token[4:-1]] = stack.pop()
        elif token.startswith('(L:'):
            stack.append(variables.get(token[3:-1], 0.0))
        elif token in BINARY:
            b, a = stack.pop(), stack.pop()
            stack.append(BINARY[token](a, b))
        elif token in UNARY:
            stack.append(UNARY[token](stack.pop()))
        elif token == 's0':
            registers['0'] = stack[-1]
        elif token == 'l0':
            stack.append(registers['0'])
        else:
            stack.append(float(token))
    assert len(stack) <= 1
    return stack[0] if stack else None


def start(component: str, closed: set[str], variables: dict[str, float]) -> None:
    """MobiFlight's start: every open contact's release, then every closed one's press."""
    binding = BINDINGS[component]
    for contact in binding.release.keys() - closed:
        run(binding.release[contact], variables)
    for contact in closed & binding.press.keys():
        run(binding.press[contact], variables)


def items() -> list[dict[str, Any]]:
    return json.loads(PROJECT.read_text())['ConfigFiles'][0]['ConfigItems']


def test_the_files_are_up_to_date() -> None:
    for path, text in files().items():
        assert path.read_text() == text, f'{path.name}: run `python -m panel.mobiflight`'


def test_each_device_is_on_its_lines_pins() -> None:
    root = ElementTree.fromstring(DEVICES.read_text())
    assert root.findtext('ModuleName') == BOARD
    found = {device.get('Name'): device for device in root if device.get('Name')}
    lines = {'LatchPin': 'LATCH', 'ClockPin': 'CLK', 'DataPin': 'DATA'}
    expected = {}
    for panel in links():
        for line in panel.pins:
            if line.endswith('_CLK'):
                chain = line.removesuffix('_CLK')
                expected[panel.device(chain)] = {a: panel.pins[f'{chain}_{s}'] for a, s in lines.items()}
            elif line.startswith('POT_'):
                expected[panel.device(line)] = {'Pin': panel.pins[line]}
    expected |= {line: {'Pin': pin} for line, pin in DIMMING_PINS.items()}
    assert {name: {key: device.get(key) for key in expected.get(name or '', {})} for name, device in found.items()} == {
        name: {key: str(pin_number(pin)) for key, pin in pins.items()} for name, pins in expected.items()
    }


def test_the_project_links_every_used_input_and_output_once() -> None:
    root = ElementTree.fromstring(DEVICES.read_text())
    size = {device.get('Name'): 8 * int(device.get('NumModules', 0)) for device in root if device.get('Name')}
    used = []
    for item in items():
        device = item['Device']
        assert item['Controller']['Name'] == BOARD
        if device['Type'] == 'ShiftRegister':
            numbers = [int(pin.removeprefix('Output ')) for pin in device['Pin'].split('|')]
            used += [(device['Address'], number) for number in numbers]
        elif device['Type'] == 'Button':
            name, number = device['Name'].split(':')
            used.append((name, int(number)))
        else:
            used.append((device.get('Name') or device['Pin'], -1))
    assert len(used) == len(set(used))
    assert all(name in size and number < size[name] for name, number in used)
    wired = {
        (panel.device(a.device), -1 if a.device.startswith('POT_') else a.number)
        for panel in links()
        for a in panel.circuit.assignments
        if a.detail != 'unused'
    }
    assert set(used) == wired | {(line, -1) for line in DIMMING_PINS}
    assert len({item['GUID'] for item in items()}) == len(items())


def test_a_control_without_its_link_is_an_error() -> None:
    panel = links()[-1]
    assert panel.bindings == LIGHTS
    without = {component: binding for component, binding in LIGHTS.items() if component != 'DITCHING'}
    with pytest.raises(ValueError, match='DITCHING'):
        PanelLinks(panel.port, panel.circuit, without, panel.pins)
    swapped = {**LIGHTS, 'DITCHING': BINDINGS['BEACON']}
    with pytest.raises(ValueError, match='DITCHING'):
        PanelLinks(panel.port, panel.circuit, swapped, panel.pins)


def test_device_names_fit_mobiflight() -> None:
    for name in ('P4 IN:A', 'X' * (NAME_LENGTH + 1)):
        with pytest.raises(ValueError, match='names'):
            device_name(name)


@pytest.mark.parametrize(
    ('component', 'variable', 'down', 'middle', 'up'),
    [
        ('STROBE', 'S_OH_EXT_LT_STROBE', 0, 1, 2),
        ('ANN LT', 'S_OH_IN_LT_ANN_LT', 0, 1, 2),
        ('MAN V/S CTL', 'S_OH_PNEUMATIC_PRESS_MAN', 2, 1, 0),
        ('BEACON', 'S_OH_EXT_LT_BEACON', 0, None, 1),
    ],
)
def test_toggles_set_their_position_at_the_start_whatever_the_simulators(
    component: str, variable: str, down: int, middle: int | None, up: int
) -> None:
    three = middle is not None
    for closed, value in (({'A'} if three else set(), down), (set(), middle if three else down), ({'C'}, up)):
        for before in (0, 1, 2):
            variables = {variable: float(before)}
            start(component, closed, variables)
            assert variables == {variable: value}


@pytest.mark.parametrize(
    ('component', 'variable', 'positions'),
    [
        ('PACK FLOW', 'S_OH_PNEUMATIC_PACK_FLOW', ('LO', 'NORM', 'HI')),
        ('X BLEED', 'S_OH_PNEUMATIC_XBLEED_SELECTOR', ('SHUT', 'AUTO', 'OPEN')),
    ],
)
def test_selectors_set_their_position_at_the_start_and_as_they_turn(
    component: str, variable: str, positions: tuple[str, ...]
) -> None:
    for value, position in enumerate(positions):
        for before in (0, 1, 2):
            variables = {variable: float(before)}
            start(component, {position}, variables)
            assert variables == {variable: value}
    names = {item['Name'] for item in items() if item['Type'] == 'InputConfigItem'}
    assert names >= {f'{component}: {position}' for position in positions}


def test_a_push_flips_a_korry_and_the_start_leaves_it() -> None:
    push = BINDINGS['WING ANTI ICE']
    for before in (0.0, 1.0):
        variables = {'S_OH_PNEUMATIC_WING_ANTI_ICE': before}
        start('WING ANTI ICE', set(), variables)
        assert variables == {'S_OH_PNEUMATIC_WING_ANTI_ICE': before}
        run(push.press['PUSH'], variables)
        assert variables == {'S_OH_PNEUMATIC_WING_ANTI_ICE': 1 - before}


def test_apu_start_is_odd_only_while_held() -> None:
    hold = BINDINGS['APU START']
    variables = {'S_OH_ELEC_APU_START': 4.0}
    start('APU START', set(), variables)
    assert variables == {'S_OH_ELEC_APU_START': 4}
    run(hold.press['PUSH'], variables)
    assert variables == {'S_OH_ELEC_APU_START': 5}
    run(hold.release['PUSH'], variables)
    assert variables == {'S_OH_ELEC_APU_START': 6}


def _turn(component: str, degrees: float) -> float:
    """What a knob sets, turned `degrees` clockwise from its stop."""
    command = BINDINGS[component].turn
    assert command
    low, high = POT_LINEAR
    fraction = min(max((degrees / POT_TURN - low) / (high - low), 0), 1)
    variables: dict[str, float] = {}
    run(command, variables, round(POT_MAX * (1 - fraction)))
    (value,) = variables.values()
    return value


def test_ldg_elev_reads_as_its_dial_is_drawn() -> None:
    for text, angle in LDG_ELEV_SCALE.items():
        expected = -3 if text == 'AUTO' else int(text)
        if expected < 14:  # past the pot's travel
            assert _turn('LDG ELEV', LDG_ELEV_SCALE['AUTO'] - angle) == pytest.approx(expected, abs=0.05)
    assert 12 < _turn('LDG ELEV', POT_TURN) < 14


def test_ovhd_integ_lt_dims_the_backlight_from_off_to_full() -> None:
    assert _turn('OVHD INTEG LT', 0) == 0
    assert _turn('OVHD INTEG LT', POT_TURN) == 1
    for knob, lit, duty in ((0.0, 0, 255), (0.5, 1, 128), (1.0, 1, 0)):  # the line is active low
        variables = {'A_OH_LIGHTING_OVD': knob}
        assert run(BACKLIGHT, variables) == lit
        assert run(DIMMING['BACKLIGHT_OE'], variables) == duty


@pytest.mark.parametrize('zone', ['COCKPIT', 'FWD CABIN', 'AFT CABIN'])
def test_temperatures_rise_clockwise_from_cold_to_hot(zone: str) -> None:
    assert _turn(zone, 0) == 0
    assert _turn(zone, POT_TURN / 2) == pytest.approx(0.5, abs=0.01)
    assert _turn(zone, POT_TURN) == 1


def test_ann_lt_dims_the_korrys_on_dim_only() -> None:
    duties = [run(DIMMING['ANNUN_OE'], {'S_OH_IN_LT_ANN_LT': position}) for position in (0, 1, 2)]
    assert duties == [191, 0, 0]
