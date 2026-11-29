from pathlib import Path

from schematic_nets import read_nets

from panel.commons.controller import PCB_DIR, PROJECT, circuit, pin_map, port_pins, ports
from panel.commons.electronics import POTS, PWM_LINES
from panel.commons.kicad.schematic import write_schematic
from panel.commons.kicad.symbols import Libraries

MEGA_PWM = {f'D{n}' for n in (*range(2, 14), 44, 45, 46)}


def test_every_line_has_its_own_arduino_pin() -> None:
    pins = port_pins()
    assert len(set(pins.values())) == len(pins)
    arduino = {pin.number for pin in Libraries()['arduino-library:Clone_Mega2560_Pro_Socket'].pins}
    assert set(pins.values()) <= arduino
    assert {'D0', 'D1'}.isdisjoint(pins.values())  # USB serial


def test_only_the_lines_panels_use_get_a_pin() -> None:
    used = {(port.number, line) for port in ports() for cable in port.cables for line in cable.signals}
    assert set(port_pins()) == used


def test_dimming_lines_are_on_pwm_pins_and_pots_on_analog_pins() -> None:
    for (_, line), pin in port_pins().items():
        if line in PWM_LINES:
            assert pin in MEGA_PWM
        if line in POTS:
            assert pin.startswith('A')


def test_port_connectors_mirror_the_panel_cables() -> None:
    board = circuit()
    nets = board.nets()
    connectors = iter(part for part in board.parts if part.section == 'Ports')
    for port in ports():
        for cable in port.cables:
            connector = next(connectors)
            assert connector.lib_id == cable.lib_id
            for pin, line in cable.pinout.items():
                if line in cable.signals:
                    net = f'P{port.number}_{line}'
                    assert connector.nets[pin] == net
                    assert ('A1', port_pins()[port.number, line]) in nets[net]
                else:
                    assert connector.nets[pin] == line


def test_generated_files_are_up_to_date(tmp_path: Path) -> None:
    """The committed schematic and pin map match the code: run `make generate` after changing it."""
    write_schematic(circuit(), tmp_path / f'{PROJECT}.kicad_sch')
    assert (tmp_path / f'{PROJECT}.kicad_sch').read_text() == (PCB_DIR / f'{PROJECT}.kicad_sch').read_text()
    assert pin_map() == (PCB_DIR / 'pin-map.md').read_text()


def test_schematic_has_the_circuit_connectivity() -> None:
    nets, _ = read_nets(PCB_DIR / f'{PROJECT}.kicad_sch')
    assert nets == {net: set(pins) for net, pins in circuit().nets().items()}
