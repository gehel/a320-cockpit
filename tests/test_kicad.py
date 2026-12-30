import json
import math
import os
import re
import tomllib
from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons.electronics import BARCODE, FOOTPRINTS
from panel.commons.geometry import Box
from panel.commons.kicad.board import CORNER_RADIUS, Board, Placement, Text, board_net, text_extent, write_board
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.models import BLACK, box, cylinder, models
from panel.commons.kicad.project import EMPTY_BOARD, write_project
from panel.commons.kicad.schematic import Circuit, Part, symbol_uuid, write_schematic
from panel.commons.kicad.sexpr import Node, QStr, child, children, dumps, head, number, parse
from panel.commons.kicad.symbols import KICAD_LIB, Libraries
from panel.commons.kicad.vendor import vendor_footprints, vendor_symbols
from panel.commons.kicad.version import COMMIT, LICENSE, UNKNOWN_COMMIT, VERSION, VERSION_TEXT


@pytest.fixture(scope='module')
def libraries() -> Libraries:
    return Libraries()


def test_sexpr_round_trip_keeps_atoms_and_quoted_strings() -> None:
    source = '(symbol "Device:R" (at 1.27 -2.540 90) (name "a \\"quoted\\" \\\\ name") (hide yes))'
    tree = parse(source)
    assert tree[1] == 'Device:R' and isinstance(tree[1], QStr)
    assert tree[2] == ['at', '1.27', '-2.540', '90']  # numbers keep KiCad's text
    assert tree[3][1] == 'a "quoted" \\ name'
    assert parse(dumps(tree)) == tree


def test_derived_symbols_are_flattened(libraries: Libraries) -> None:
    shift_register = libraries['74xx:74HC165']  # extends 74LS165 in KiCad's library
    embedded = shift_register.embedded()
    assert embedded[1] == '74xx:74HC165'
    assert 'extends' not in dumps(embedded)
    assert 'symbol "74HC165_1_1"' in dumps(embedded)
    assert shift_register.property('Value') == '74HC165'
    assert {pin.name for pin in shift_register.pins} >= {'D0', 'D7', 'Q7', '~{PL}', 'CP', 'VCC', 'GND'}


def test_project_libraries_are_loaded(libraries: Libraries) -> None:
    korry = libraries['a320:Korry_Switch']
    assert sorted(pin.number for pin in korry.pins) == sorted(str(n) for n in range(1, 11))
    assert 'arduino-library:Clone_Mega2560_Pro_Socket' in libraries


def _circuit() -> Circuit:
    # One input, pulled up; the others tied high
    inputs = {pin: '+5V' for pin in ['12', '13', '14', '3', '4', '5', '6']}
    inputs['11'] = 'IN0'
    return Circuit(
        'test',
        'Test',
        [
            Part(
                'U1',
                '74xx:74HC165',
                '74HC165',
                nets={
                    **inputs,
                    '1': 'LATCH',
                    '2': 'CLK',
                    '9': 'DATA',
                    '10': 'GND',
                    '15': 'GND',
                    '16': '+5V',
                    '8': 'GND',
                },
                section='Chips',
            ),
            Part('R1', 'Device:R', '10k', nets={'1': '+5V', '2': 'IN0'}),
            Part(
                'J1',
                'Connector_Generic:Conn_02x05_Odd_Even',
                'Cable',
                nets={'1': '+5V', '2': 'GND', '3': 'CLK', '4': 'LATCH', '5': 'DATA'},
                section='Cables',
            ),
        ],
        generator='test',
    )


def test_written_schematic_has_the_circuit_connectivity(tmp_path: Path, libraries: Libraries) -> None:
    circuit = _circuit()
    path = tmp_path / 'test.kicad_sch'
    write_schematic(circuit, path, libraries)

    nets, flagged = read_nets(path)
    assert nets == {net: set(pins) for net, pins in circuit.nets().items()}
    assert flagged == {('U1', '7'), *{('J1', str(pin)) for pin in range(6, 11)}}
    title_block = child(parse(path.read_text()), 'title_block')
    assert title_block and child(title_block, 'rev') == ['rev', VERSION]


