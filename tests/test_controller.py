import re
from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons.controller import (
    ARDUINO,
    DIMMING_PINS,
    HEADERS,
    HOLE_SPAN,
    PCB_DIR,
    PROJECT,
    SIZE,
    board,
    circuit,
    pin_map,
    port_header,
    port_pins,
    ports,
)
from panel.commons.controller.cables import STANDOFF, XH_LEADS, bom_csv, bom_rows, runs
from panel.commons.electronics import BARCODE, DIGIKEY_PAGES, FOOTPRINTS, PART_NUMBERS, POTS, POWER, PWM_LINES
from panel.commons.geometry import Box
from panel.commons.kicad.board import text_extent, write_board
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.schematic import write_schematic
from panel.commons.kicad.symbols import Libraries
from panel.commons.kicad.version import VERSION_TEXT
from panel.commons.layout import version_beside
from panel.commons.panel import all_panels

MEGA_PWM = {f'D{n}' for n in (*range(2, 14), 44, 45, 46)}


def test_every_line_has_its_own_arduino_pin_but_the_shared_dimming_lines() -> None:
    pins = port_pins()
    own = [pin for (_, line), pin in pins.items() if line not in PWM_LINES]
    assert len(set(own)) == len(own) and set(own).isdisjoint(DIMMING_PINS.values())
    assert {pin for (_, line), pin in pins.items() if line in PWM_LINES} == set(DIMMING_PINS.values())
    arduino = {pin.number for pin in Libraries()['arduino-library:Clone_Mega2560_Pro_Socket'].pins}
    assert set(pins.values()) <= arduino
    assert {'D0', 'D1', 'D13'}.isdisjoint(pins.values())  # USB serial, the module's LED


def test_each_port_takes_adjacent_pins() -> None:
    """A port's digital pins are a run of one header, in the order they sit in; its pots, adjacent analog pins."""
    pins = port_pins()
    for port in ports():
        digital = [pins[port.number, line] for line in port.own_lines if line not in POTS]
        header = HEADERS[port_header(port.number)]
        start = header.index(digital[0])
        assert header[start : start + len(digital)] == digital, port.number
        analog = [int(pins[port.number, line][1:]) for line in port.own_lines if line in POTS]
        assert analog == list(range(analog[0], analog[0] + len(analog))) if analog else True
    # The ports alternate between the headers
    assert [port_header(port.number) for port in ports()] == [0, 1, 0, 1]


def test_only_the_lines_panels_use_get_a_pin() -> None:
    used = {(port.number, line) for port in ports() for cable in port.cables for line in cable.signals}
    assert set(port_pins()) == used


def test_dimming_lines_are_on_pwm_pins_and_pots_on_analog_pins() -> None:
    assert set(DIMMING_PINS.values()) <= MEGA_PWM
    for (_, line), pin in port_pins().items():
        if line in PWM_LINES:
            assert pin in MEGA_PWM
        if line in POTS:
            assert pin.startswith('A')


def test_port_connectors_mirror_the_panel_cables() -> None:
    """Each line straight from its Arduino pin to its pin of the port's connector: the shared dimming lines to every
    port, the rails to every port's power."""
    controller = circuit()
    nets = controller.nets()
    connectors = iter(part for part in controller.parts if part.section == 'Ports')
    for port in ports():
        for cable in port.cables:
            connector = next(connectors)
            assert connector.lib_id == cable.lib_id
            for pin, line in cable.pinout.items():
                if line not in cable.signals:
                    assert connector.nets[pin] == line  # a rail
                    continue
                net = connector.nets[pin]
                assert net == (line if line in PWM_LINES else f'P{port.number}_{line}')
                assert ('A1', port_pins()[port.number, line]) in nets[net]


