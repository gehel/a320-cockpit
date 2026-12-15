from collections import Counter
from itertools import pairwise

import pytest

from panel.commons import (
    RED,
    WHITE,
    FirePushButton,
    FlipSwitch,
    KorryLight,
    KorrySwitch,
    Potentiometer,
    PushButton,
    RotarySelector,
    SevenSegmentDisplay,
)
from panel.commons.electronics import (
    DISPLAY_SERIES,
    FOOTPRINTS,
    PULL_UP,
    SR_INPUTS,
    Backlight,
    PanelCircuit,
    cable_blocks,
    io_map,
    map_blocks,
    panel_circuit,
)
from panel.overhead.lights import PANEL


def _parts(board: PanelCircuit, lib_id: str) -> list:
    return [part for part in board.parts if part.lib_id == lib_id]


def test_every_switch_contact_has_its_own_input() -> None:
    board = PANEL.circuit()
    inputs = [a for a in board.assignments if a.device in ('IN_A', 'IN_B')]
    # 15 toggles, 10 of them with 3 positions, and 9 Korrys
    assert len(inputs) == 5 + 2 * 10 + 9
    assert len({(a.device, a.number) for a in inputs}) == len(inputs)
    assert Counter(a.device for a in inputs) == {'IN_A': 32, 'IN_B': 2}


def test_input_chains_follow_mobiflight() -> None:
    board = PANEL.circuit()
    chain_a = [p for p in _parts(board, '74xx:74HC165') if p.nets['2'] == 'IN_A_CLK']
    chain_b = [p for p in _parts(board, '74xx:74HC165') if p.nets['2'] == 'IN_B_CLK']
    assert (len(chain_a), len(chain_b)) == (4, 1)  # MobiFlight chains at most 4 chips
    # Module 0 drives the cable, the last module's serial input is tied low
    assert chain_a[0].nets['9'] == 'IN_A_DATA'
    assert chain_a[-1].nets['10'] == 'GND'
    for upstream, downstream in pairwise(chain_a):
        assert upstream.nets['10'] == downstream.nets['9']


def test_each_input_is_pulled_up() -> None:
    board = PANEL.circuit()
    nets = board.nets()
    pull_ups = {part.ref: part for part in _parts(board, 'Device:R') if part.value == PULL_UP}
    used = [chip.nets[pin] for chip in _parts(board, '74xx:74HC165') for pin in SR_INPUTS]
    for net in used:
        if net == '+5V':  # An unused input, tied high
            continue
        (pull_up,) = [ref for ref, _ in nets[net] if ref in pull_ups]
        assert pull_ups[pull_up].nets == {'1': '+5V', '2': net}
        assert pull_ups[pull_up].footprint == FOOTPRINTS['resistor']  # 1/4 W, axial
    assert len(pull_ups) == len([a for a in board.assignments if a.device.startswith('IN_')])


def test_led_drivers_dim_korrys_and_backlight_separately() -> None:
    board = PANEL.circuit()
    drivers = _parts(board, 'Driver_LED:TLC5917')
    assert [d.nets['13'] for d in drivers] == ['ANNUN_OE'] * 2 + ['BACKLIGHT_OE'] * 2
    leds = [a for a in board.assignments if a.device == 'LED']
    korry = [a.number for a in leds if a.component != 'Backlight']
    backlight = [a.number for a in leds if a.component == 'Backlight']
    assert korry == list(range(15))  # 9 Korrys, 3 of them with a single light
    assert backlight == list(range(16, 26))  # the backlight starts on its own module


def test_backlight_strings() -> None:
    board = PANEL.circuit()
    leds = _parts(board, 'Device:LED')
    assert len(leds) == 30  # the layout spreads them over the board, 30 mm apart
    assert sum(1 for led in leds if led.nets['2'] == '+12V') == 10


def test_pots_go_to_the_output_cable() -> None:
    board = PANEL.circuit()
    assert [a.component for a in board.assignments if a.device.startswith('POT_')] == ['LDG ELEV', 'OVHD INTEG LT']


def test_cables_carry_only_the_lines_used() -> None:
    board = panel_circuit('t', 'T', [FlipSwitch('S', 0, 0)])
    (cable,) = board.cables  # no lights, no pots, no backlight: inputs only
    assert cable.lines == ('+5V', 'GND', 'IN_A_CLK', 'IN_A_LATCH', 'IN_A_DATA', 'GND')
    assert cable.footprint == 'Connector_IDC:IDC-Header_2x03_P2.54mm_Vertical'
    (connector,) = [p for p in board.parts if p.section == 'Cables' and p.lib_id.startswith('Connector')]
    assert connector.nets == cable.pinout