def test_writing_is_deterministic(tmp_path: Path, libraries: Libraries) -> None:
    write_schematic(_circuit(), tmp_path / 'a.kicad_sch', libraries)
    write_schematic(_circuit(), tmp_path / 'b.kicad_sch', libraries)
    assert (tmp_path / 'a.kicad_sch').read_text() == (tmp_path / 'b.kicad_sch').read_text()


@pytest.mark.parametrize(
    ('part', 'message'),
    [
        (Part('U1', 'Device:R', 'R', nets={'1': 'X', '2': 'Y'}), 'duplicate references'),
        (Part('R9', 'Device:R', 'R', nets={'3': 'IN0'}), 'has no pins'),
        (Part('R9', 'Device:R', 'R', nets={'1': 'IN0', '2': 'LONELY'}), 'single pin'),
    ],
)
def test_circuit_check_rejects_mistakes(part: Part, message: str, libraries: Libraries) -> None:
    circuit = _circuit()
    circuit.parts.append(part)
    with pytest.raises(ValueError, match=message):
        circuit.check(libraries)


def _attached_circuit(switch: Part, pull_ups: dict[str, str]) -> Circuit:
    """`switch`, and a pull-up attached to each of its pins, on its net, read by a shift register."""
    inputs = {pin: '+5V' for pin in ['11', '12', '13', '14', '3', '4', '5', '6']}
    inputs.update(zip(['11', '12', '13'], pull_ups.values(), strict=False))
    chip = Part('U1', '74xx:74HC165', '74HC165', nets={**inputs, '10': 'GND', '15': 'GND', '16': '+5V', '8': 'GND'})
    chip.nets.update({'1': 'LATCH', '2': 'CLK', '9': 'DATA'})
    cable = Part('J1', 'Connector_Generic:Conn_02x03_Odd_Even', 'Cable', nets={'1': 'LATCH', '2': 'CLK', '3': 'DATA'})
    resistors = [
        Part(f'R{n}', 'Device:R', '10k', nets={'1': '+5V', '2': net}, attached=(switch.ref, pin))
        for n, (pin, net) in enumerate(pull_ups.items(), 1)
    ]
    return Circuit('test', 'Test', [switch, *resistors, chip, cable], generator='test')


def _symbols(path: Path) -> dict[str, tuple[float, float, float]]:
    """Each symbol's place and angle, by reference."""
    placed = {}
    for symbol in children(parse(path.read_text()), 'symbol'):
        ref = next(str(p[2]) for p in children(symbol, 'property') if p[1] == 'Reference')
        at = child(symbol, 'at')
        assert at
        placed[ref] = (float(str(at[1])), float(str(at[2])), float(str(at[3])))
    return placed


def test_an_attached_part_is_drawn_off_its_pin_and_wired_to_it(tmp_path: Path, libraries: Libraries) -> None:
    """As on the lights panel, where WING ANTI ICE's pull-up was drawn by hand: up from the contact, +5V on top."""
    korry = Part('SW1', 'a320:Korry_Switch', 'K', nets={'4': 'K_PUSH', '3': 'GND'})
    circuit = _attached_circuit(korry, {'4': 'K_PUSH'})
    path = tmp_path / 'test.kicad_sch'
    write_schematic(circuit, path, libraries)

    nets, _ = read_nets(path)
    assert nets == {net: set(pins) for net, pins in circuit.nets().items()}
    symbols = _symbols(path)
    x, y, _ = symbols['SW1']
    assert symbols['R1'] == (round(x + 16.51, 4), round(y - 8.89, 4), 0)
    tree = parse(path.read_text())

    def point(node: list[Node]) -> tuple[float, float]:
        return float(str(node[1])), float(str(node[2]))

    def found(node: list[Node], name: str) -> list[Node]:
        item = child(node, name)
        assert item is not None
        return item

    wires = [[point(xy) for xy in children(found(wire, 'pts'), 'xy')] for wire in children(tree, 'wire')]
    pin, joint = (round(x + 5.08, 4), round(y - 2.54, 4)), (round(x + 16.51, 4), round(y - 2.54, 4))
    assert [pin, joint] in wires and [joint, (joint[0], round(y - 5.08, 4))] in wires
    # The joint carries the net's label, which joins the shift register's; the pull-up has none of its own
    labels = [(str(label[1]), point(found(label, 'at'))) for label in children(tree, 'label')]
    assert sum(name == 'K_PUSH' for name, _ in labels) == 2 and ('K_PUSH', joint) in labels