def test_the_arduino_powers_the_panels_logic_and_the_regulator_their_lights() -> None:
    controller = circuit()
    parts = {part.ref: part for part in controller.parts}
    nets = controller.nets()
    libraries = Libraries()
    arduino = parts['A1']
    five_volts = [pin.number for pin in libraries[arduino.lib_id].pins if pin.name == '5V']
    assert five_volts and {arduino.nets[pin] for pin in five_volts} == {'+5V'}  # from the PC's USB
    assert parts['U1'].nets['1'] == '+12V' and parts['U1'].nets['3'] == '+5VL'
    # Each port's ribbons carry the Arduino's 5 V, its power cable the regulator's and the 12 V
    for part in controller.parts:
        if part.section == 'Ports':
            rails = {line for line in part.nets.values() if line in ('+5V', '+5VL', '+12V')}
            assert rails == ({'+12V', '+5VL'} if part.value.endswith(' Power') else {'+5V'}), part.value
    assert {ref for ref, _ in nets['+5V']} - {'A1', '#FLG3'} <= {
        p.ref for p in controller.parts if p.section == 'Ports'
    }
    # The 12 V input: jack, resettable fuse, Schottky diode (anode in), then the rail, a TVS diode across it
    jack = next(part for part in controller.parts if part.value == '12V in')
    assert parts['F1'].nets == {'1': jack.nets['1'], '2': '12V_FUSED'}
    assert parts['D1'].nets == {'2': '12V_FUSED', '1': '+12V'}
    assert parts['D2'].lib_id == 'Device:D_TVS' and set(parts['D2'].nets.values()) == {'+12V', 'GND'}


def test_generated_files_are_up_to_date(tmp_path: Path) -> None:
    """The committed schematic, board and pin map match the code: run `make generate` after changing it."""
    controller = circuit()
    write_schematic(controller, tmp_path / f'{PROJECT}.kicad_sch')
    assert (tmp_path / f'{PROJECT}.kicad_sch').read_text() == (PCB_DIR / f'{PROJECT}.kicad_sch').read_text()
    committed = PCB_DIR / f'{PROJECT}.kicad_pcb'
    write_board(controller, board(controller), tmp_path / committed.name, routing=committed)
    assert (tmp_path / committed.name).read_text() == committed.read_text()
    assert pin_map() == (PCB_DIR / 'pin-map.md').read_text()
    assert bom_csv() == (PCB_DIR / 'cables.csv').read_text()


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


def test_connectors_sit_by_their_pins() -> None:
    """Each port's connectors on its pins' side of the Arduino, its pins' header."""
    controller = circuit()
    layout = board(controller)
    arduino_y = layout.placements['A1'].y
    for port in ports():
        refs = [p.ref for p in controller.parts if p.value.startswith(f'P{port.number} ')]
        above = port_header(port.number) == 1
        assert all((layout.placements[ref].y < arduino_y) == above for ref in refs), port.number


def test_pin_map_and_io_maps_are_printed_on_the_back_clear_of_pads() -> None:
    controller = circuit()
    layout = board(controller)
    footprints = Footprints()
    texts = [text for text in layout.texts if text.back]
    printed = '\n'.join(text.text for text in texts)
    for (number, line), pin in port_pins().items():
        assert f'{line} {pin}' in printed, (number, line)
    for port in ports():
        for block in port.io_map:
            assert '\n'.join(block) in printed, block[0]
    # Each block within the board, clear of the others and of the pads that come through
    left, top, right, bottom = layout.outline
    pads = [
        box.shift(layout.placements[part.ref].x, layout.placements[part.ref].y)
        for part in controller.parts
        if part.footprint
        for box in footprints[part.footprint].through
    ]
    areas = []
    for text in texts:
        width, height = text_extent(text.text.split('\n'), text.size)
        # A block grows from its anchor to the left of the board's front, and down; the title and version are centered
        if text.block:
            areas.append(Box(text.x - width, text.y, text.x, text.y + height))
        else:
            areas.append(Box.around(text.x, text.y, width / 2, height / 2))
    for i, area in enumerate(areas):
        assert Box(left, top, right, bottom).contains(area)
        assert not [other for other in areas[i + 1 :] + pads if other.overlaps(area)], texts[i].text.split('\n')[0]


def test_the_back_prints_the_title_and_the_version_beside_the_barcode() -> None:
    controller = circuit()
    layout = board(controller)
    (barcode,) = [part.ref for part in controller.parts if part.lib_id == BARCODE]
    square = layout.placements[barcode]
    texts = {text.text: text for text in layout.texts if text.back}
    assert square.back and controller.title in texts
    version = texts[VERSION_TEXT]
    beside = version_beside(Footprints()[FOOTPRINTS['barcode']].keepout).center
    assert (version.x, version.y) == pytest.approx((square.x + beside[0], square.y))