def test_ribbons_grow_with_the_lines() -> None:
    board = panel_circuit(
        't',
        'T',
        [KorrySwitch('K', 0, 0), Potentiometer('P1', 0, 0), Potentiometer('P2', 0, 0)],
        Backlight(),
        leds=[(0, 0), (10, 0), (20, 0)],
    )
    inputs, outputs, power = board.cables
    assert len(inputs.lines) == 6
    assert outputs.signals == ['LED_CLK', 'LED_LATCH', 'LED_DATA', 'ANNUN_OE', 'BACKLIGHT_OE', 'POT_A', 'POT_B']
    assert outputs.lib_id == 'Connector_Generic:Conn_02x05_Odd_Even'
    assert power.lines == ('+12V', '+5VL', 'GND') and power.lib_id == 'Connector_Generic:Conn_01x03'


def test_logic_runs_from_the_arduino_and_lights_from_the_led_supply() -> None:
    """The chips, buttons and pots on the ribbons' +5V, the Arduino's; the Korry LEDs and the display drivers, which
    feed their segments, on the power cable's +5VL."""
    board = panel_circuit(
        't',
        'T',
        [KorrySwitch('K', 0, 0), Potentiometer('P', 0, 0), SevenSegmentDisplay('V', 0, 0, digits=2)],
        Backlight(),
        leds=[(0, 0), (10, 0), (20, 0)],
    )
    rail = {'74xx:74HC165': '16', 'Driver_LED:TLC5917': '16', 'Driver_LED:MAX7219': '19'}
    supplies = {part.lib_id: part.nets[rail[part.lib_id]] for part in board.parts if part.lib_id in rail}
    assert supplies == {'74xx:74HC165': '+5V', 'Driver_LED:TLC5917': '+5V', 'Driver_LED:MAX7219': '+5VL'}
    (korry,) = _parts(board, 'a320:Korry_Switch')
    assert {korry.nets['2'], korry.nets['10']} == {'+5VL'}
    (pot,) = _parts(board, 'Device:R_Potentiometer_MountingPin')
    assert pot.nets['3'] == '+5V'
    pull_ups = [part for part in board.parts if part.value == '10k' and part.lib_id == 'Device:R']
    assert pull_ups and {part.nets['1'] for part in pull_ups} == {'+5V'}
    # The ribbons carry +5V, the power cable +5VL and +12V
    inputs, outputs, power = board.cables
    assert inputs.lines[0] == outputs.lines[0] == '+5V' and '+5VL' not in inputs.lines + outputs.lines
    assert power.lines == ('+12V', '+5VL', 'GND')


def test_momentary_switch_type() -> None:
    board = panel_circuit('t', 'T', [FlipSwitch('S', 0, 0, positions=3, momentary=True)])
    (switch,) = _parts(board, 'Switch:SW_SPDT')
    assert switch.fields['Type'] == '(ON)-OFF-(ON)'


def test_limits_are_enforced() -> None:
    with pytest.raises(ValueError, match='at most 3 pots'):
        panel_circuit('t', 'T', [Potentiometer(f'P{i}', 0, 0) for i in range(4)])
    with pytest.raises(ValueError, match='at most 64'):
        panel_circuit('t', 'T', [KorrySwitch(f'K{i}', 0, 0) for i in range(65)])
    with pytest.raises(ValueError, match='collide'):
        panel_circuit('t', 'T', [KorrySwitch('ENG 1', 0, 0), KorrySwitch('ENG_1', 0, 0)])
    with pytest.raises(ValueError, match='2 or 3 positions'):
        FlipSwitch('S', 0, 0, positions=4)


def test_backlight_without_switches() -> None:
    leds = [(10 * i, 0) for i in range(6)]
    board = panel_circuit('t', 'T', [], Backlight(), leds=leds)
    assert [d.position for d in _parts(board, 'Device:LED')] == leds
    assert [d.nets['13'] for d in _parts(board, 'Driver_LED:TLC5917')] == ['BACKLIGHT_OE']
    # Strings of three in a row, from +12V to a driver output
    first, second, third = _parts(board, 'Device:LED')[:3]
    assert (first.nets['2'], first.nets['1'] == second.nets['2'], third.nets['1']) == ('+12V', True, 'BACKLIGHT_0')


def test_backlight_takes_whole_strings() -> None:
    with pytest.raises(ValueError, match='not a whole number of strings'):
        panel_circuit('t', 'T', [], Backlight(), leds=[(0, 0)] * 4)