def test_parts_attached_to_neighbouring_pins_stand_clear_of_each_other(tmp_path: Path, libraries: Libraries) -> None:
    """A rotary selector's three positions, 2.54 mm apart: the top one's pull-up up, the bottom one's down, the middle
    one's up, past the top one's label."""
    selector = Part('SW1', 'a320:SW_Rotary_4x3', 'S', nets={'1': 'S_A', '2': 'S_B', '3': 'S_C', '13': 'GND'})
    circuit = _attached_circuit(selector, {'1': 'S_A', '2': 'S_B', '3': 'S_C'})
    path = tmp_path / 'test.kicad_sch'
    write_schematic(circuit, path, libraries)

    nets, _ = read_nets(path)
    assert nets == {net: set(pins) for net, pins in circuit.nets().items()}
    symbols = _symbols(path)
    (x1, y1, a1), (x2, _, a2), (x3, y3, a3) = (symbols[f'R{n}'] for n in (1, 2, 3))
    assert (a1, a2, a3) == (0, 0, 180)
    top, bottom = symbols['SW1'][1] - 15.24, symbols['SW1'][1] - 10.16  # pins 1 and 3
    assert y1 < top and y3 > bottom  # up from the top one, down from the bottom one
    assert x1 == x3 < x2


def test_circuit_check_rejects_a_part_attached_off_its_net(libraries: Libraries) -> None:
    korry = Part('SW1', 'a320:Korry_Switch', 'K', nets={'4': 'K_PUSH', '3': 'GND'})
    circuit = _attached_circuit(korry, {'4': 'K_PUSH'})
    circuit.parts[1].attached = ('SW1', '3')
    with pytest.raises(ValueError, match='two pins, one on its net'):
        circuit.check(libraries)
    circuit.parts[1].attached = ('SW1', '9')
    with pytest.raises(ValueError, match='no such connected pin'):
        circuit.check(libraries)


def test_new_project_gets_kicad_settings_and_shared_libraries(tmp_path: Path) -> None:
    write_project(tmp_path / 'panel' / 'pcb', 'demo', 'abc')
    pcb = tmp_path / 'panel' / 'pcb'
    settings = json.loads((pcb / 'demo.kicad_pro').read_text())
    assert settings['meta']['filename'] == 'demo.kicad_pro'
    # The root sheet, named after the project, the only top-level sheet: KiCad 10 lists them
    assert settings['sheets'] == [['abc', 'demo']]
    assert settings['schematic']['top_level_sheets'] == [{'filename': 'demo.kicad_sch', 'name': 'demo', 'uuid': 'abc'}]
    assert 'pcbnew' in settings  # KiBot reads the page layout from there
    assert settings['text_variables'] == {COMMIT: UNKNOWN_COMMIT}  # KiBot sets it to the commit
    assert (pcb / 'demo.kicad_pcb').read_text() == EMPTY_BOARD.read_text()
    table = (pcb / 'fp-lib-table').read_text()
    for name in ('a320', 'arduino-library'):
        uri = re.search(rf'\(name "{name}"\).*?\(uri "\$\{{KIPRJMOD\}}/([^"]+)"\)', table)
        assert uri and (pcb / uri.group(1)).resolve() == KICAD_LIB / f'{name}.pretty'


def test_existing_project_keeps_its_settings(tmp_path: Path) -> None:
    variables = {'OTHER': 'x', COMMIT: '0123456'}  # as a KiBot run that stopped short would leave it
    project = {'meta': {'filename': 'old'}, 'board': {'x': 1}, 'text_variables': variables}
    (tmp_path / 'demo.kicad_pro').write_text(json.dumps(project))
    (tmp_path / 'demo.kicad_pcb').write_text('my layout')
    write_project(tmp_path, 'demo', 'abc')
    settings = json.loads((tmp_path / 'demo.kicad_pro').read_text())
    assert settings['board'] == {'x': 1}
    assert settings['text_variables'] == {'OTHER': 'x', COMMIT: UNKNOWN_COMMIT}
    assert settings['schematic']['top_level_sheets'][0]['uuid'] == 'abc'
    assert (tmp_path / 'demo.kicad_pcb').read_text() == 'my layout'