def test_bill_of_materials_takes_every_board() -> None:
    """`make bom` runs KiBot on the controller's project: kibot-bom.yaml adds every panel's schematic, once."""
    root = Path(__file__).resolve().parent.parent
    config = (root / 'kibot-bom.yaml').read_text()
    files = re.findall(r'\{file: (\S+\.kicad_sch),', config)
    assert sorted(files) == sorted(panel.schematic.relative_to(root).as_posix() for panel in all_panels())
    names = re.findall(r'name: ([a-z-]+), ref_id: .([a-z-]+):.\}', config)
    assert len(names) == len(files) + 1 and all(name == ref_id for name, ref_id in names)  # and the cables
    assert (PCB_DIR / f'{PROJECT}.kicad_sch').relative_to(root).as_posix() not in files  # the main project
    assert f'{{file: {(PCB_DIR / "cables.csv").relative_to(root).as_posix()}, ' in config


# Parts with no part number: bought elsewhere than DigiKey (see PART_NUMBERS)
UNORDERED = {
    'a320:Korry_Switch',
    'a320:Fire_Switch',
    'Switch:SW_SPDT',
    'a320:SW_Rotary_4x3',
    'Switch:SW_Rotary_1x12',
    ARDUINO,
    'Mechanical:MountingHole',
    'power:PWR_FLAG',
    BARCODE,
}


def test_every_part_has_a_part_number_but_those_bought_elsewhere() -> None:
    """The DigiKey BoM takes the parts with an MPN: on every board, all but UNORDERED, and every number is used."""
    parts = [part for panel in all_panels() for part in panel.circuit().parts] + circuit().parts
    assert {part.lib_id for part in parts if 'MPN' not in part.fields} <= UNORDERED
    used = {
        (part.lib_id, part.value if (part.lib_id, part.value) in PART_NUMBERS else None)
        for part in parts
        if 'MPN' in part.fields
    }
    assert used == set(PART_NUMBERS)


def test_digikey_pages_are_their_parts() -> None:
    """Each page is a part's, on the boards or in the cables, whose `DigiKey` field links it; its address names it."""
    parts = [part for panel in all_panels() for part in panel.circuit().parts] + circuit().parts
    fields = [part.fields for part in parts] + bom_rows()
    linked = {field['MPN']: field['DigiKey'] for field in fields if field.get('DigiKey')}
    assert linked == DIGIKEY_PAGES
    for mpn, page in DIGIKEY_PAGES.items():
        name = re.escape(re.sub('[/. ]', '-', mpn))  # as DigiKey writes it in its addresses
        assert re.fullmatch(rf'https://www\.digikey\.ch/en/products/detail/[^/]+/{name}/\d+', page)


def test_a_panel_carries_the_controller_on_holes_matching_its_own() -> None:
    """The carrier's board has the controller's holes, HOLE_SPAN apart in its corners, its faceplate doesn't."""
    (carrier,) = [panel for panel in all_panels() if panel.carries]
    layout = carrier.layout()
    xs, ys = sorted({x for x, _ in layout.mounts}), sorted({y for _, y in layout.mounts})
    assert len(layout.mounts) == 4 and (xs[1] - xs[0], ys[1] - ys[0]) == pytest.approx(HOLE_SPAN)
    assert all(mount not in layout.screws for mount in layout.mounts)
    holes = {part.position for part in carrier.circuit().parts if part.lib_id == 'Mechanical:MountingHole'}
    assert set(layout.mounts) <= holes
    area = layout.board
    assert area.min_x + 5 <= xs[0] and xs[1] <= area.max_x - 5 and area.min_y + 5 <= ys[0] and ys[1] <= area.max_y - 5
    controller = board(circuit())
    corners = [controller.placements[f'H{n}'] for n in range(1, 5)]
    across = max(hole.x for hole in corners) - min(hole.x for hole in corners)
    down = max(hole.y for hole in corners) - min(hole.y for hole in corners)
    assert (across, down) == pytest.approx(HOLE_SPAN)
    left, top, right, bottom = controller.outline
    assert (right - left, bottom - top) == SIZE


def test_every_cable_reaches_from_its_panel_to_its_port() -> None:
    """Each port's cables, long enough to pass the standoffs: the ribbons cut to 10 mm, the power leads as sold, or
    their wires cut to 10 mm past the longest."""
    ports_cables = {(port.number, cable) for port in ports() for cable in port.cables}
    assert {(run.port, run.cable) for run in runs()} == ports_cables
    for run in runs():
        assert run.length > STANDOFF
        if run.cable == POWER and run.length <= max(XH_LEADS):
            assert run.length in XH_LEADS
        else:
            assert run.length % 10 == 0
