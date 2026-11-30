from pathlib import Path

from schematic_nets import read_nets

from panel.commons.controller import PCB_DIR, PROJECT, board, circuit, pin_map, port_pins, ports
from panel.commons.electronics import POTS, PWM_LINES
from panel.commons.geometry import Box
from panel.commons.kicad.board import write_board
from panel.commons.kicad.footprints import Footprints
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
    """The committed schematic, board and pin map match the code: run `make generate` after changing it."""
    controller = circuit()
    write_schematic(controller, tmp_path / f'{PROJECT}.kicad_sch')
    assert (tmp_path / f'{PROJECT}.kicad_sch').read_text() == (PCB_DIR / f'{PROJECT}.kicad_sch').read_text()
    committed = PCB_DIR / f'{PROJECT}.kicad_pcb'
    write_board(controller, board(controller), tmp_path / committed.name, routing=committed)
    assert (tmp_path / committed.name).read_text() == committed.read_text()
    assert pin_map() == (PCB_DIR / 'pin-map.md').read_text()


def test_board_parts_fit_without_overlapping() -> None:
    controller = circuit()
    layout = board(controller)
    footprints = Footprints()
    left, top, right, bottom = layout.outline
    outline = Box(left, top, right, bottom)
    boxes = {
        part.ref: footprints[part.footprint].keepout.shift(layout.placements[part.ref].x, layout.placements[part.ref].y)
        for part in controller.parts
        if part.footprint
    }
    assert set(boxes) == set(layout.placements)
    for ref, box in boxes.items():
        assert outline.contains(box), ref
        assert not [other for other, other_box in boxes.items() if other != ref and other_box.overlaps(box)], ref


def test_schematic_has_the_circuit_connectivity() -> None:
    nets, _ = read_nets(PCB_DIR / f'{PROJECT}.kicad_sch')
    assert nets == {net: set(pins) for net, pins in circuit().nets().items()}


def test_pin_map_is_printed_on_the_back() -> None:
    controller = circuit()
    texts = [text for text in board(controller).texts if text.back]
    printed = '\n'.join(text.text for text in texts)
    for (number, line), pin in port_pins().items():
        assert f'{line} {pin}' in printed, (number, line)
    # Read from the back, P1 comes first: rightmost from the front
    assert [text.text.split()[0] for text in sorted(texts, key=lambda t: -t.x)] == ['P1', 'P2', 'P3', 'P4']