def test_power_nets_get_wider_tracks(tmp_path: Path) -> None:
    """The power nets have a class of their own, written again each time: the default class stays KiCad's."""
    write_project(tmp_path, 'demo', 'abc')
    write_project(tmp_path, 'demo', 'abc', power=('GND', '/12V_IN'))
    net_settings = json.loads((tmp_path / 'demo.kicad_pro').read_text())['net_settings']
    default, power = net_settings['classes']
    assert (default['name'], default['track_width']) == ('Default', 0.2)
    assert (power['name'], power['track_width'], power['clearance']) == ('Power', 0.5, default['clearance'])
    assert net_settings['netclass_patterns'] == [
        {'netclass': 'Power', 'pattern': 'GND'},
        {'netclass': 'Power', 'pattern': '/12V_IN'},
    ]


def test_vendoring_is_stable(tmp_path: Path) -> None:
    """Vendoring the vendored libraries again changes nothing: the symbols are already flattened."""
    vendor_symbols(KICAD_LIB / 'stock', tmp_path)
    vendor_footprints(KICAD_LIB / 'stock', tmp_path)
    for path in (KICAD_LIB / 'stock').glob('*.kicad_sym'):
        assert (tmp_path / path.name).read_text() == path.read_text()
    for path in (KICAD_LIB / 'stock').glob('*.pretty/*.kicad_mod'):
        assert (tmp_path / path.parent.name / path.name).read_bytes() == path.read_bytes()


def _board_circuit() -> Circuit:
    circuit = _circuit()
    footprints = {
        'U1': 'Package_DIP:DIP-16_W7.62mm',
        'R1': 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal',
        'J1': 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical',
    }
    for part in circuit.parts:
        part.footprint = footprints[part.ref]
    return circuit


def _board_nets(path: Path) -> tuple[dict[str, set[tuple[str, str]]], dict[str, list[Node]]]:
    """The pads of each net, read back from a written board, and each footprint by reference."""
    nets: dict[str, set[tuple[str, str]]] = {}
    footprints = {}
    for footprint in children(parse(path.read_text()), 'footprint'):
        ref = next(str(p[2]) for p in children(footprint, 'property') if p[1] == 'Reference')
        footprints[ref] = footprint
        for pad in children(footprint, 'pad'):
            net = child(pad, 'net')
            if net:
                nets.setdefault(str(net[1]), set()).add((ref, str(pad[1])))
    return nets, footprints


def test_written_board_has_the_circuit_connectivity(tmp_path: Path, libraries: Libraries) -> None:
    circuit = _board_circuit()
    board = Board(
        {'U1': Placement(20, 20), 'R1': Placement(40, 20, back=True), 'J1': Placement(60, 20, back=True)},
        (0, 0, 80, 40),
        [Text('TEST', 40, 35, back=True), Text('A\nB', 70, 5, back=True, size=1, thickness=0.15, block=True)],
    )
    path = tmp_path / 'test.kicad_pcb'
    write_board(circuit, board, path, libraries=libraries)

    nets, footprints = _board_nets(path)
    connected = {name: pads for name, pads in nets.items() if not name.startswith('unconnected-')}
    assert connected == {board_net(net): set(pins) for net, pins in circuit.nets().items()}
    assert {name for name in nets if name.startswith('unconnected-')} == {
        'unconnected-(U1-~{Q7}-Pad7)',
        *{f'unconnected-(J1-Pin_{pin}-Pad{pin})' for pin in range(6, 11)},
    }
    # Footprints link to their symbols, and back ones are flipped onto the back layers
    assert child(footprints['U1'], 'path') == ['path', f'/{symbol_uuid("test", "U1")}']
    assert child(footprints['R1'], 'layer') == ['layer', 'B.Cu']
    pad_2 = next(pad for pad in children(footprints['R1'], 'pad') if pad[1] == '2')
    assert child(pad_2, 'at') == ['at', '10.16', '0']
    assert 'B.Cu' not in dumps(footprints['U1']) and 'F.SilkS' not in dumps(footprints['J1'])
    # Texts on the back read mirrored; a block is anchored at the start of its first line
    title, block = children(parse(path.read_text()), 'gr_text')
    assert child(title, 'effects') == [
        'effects',
        ['font', ['size', '1.5', '1.5'], ['thickness', '0.3']],
        ['justify', 'mirror'],
    ]
    assert block[1] == 'A\nB' and child(block, 'layer') == ['layer', 'B.SilkS']
    assert child(block, 'effects') == [
        'effects',
        ['font', ['size', '1', '1'], ['thickness', '0.15']],
        ['justify', 'left', 'top', 'mirror'],
    ]


