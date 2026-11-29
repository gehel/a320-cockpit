from pathlib import Path

from schematic_nets import read_nets

from panel.commons.controller import PCB_DIR, PORTS, PROJECT, circuit, pin_map, port_pins
from panel.commons.electronics import INPUT_CABLE, OUTPUT_CABLE
from panel.commons.kicad.schematic import write_schematic
from panel.commons.kicad.symbols import Libraries

MEGA_PWM = {f'D{n}' for n in (*range(2, 14), 44, 45, 46)}


def test_every_port_line_has_its_own_arduino_pin() -> None:
    pins = [pin for port in range(1, PORTS + 1) for pin in port_pins(port).values()]
    assert len(pins) == len(set(pins)) == 14 * PORTS
    arduino = {pin.number for pin in Libraries()['arduino-library:Clone_Mega2560_Pro_Socket'].pins}
    assert set(pins) <= arduino
    assert {'D0', 'D1'}.isdisjoint(pins)  # USB serial


def test_dimming_lines_are_on_pwm_pins_and_pots_on_analog_pins() -> None:
    for port in range(1, PORTS + 1):
        pins = port_pins(port)
        assert {pins['ANNUN_OE'], pins['BACKLIGHT_OE']} <= MEGA_PWM
        assert all(pins[pot].startswith('A') for pot in ('POT_A', 'POT_B', 'POT_C'))


def test_port_connectors_reach_the_arduino() -> None:
    nets = circuit().nets()
    for port in range(1, PORTS + 1):
        for signal, pin in port_pins(port).items():
            members = nets[f'P{port}_{signal}']
            assert ('A1', pin) in members
            cable, pinout = (
                (3 * port - 2, INPUT_CABLE) if signal in INPUT_CABLE.values() else (3 * port - 1, OUTPUT_CABLE)
            )
            cable_pin = next(number for number, net in pinout.items() if net == signal)
            assert (f'J{cable}', cable_pin) in members


def test_generated_files_are_up_to_date(tmp_path: Path) -> None:
    """The committed schematic and pin map match the code: run `make generate` after changing it."""
    write_schematic(circuit(), tmp_path / f'{PROJECT}.kicad_sch')
    assert (tmp_path / f'{PROJECT}.kicad_sch').read_text() == (PCB_DIR / f'{PROJECT}.kicad_sch').read_text()
    assert pin_map() == (PCB_DIR / 'pin-map.md').read_text()


def test_schematic_has_the_circuit_connectivity() -> None:
    nets, _ = read_nets(PCB_DIR / f'{PROJECT}.kicad_sch')
    assert nets == {net: set(pins) for net, pins in circuit().nets().items()}