def test_board_layout_hints() -> None:
    board = panel_circuit(
        't', 'T', [KorrySwitch('K', 50, 40), SevenSegmentDisplay('V', 100, 40, digits=2)], screws=[(5, 5)]
    )
    positions = {part.ref: part.position for part in board.parts if part.position}
    assert positions == {'SW1': (50, 40), 'DS1': (94.75, 40), 'DS2': (105.25, 40), 'H1': (5, 5)}
    nears = {part.ref: part.near for part in board.parts if part.near}
    chips = {part.ref for part in board.parts if part.ref.startswith('U')}
    assert set(nears.values()) <= chips | {'J1', 'J2', 'J3', 'SW1'}
    # Each resistor sits next to the part it supports, drawn off the pin it's wired to: the Korry's pull-up on its
    # push contact, the LED driver's on R-EXT, the display driver's on ISET and on its inputs, DIN, LOAD and CLK
    resistors = {part.ref: part for part in board.parts if part.lib_id == 'Device:R'}
    assert resistors['R1'].attached == ('SW1', '4') and nears['R1'] == 'SW1'
    for part in resistors.values():
        assert part.attached and nears[part.ref] == part.attached[0]
    assert sorted(part.attached[1] for part in resistors.values() if part.attached) == [
        '1',
        '12',
        '13',
        '15',
        '18',
        '4',
    ]


def test_rotary_selector_has_one_input_per_position() -> None:
    board = panel_circuit('t', 'T', [RotarySelector('PACK FLOW', 0, 0, ['LO', 'NORM', 'HI'])])
    (selector,) = _parts(board, 'a320:SW_Rotary_4x3')  # 3 ways: the stop leaves no other position
    assert selector.nets == {'1': 'PACK_FLOW_LO', '2': 'PACK_FLOW_NORM', '3': 'PACK_FLOW_HI', '13': 'GND'}
    assert [a.signal for a in board.assignments] == ['LO', 'NORM', 'HI']


def test_twelve_position_selector_uses_a_single_pole_switch() -> None:
    positions = [str(n) for n in range(12)]
    board = panel_circuit('t', 'T', [RotarySelector('S', 0, 0, positions)])
    (selector,) = _parts(board, 'Switch:SW_Rotary_1x12')
    assert selector.nets['12'] == 'S_11' and selector.nets['13'] == 'GND'


def test_korry_lights_follow_the_legends() -> None:
    board = panel_circuit(
        't',
        'T',
        [
            KorrySwitch('ENG 1 FIRE', 0, 0, legends=('FIRE', None)),
            KorrySwitch('TEST', 0, 0, legends=(None, None)),
        ],
    )
    fire, test = _parts(board, 'a320:Korry_Switch')
    assert fire.nets == {'4': 'ENG_1_FIRE_PUSH', '3': 'GND', '1': 'ENG_1_FIRE_FIRE', '2': '+5VL'}
    assert test.nets == {'4': 'TEST_PUSH', '3': 'GND'}
    assert [(a.component, a.signal) for a in board.assignments if a.device == 'LED'] == [('ENG 1 FIRE', 'FIRE')]


def test_korry_lights_say_their_colour() -> None:
    """Each light takes its legend's usual colour, or its own: the board and the I/O map say which LED goes in."""
    board = panel_circuit(
        't',
        'T',
        [
            KorrySwitch('X FEED', 0, 0, legends=('OPEN', ('ON', WHITE))),
            KorrySwitch('SMOKE', 0, 0, legends=(('SMOKE', RED), None)),
            KorrySwitch('TEST', 0, 0, legends=(None, None)),
        ],
    )
    feed, smoke, test = _parts(board, 'a320:Korry_Switch')
    assert feed.fields['LEDs'] == 'green / white'
    assert feed.marks == (('GRN', 5.75, -5.0), ('WHT', 5.75, 5.08))
    assert (smoke.fields['LEDs'], smoke.marks) == ('red / none', (('RED', 5.75, -5.0),))
    assert (test.fields['LEDs'], test.marks) == ('none / none', ())
    assert '| 1 | X FEED | ON | white |' in io_map(board)