def test_text_extent_grows_with_lines_and_size() -> None:
    assert text_extent(['AB', 'ABCD'], 1) == (4, 2 * 1.62)
    assert text_extent(['AB'], 2) == (4, 1.62 * 2)


def test_board_writing_is_deterministic(tmp_path: Path, libraries: Libraries) -> None:
    board = Board({'U1': Placement(20, 20), 'R1': Placement(40, 20), 'J1': Placement(60, 20)}, (0, 0, 80, 40))
    write_board(_board_circuit(), board, tmp_path / 'a.kicad_pcb', libraries=libraries)
    write_board(_board_circuit(), board, tmp_path / 'b.kicad_pcb', libraries=libraries)
    text = (tmp_path / 'a.kicad_pcb').read_text()
    assert text == (tmp_path / 'b.kicad_pcb').read_text()
    uuids = re.findall(r'\(uuid "([^"]+)"\)', text)
    assert len(uuids) == len(set(uuids))


def test_footprints_give_pads_and_keepouts() -> None:
    footprints = Footprints()
    dip = footprints['Package_DIP:DIP-16_W7.62mm']
    assert len(dip.pads) == 16 and (dip.pads[0].x, dip.pads[0].y) == (0, 0)
    assert dip.keepout == dip.courtyard
    korry = footprints['a320:Korry Switch']
    # The Korry's body (silkscreen) and slots (board cutouts) are wider than its courtyard
    assert korry.keepout == Box(-11, -10, 11, 10)
    assert korry.courtyard.max_x < 7


def test_board_edge_has_rounded_corners(tmp_path: Path, libraries: Libraries) -> None:
    """The edge is closed, around the outline: four sides, and an arc of CORNER_RADIUS at each corner."""
    board = Board({'U1': Placement(20, 20), 'R1': Placement(40, 20), 'J1': Placement(60, 20)}, (0, 0, 80, 40))
    path = tmp_path / 'test.kicad_pcb'
    write_board(_board_circuit(), board, path, libraries=libraries)
    items = [item for item in parse(path.read_text()) if isinstance(item, list)]
    edge = [item for item in items if child(item, 'layer') == ['layer', 'Edge.Cuts']]
    assert [head(item) for item in edge] == ['gr_line', 'gr_arc'] * 4

    def point(item: list[Node], name: str) -> tuple[float, float]:
        node = child(item, name)
        assert node
        return number(node[1]), number(node[2])

    for item, after in zip(edge, edge[1:] + edge[:1], strict=True):
        assert point(item, 'end') == point(after, 'start')
    xs, ys = zip(*(point(item, 'start') for item in edge), strict=True)
    assert (min(xs), min(ys), max(xs), max(ys)) == (0, 0, 80, 40)
    # Each arc's middle lies CORNER_RADIUS from the center of its corner's circle
    for item, (cx, cy) in zip(edge[1::2], [(77, 3), (77, 37), (3, 37), (3, 3)], strict=True):
        x, y = point(item, 'mid')
        assert math.hypot(x - cx, y - cy) == pytest.approx(CORNER_RADIUS, abs=1e-4)
        assert abs(x - cx) == pytest.approx(abs(y - cy))  # halfway round


