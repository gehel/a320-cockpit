import json
import re
from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons.kicad.project import EMPTY_BOARD, write_project
from panel.commons.kicad.schematic import Circuit, Part, write_schematic
from panel.commons.kicad.sexpr import QStr, dumps, parse
from panel.commons.kicad.symbols import KICAD_LIB, Libraries
from panel.commons.kicad.vendor import vendor_footprints, vendor_symbols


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
    inputs = {pin: f'IN{bit}' for bit, pin in enumerate(['11', '12', '13', '14', '3', '4', '5', '6'])}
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
            Part('RN1', 'Device:R_Network08', '10k', nets={'1': '+5V', **{str(b + 2): f'IN{b}' for b in range(8)}}),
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


def test_new_project_gets_kicad_settings_and_shared_libraries(tmp_path: Path) -> None:
    write_project(tmp_path / 'panel' / 'pcb', 'demo', 'abc')
    pcb = tmp_path / 'panel' / 'pcb'
    settings = json.loads((pcb / 'demo.kicad_pro').read_text())
    assert settings['meta']['filename'] == 'demo.kicad_pro'
    assert settings['sheets'] == [['abc', 'Root']]
    assert 'pcbnew' in settings  # KiBot reads the page layout from there
    assert (pcb / 'demo.kicad_pcb').read_text() == EMPTY_BOARD.read_text()
    table = (pcb / 'fp-lib-table').read_text()
    for name in ('a320', 'arduino-library'):
        uri = re.search(rf'\(name "{name}"\).*?\(uri "\$\{{KIPRJMOD\}}/([^"]+)"\)', table)
        assert uri and (pcb / uri.group(1)).resolve() == KICAD_LIB / f'{name}.pretty'


def test_existing_project_keeps_its_settings(tmp_path: Path) -> None:
    (tmp_path / 'demo.kicad_pro').write_text(json.dumps({'meta': {'filename': 'old'}, 'board': {'x': 1}}))
    (tmp_path / 'demo.kicad_pcb').write_text('my layout')
    write_project(tmp_path, 'demo', 'abc')
    settings = json.loads((tmp_path / 'demo.kicad_pro').read_text())
    assert settings['board'] == {'x': 1}
    assert (tmp_path / 'demo.kicad_pcb').read_text() == 'my layout'


def test_vendoring_is_stable(tmp_path: Path) -> None:
    """Vendoring the vendored libraries again changes nothing: the symbols are already flattened."""
    vendor_symbols(KICAD_LIB / 'stock', tmp_path)
    vendor_footprints(KICAD_LIB / 'stock', tmp_path)
    for path in (KICAD_LIB / 'stock').glob('*.kicad_sym'):
        assert (tmp_path / path.name).read_text() == path.read_text()
    for path in (KICAD_LIB / 'stock').glob('*.pretty/*.kicad_mod'):
        assert (tmp_path / path.parent.name / path.name).read_bytes() == path.read_bytes()