def test_switches_say_whether_they_latch() -> None:
    """A Korry takes a self-locking or a momentary switch; the I/O map says which inputs stay on."""
    board = panel_circuit(
        't',
        'T',
        [
            KorrySwitch('PACK', 0, 0),
            KorrySwitch('AGENT', 0, 0, legends=('SQUIB', 'DISCH'), momentary=True),
            KorryLight('ON BAT', 0, 0, legends=('ON BAT', None)),
            FlipSwitch('V/S', 0, 0, positions=3, momentary=True),
        ],
    )
    assert [part.fields['Type'] for part in _parts(board, 'a320:Korry_Switch')] == [
        'latching',
        'momentary',
        'momentary',
    ]
    actions = [(a.component, a.signal, a.detail) for a in board.assignments if a.device == 'IN_A']
    assert actions == [
        ('PACK', 'PUSH', 'latching'),
        ('AGENT', 'PUSH', 'momentary'),
        ('ON BAT', 'PUSH', 'unused'),
        ('V/S', 'A', 'momentary'),
        ('V/S', 'C', 'momentary'),
    ]
    assert '| 2 | ON BAT | PUSH | unused |' in io_map(board)


def test_round_pushbuttons_are_tactile_switches() -> None:
    board = panel_circuit('t', 'T', [PushButton('CALLS MECH', 10, 20, text='MECH')])
    (button,) = _parts(board, 'Switch:SW_Push')
    assert button.nets == {'1': 'CALLS_MECH_PUSH', '2': 'GND'}
    assert (button.footprint, button.position) == (FOOTPRINTS['pushbutton'], (10, 20))
    assert button.fields['MPN'] == 'TS02-66-130-BK-260-LCR-D'
    assert [(a.component, a.detail) for a in board.assignments] == [('CALLS MECH', 'momentary')]


def test_a_fire_pushbutton_lights_four_red_leds_in_series_on_one_output() -> None:
    """Its left switch is read; its four red LEDs, in series from +12V, take one output, as a Korry's legend."""
    board = panel_circuit('t', 'T', [FirePushButton('ENG 1 FIRE', 10, 20)])
    (fire,) = _parts(board, 'a320:Fire_Switch')
    assert (fire.footprint, fire.position, fire.fields['Type']) == (FOOTPRINTS['fire'], (10, 20), 'momentary')
    assert fire.nets == {
        '4': 'ENG_1_FIRE_PUSH',
        '3': 'GND',
        '2': '+12V',
        '1': 'ENG_1_FIRE_LED_1',
        '10': 'ENG_1_FIRE_LED_1',
        '9': 'ENG_1_FIRE_LED_2',
        '20': 'ENG_1_FIRE_LED_2',
        '19': 'ENG_1_FIRE_LED_3',
        '12': 'ENG_1_FIRE_LED_3',
        '11': 'ENG_1_FIRE_FIRE',
    }
    assert [mark[0] for mark in fire.marks] == ['RED'] * 4
    assert [(a.device, a.component, a.signal, a.detail) for a in board.assignments] == [
        ('IN_A', 'ENG 1 FIRE', 'PUSH', 'momentary'),
        ('LED', 'ENG 1 FIRE', 'FIRE', 'red'),
    ]
    # Its LEDs take the power cable's +12V, even without a backlight
    assert 'Power' in [cable.name for cable in board.cables]


def test_a_light_needs_a_known_colour() -> None:
    with pytest.raises(ValueError, match='what colour is BLINK'):
        KorrySwitch('K', 0, 0, legends=('BLINK', None))
    with pytest.raises(ValueError, match='ON is pink'):
        KorrySwitch('K', 0, 0, legends=(None, ('ON', 'pink')))


def test_display_lines_reach_every_chained_driver_through_one_resistor() -> None:
    """The clock and load lines go to every MAX7219 of the chain, the data line to the first: each through one
    resistor, the Arduino's lines meeting no other pin."""
    displays = [SevenSegmentDisplay(f'D{n}', 0, 0, digits=3) for n in range(3)]  # 9 digits: two drivers
    board = panel_circuit('t', 'T', displays)
    first, second = _parts(board, 'Driver_LED:MAX7219')
    nets = board.nets()
    for line in ('DISP_DIN', 'DISP_CLK', 'DISP_CS'):
        pins = {pin for pin in nets[line] if pin[0].startswith(('R', 'J'))}
        assert len(pins) == 2 and len(nets[line]) == 2, line  # the cable's pin and its resistor's
    assert {first.nets['13'], first.nets['12']} == {second.nets['13'], second.nets['12']}
    assert second.nets['1'] == first.nets['24']


def test_rotary_selector_positions_are_checked() -> None:
    with pytest.raises(ValueError, match='3 or 12 positions'):
        RotarySelector('S', 0, 0, ['ONLY'])
    with pytest.raises(ValueError, match='3 or 12 positions'):
        RotarySelector('S', 0, 0, ['A', 'B', 'C', 'D'])  # A 1P12T would turn past D