def test_footprints_get_their_symbols_fields(tmp_path: Path, libraries: Libraries) -> None:
    """As KiCad's update from the schematic: the symbol's datasheet and description, the part's own fields."""
    circuit = _board_circuit()
    circuit.parts[0].fields['Panel'] = 'TEST'
    board = Board({'U1': Placement(20, 20), 'R1': Placement(40, 20), 'J1': Placement(60, 20)}, (0, 0, 80, 40))
    path = tmp_path / 'test.kicad_pcb'
    write_board(circuit, board, path, libraries=libraries)
    _, footprints = _board_nets(path)
    fields = {str(field[1]): field for field in children(footprints['U1'], 'property')}
    symbol = libraries['74xx:74HC165']
    assert str(fields['Datasheet'][2]) == symbol.property('Datasheet') != '~'
    assert str(fields['Description'][2]) == symbol.property('Description') != ''
    # A field the footprint lacks is added, hidden on the fabrication layer
    assert str(fields['Panel'][2]) == 'TEST'
    assert child(fields['Panel'], 'layer') == ['layer', 'F.Fab'] and child(fields['Panel'], 'hide') == ['hide', 'yes']


def test_footprints_carry_their_parts_marks(tmp_path: Path, libraries: Libraries) -> None:
    """A part's marks go on the front silkscreen, with its footprint: the colour beside each of a Korry's LEDs."""
    korry = Part('SW1', 'a320:Korry_Switch', 'TEST', 'a320:Korry Switch', marks=(('AMB', 5.75, -5.0),))
    circuit = Circuit('test', 'Test', [korry], generator='test')
    path = tmp_path / 'test.kicad_pcb'
    write_board(circuit, Board({'SW1': Placement(50, 30)}, (0, 0, 120, 60)), path, libraries=libraries)
    _, footprints = _board_nets(path)
    marks = [item for item in children(footprints['SW1'], 'fp_text') if item[2] == 'AMB']
    assert len(marks) == 1
    assert child(marks[0], 'at') == ['at', '5.75', '-5', '0']
    assert child(marks[0], 'layer') == ['layer', 'F.SilkS']


def test_footprint_zones_are_placed_with_their_footprint(tmp_path: Path, libraries: Libraries) -> None:
    """KiCad keeps a footprint's zones in board coordinates: the Korry's keepouts, by its tab slots, 9.5 mm aside."""
    korry = Part('SW1', 'a320:Korry_Switch', 'TEST', 'a320:Korry Switch', nets={'4': 'GND'})
    flipped = Part('SW2', 'a320:Korry_Switch', 'TEST', 'a320:Korry Switch', nets={'4': 'GND'})
    circuit = Circuit('test', 'Test', [korry, flipped], generator='test')
    board = Board({'SW1': Placement(50, 30), 'SW2': Placement(100, 30, back=True)}, (0, 0, 120, 60))
    path = tmp_path / 'test.kicad_pcb'
    write_board(circuit, board, path, libraries=libraries)
    _, footprints = _board_nets(path)
    for ref, x in (('SW1', 50), ('SW2', 100)):
        zones = children(footprints[ref], 'zone')
        assert len(zones) == 2
        points: list[tuple[float, float]] = []
        for zone in zones:
            polygon = child(zone, 'polygon')
            pts = child(polygon, 'pts') if polygon else None
            assert pts
            points += [(number(xy[1]), number(xy[2])) for xy in children(pts, 'xy')]
        assert {px for px, _ in points} == {x - 10.5, x - 8.5, x + 8.5, x + 10.5}
        assert {py for _, py in points} == {24, 36}


def test_footprint_points_are_placed_with_their_footprint(tmp_path: Path, libraries: Libraries) -> None:
    """KiCad 10 keeps a footprint's points in board coordinates, as its zones: the LED's, halfway between its pads.
    Left at the library's, they stretch the footprint's box to the sheet's corner, and the iBoM's highlight with it."""
    parts = [Part(ref, 'Device:LED', 'TEST', 'LED_THT:LED_D3.0mm', nets={'1': 'GND'}) for ref in ('D1', 'D2')]
    circuit = Circuit('test', 'Test', parts, generator='test')
    board = Board({'D1': Placement(50, 30), 'D2': Placement(100, 30, back=True)}, (0, 0, 120, 60))
    path = tmp_path / 'test.kicad_pcb'
    write_board(circuit, board, path, libraries=libraries)
    _, footprints = _board_nets(path)
    for ref, x in (('D1', '51.27'), ('D2', '101.27')):
        (point,) = children(footprints[ref], 'point')
        assert child(point, 'at') == ['at', x, '30']