def test_displays_have_their_own_lines() -> None:
    board = panel_circuit(
        't',
        'T',
        [
            SevenSegmentDisplay('BAT 1', 0, 0, digits=3),
            SevenSegmentDisplay('BAT 2', 0, 0, digits=3),
            KorrySwitch('K', 0, 0),
        ],
    )
    (driver,) = _parts(board, 'Driver_LED:MAX7219')
    nets = board.nets()
    for pin, line in (('1', 'DISP_DIN'), ('13', 'DISP_CLK'), ('12', 'DISP_CS')):
        # Each line from the cable through its resistor, drawn off the driver's pin and placed by it
        (series,) = [ref for ref, _ in nets[line] if ref.startswith('R')]
        resistor = next(part for part in board.parts if part.ref == series)
        assert resistor.value == DISPLAY_SERIES and resistor.nets['1'] == driver.nets[pin]
        assert resistor.near == driver.ref and resistor.attached == (driver.ref, pin)
    inputs = board.cables[0]
    assert inputs.signals == ['IN_A_CLK', 'IN_A_LATCH', 'IN_A_DATA', 'DISP_DIN', 'DISP_CLK', 'DISP_CS']
    # Left to right on descending digit lines, as MobiFlight writes them
    digits = [a for a in board.assignments if a.device == 'DISPLAY']
    assert [(a.component, a.number) for a in digits] == [
        ('BAT 1', 5),
        ('BAT 1', 4),
        ('BAT 1', 3),
        ('BAT 2', 2),
        ('BAT 2', 1),
        ('BAT 2', 0),
    ]
    first_digit = next(p for p in _parts(board, 'Display_Character:SC39-11EWA'))
    assert first_digit.nets['3'] == first_digit.nets['8'] == driver.nets['10']  # DIG_5
    assert first_digit.nets['10'] == driver.nets['14']  # segment A


def test_displays_spread_over_drivers_without_splitting() -> None:
    board = panel_circuit('t', 'T', [SevenSegmentDisplay(f'D{i}', 0, 0, digits=3) for i in range(3)])
    first, second = _parts(board, 'Driver_LED:MAX7219')
    assert first.nets['24'] == second.nets['1'] == 'DISP_SERIAL_1'
    assert {a.number // 8 for a in board.assignments if a.component == 'D2'} == {1}


def test_io_map_blocks_for_the_silkscreen() -> None:
    board = PANEL.circuit()
    blocks = map_blocks(board, max_lines=12)
    titles = [block.lines[0] for block in blocks]
    # 32 inputs on chain A make three blocks of at most 12
    assert titles[:4] == ['INPUTS A'] * 3 + ['INPUTS B']
    assert [len(block.lines) for block in blocks[:3]] == [13, 13, 9]
    assert blocks[0].lines[1] == '0 WING ANTI ICE PUSH'
    outputs = [line for block in blocks if block.lines[0] == 'OUTPUTS' for line in block.lines[1:]]
    assert outputs[-1] == '16-25 BACKLIGHT'  # the strings, on one line
    connectors = {part.value: part.ref for part in board.parts if part.section == 'Cables' and part.ref[0] == 'J'}
    near = {block.lines[0]: block.near for block in blocks}
    assert near['INPUTS A'] == connectors['Inputs cable'] and near['OUTPUTS'] == connectors['Outputs cable']
    assert ('ANALOG', 'POT_A LDG ELEV', 'POT_B OVHD INTEG LT') in [block.lines for block in blocks]
    # The cables' pinouts are apart: each printed next to its connector on the panel's board
    pinouts = cable_blocks(board)
    assert not [block for block in blocks if block.lines[0].endswith(' CABLE')]
    assert {block.near: block.lines[0] for block in pinouts} == {
        ref: f'{ref} {value.removesuffix(" cable").upper()} CABLE' for value, ref in connectors.items()
    }
    assert pinouts[-1].lines == (f'{connectors["Power cable"]} POWER CABLE', '1 +12V', '2 +5VL', '3 GND')


def test_display_digits_in_the_io_map_blocks() -> None:
    board = panel_circuit('t', 'T', [SevenSegmentDisplay('V', 0, 0, digits=3)])
    (block,) = [block for block in map_blocks(board) if block.lines[0] == 'DISPLAYS']
    assert block.lines[1:] == ('0: 2 1 0 V',)