def test_the_barcodes_square_is_solid_on_the_back_silkscreen(tmp_path: Path, libraries: Libraries) -> None:
    """On the back, the square JLCPCB prints its barcode in is solid on the back silkscreen, 5 mm wide, and only
    silkscreen: tracks may run under it. The board's title block has the boards' version."""
    barcode = Part('QR1', BARCODE, 'JLCPCB_Barcode', FOOTPRINTS['barcode'])
    circuit = Circuit('test', 'Test', [barcode], generator='test')
    path = tmp_path / 'test.kicad_pcb'
    write_board(circuit, Board({'QR1': Placement(50, 30, back=True)}, (0, 0, 120, 60)), path, libraries=libraries)
    tree = parse(path.read_text())
    title_block = child(tree, 'title_block')
    assert title_block and child(title_block, 'rev') == ['rev', VERSION]
    _, footprints = _board_nets(path)
    footprint = footprints['QR1']
    assert child(footprint, 'layer') == ['layer', 'B.Cu']
    (square,) = [rect for rect in children(footprint, 'fp_rect') if child(rect, 'layer') == ['layer', 'B.SilkS']]
    assert child(square, 'fill') == ['fill', 'yes']
    start, end = child(square, 'start'), child(square, 'end')
    assert start and end and abs(number(end[1]) - number(start[1])) == abs(number(end[2]) - number(start[2])) == 5
    assert not children(footprint, 'zone') and not children(footprint, 'pad')


def test_kibot_prints_the_commit_the_makefile_passes() -> None:
    """`make pcbs` passes the commit to KiBot, which sets the COMMIT text variable for the run, then puts the
    project back; without it, COMMIT is unknown, as the project has it."""
    root = Path(__file__).resolve().parent.parent
    config = (root / 'kibot.yaml').read_text()
    assert f"- name: {COMMIT}\n      text: '@{COMMIT}@'" in config
    assert f'definitions:\n  {COMMIT}: {UNKNOWN_COMMIT}\n' in config
    assert 'restore_project: true' in config
    assert f'-E {COMMIT}=$({COMMIT})' in (root / 'Makefile').read_text()


def test_the_boards_print_the_projects_version() -> None:
    """The boards' version is pyproject.toml's, the project's one version."""
    pyproject = Path(__file__).resolve().parent.parent / 'pyproject.toml'
    assert tomllib.loads(pyproject.read_text())['project']['version'] == VERSION
    assert f'v{VERSION} ${{{COMMIT}}}' == VERSION_TEXT


def test_the_boards_title_blocks_carry_their_license() -> None:
    """As REUSE.toml gives it to the boards' projects."""
    repo = Path(__file__).resolve().parent.parent
    annotations = tomllib.loads((repo / 'REUSE.toml').read_text())['annotations']
    boards = next(annotation for annotation in annotations if 'panel/**/pcb/**' in annotation['path'])
    assert boards['SPDX-License-Identifier'] == LICENSE
    for suffix in ('kicad_sch', 'kicad_pcb'):
        path = repo / 'panel/overhead/lights/pcb' / f'a320-overhead-lights.{suffix}'
        assert f'"License: {LICENSE}"' in path.read_text(), path.name


def test_rewriting_a_board_keeps_its_routing(tmp_path: Path, libraries: Libraries) -> None:
    board = Board({'U1': Placement(20, 20), 'R1': Placement(40, 20), 'J1': Placement(60, 20)}, (0, 0, 80, 40))
    path = tmp_path / 'test.kicad_pcb'
    write_board(_board_circuit(), board, path, libraries=libraries)
    tracks = (
        '(segment (start 20 20) (end 40 20) (width 0.25) (layer "F.Cu") (net "/IN0") (uuid "a"))'
        '(segment (start 20 30) (end 40 30) (width 0.25) (layer "F.Cu") (net "/GONE") (uuid "b"))'
    )
    path.write_text(path.read_text().replace('(embedded_fonts no)', tracks + ' (embedded_fonts no)'))

    # Rewritten: the tracks stay, a track on a net the board no longer has on none
    write_board(_board_circuit(), board, path, libraries=libraries, routing=path)
    segments = children(parse(path.read_text()), 'segment')
    assert [child(segment, 'net') for segment in segments] == [['net', '/IN0'], ['net', '']]


def test_rewriting_a_kicad_9_board_names_its_nets(tmp_path: Path, libraries: Libraries) -> None:
    """KiCad 9 numbered a track's net, in a table of the board's nets, and named a zone's twice."""
    board = Board({'U1': Placement(20, 20), 'R1': Placement(40, 20), 'J1': Placement(60, 20)}, (0, 0, 80, 40))
    old = tmp_path / 'old.kicad_pcb'
    old.write_text(
        '(kicad_pcb (version 20241229) (net 0 "") (net 1 "/IN0") (setup)'
        ' (segment (start 20 20) (end 40 20) (width 0.25) (layer "F.Cu") (net 1) (uuid "a"))'
        ' (zone (net 1) (net_name "/IN0") (layer "B.Cu") (uuid "b")))'
    )
    path = tmp_path / 'new.kicad_pcb'
    write_board(_board_circuit(), board, path, libraries=libraries, routing=old)
    tree = parse(path.read_text())
    (segment,), (zone,) = children(tree, 'segment'), children(tree, 'zone')
    assert child(segment, 'net') == child(zone, 'net') == ['net', '/IN0']
    assert child(zone, 'net_name') is None
    assert not [net for net in children(tree, 'net')]  # no table


# Footprints left without a 3D model: a hole
NO_MODEL = {'MountingHole:MountingHole_3.2mm_M3', FOOTPRINTS['barcode']}  # the barcode's is silkscreen


def _kicad_models() -> Path | None:
    """KiCad's own 3D models, when KiCad is installed."""
    candidates = [os.environ.get('KICAD10_3DMODEL_DIR', ''), '/usr/share/kicad/3dmodels']
    return next((Path(path) for path in candidates if path and Path(path).is_dir()), None)


def _placed_footprints() -> set[str]:
    from panel.commons.controller import circuit
    from panel.commons.panel import all_panels

    circuits = [panel.circuit() for panel in all_panels()] + [circuit()]
    return {part.footprint for board in circuits for part in board.parts if part.footprint}


def test_generated_models_are_up_to_date() -> None:
    for path, text in models().items():
        assert path.read_text() == text, f'run python -m panel.commons.kicad.models: {path.name}'


def test_every_placed_footprint_has_a_3d_model() -> None:
    footprints = Footprints()
    kicad_models = _kicad_models()
    for lib_id in sorted(_placed_footprints() - NO_MODEL):
        paths = [str(node[1]) for node in children(footprints[lib_id].tree, 'model')]
        assert paths, lib_id
        for path in paths:
            if path.startswith('${KICAD10_3DMODEL_DIR}/'):
                if kicad_models:  # KiCad's own, checked where KiCad is installed
                    assert (kicad_models / path.split('/', 1)[1]).exists(), (lib_id, path)
            else:
                library = lib_id.split(':')[0]
                assert (KICAD_LIB / f'{library}.pretty' / path).resolve().exists(), (lib_id, path)


def test_model_faces_point_outward() -> None:
    """VRML faces are counterclockwise seen from outside, in VRML's frame: KiCad culls the others."""
    for mesh in (box(0, 0, 0, 2, 3, 4, BLACK), cylinder(1, 2, 0, 5, 3, BLACK)):
        points = [(x, -y, z) for x, y, z in mesh.points]
        center = [sum(p[i] for p in points) / len(points) for i in range(3)]
        for a, b, c in mesh.triangles:
            p, q, r = points[a], points[c], points[b]  # as written: each triangle reversed with the y flip
            u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
            normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            out = [(p[i] + q[i] + r[i]) / 3 - center[i] for i in range(3)]
            assert sum(normal[i] * out[i] for i in range(3)) > 0
