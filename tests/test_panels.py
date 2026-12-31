"""Checks that apply to every panel."""

import math
import re
from itertools import pairwise
from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons import KNOB_SCAD, PANELS_SCAD, Label, PositionedComponent, Potentiometer, SevenSegmentDisplay, scad
from panel.commons.electronics import DIGIT, FOOTPRINTS, cable_blocks, io_map
from panel.commons.geometry import Box, Point, segment_distance
from panel.commons.kicad.board import write_board
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.models import scad_settings
from panel.commons.kicad.schematic import write_schematic
from panel.commons.kicad.sexpr import Node, child, children, number, parse, text
from panel.commons.kicad.version import VERSION_TEXT
from panel.commons.layout import (
    LABEL_REACH,
    ORIGIN,
    PRINT_BED,
    PRINT_MARGIN,
    RAIL,
    RAIL_CLEARANCE,
    RAIL_STRIP,
    board_area,
    board_point,
    silk_keepouts,
    version_beside,
)
from panel.commons.mobiflight import POT_TURN
from panel.commons.panel import Panel, all_panels
from panel.overhead.lights import LDG_ELEV_SCALE

PANELS = all_panels()
PUSHBUTTON_SCAD = PANELS_SCAD.parents[2] / 'parts' / 'pushbutton' / 'pushbutton.scad'
STANDOFF_SCAD = PANELS_SCAD.parents[2] / 'parts' / 'standoff' / 'standoff.scad'
DIGIT_SPACER_SCAD = PANELS_SCAD.parents[2] / 'parts' / 'digit-spacer' / 'digit-spacer.scad'
GUARD_CLEARANCE = 0.5  # mm, between a guard and a line: half the line's width, and some play
TEXT_CLEARANCE = 0.7  # mm, between text and a line: half the line's width, and a gap the paint fills


@pytest.fixture(params=PANELS, ids=[p.module for p in PANELS])
def panel(request: pytest.FixtureRequest) -> Panel:
    return request.param


def test_panels_are_found() -> None:
    assert 'panel.overhead.lights' in [p.module for p in PANELS]


def test_component_ids_are_unique(panel: Panel) -> None:
    ids = [c.id for c in panel.components]
    assert len(ids) == len(set(ids))


def test_generated_files_are_up_to_date(panel: Panel, tmp_path: Path) -> None:
    """The committed files match the description: run `make generate` after changing it."""
    layout = panel.layout()
    components = panel.faceplate_components()
    assert scad(panel.faceplate, components, panel.plate) == panel.faceplate.read_text()
    pieces = layout.pieces() if len(panel.pieces) > 1 else [None]
    for path, region in zip(panel.pieces, pieces, strict=True):
        assert scad(path, components, panel.plate, region) == path.read_text()
    assert sorted(panel.pieces) == sorted((panel.directory / 'print').glob('*.scad'))
    circuit = panel.circuit()
    write_schematic(circuit, tmp_path / panel.schematic.name)
    assert (tmp_path / panel.schematic.name).read_text() == panel.schematic.read_text()
    write_board(circuit, panel.board_layout(), tmp_path / panel.board.name, routing=panel.board)
    assert (tmp_path / panel.board.name).read_text() == panel.board.read_text()
    assert io_map(circuit) == panel.io_map.read_text()


def test_faceplate_pieces_fit_the_printer(panel: Panel) -> None:
    bed = Box(0, 0, PRINT_BED[0] - 2 * PRINT_MARGIN, PRINT_BED[1] - 2 * PRINT_MARGIN)
    plate = panel.plate
    for piece in panel.layout().pieces():
        left, right = max(piece.min_x, plate.min_x), min(piece.max_x, plate.max_x)
        bottom, top = max(piece.min_y, plate.min_y), min(piece.max_y, plate.max_y)
        assert Box(0, 0, right - left, top - bottom).union(bed) == bed


def test_faceplate_cuts_miss_holes_and_labels(panel: Panel) -> None:
    keepouts = [box for component in panel.components for box in component.keepouts()]
    for cut in panel.layout().cuts:
        assert not [box for box in keepouts if box.min_x < cut < box.max_x]


def test_guards_stand_clear_of_the_other_markings(panel: Panel) -> None:
    """Each guard's blocks and cover keep off the faceplate's other holes, markings and screws, and off its own
    control's labels: its cover only sits on the control's outline. A line may start at the cover's edge, as from a
    Korry's outline, but not pass under it, nor touch a block."""
    components = panel.faceplate_components()
    for component in components:
        boxes = component.guard_boxes() if isinstance(component, PositionedComponent) else []
        if not boxes:
            continue
        own = [box for box in component.keepouts() if box not in boxes][1:]  # but the outline
        others = [box for other in components if other is not component for box in other.keepouts()]
        lines = [line for other in components for line in other.segments()]
        *blocks, cover = boxes
        for box in boxes:
            assert not [other for other in [*own, *others] if other.overlaps(box)], component.id
        for box in [*(block.grow(GUARD_CLEARANCE) for block in blocks), cover.grow(-GUARD_CLEARANCE)]:
            assert not [line for line in lines if _crosses(line, box)], component.id


def test_text_stands_clear_of_the_other_markings(panel: Panel) -> None:
    """Each component's text keeps off the other components' holes, markings, text and screws, and their lines keep
    TEXT_CLEARANCE off it: painted over and sanded back, the markings only read with some plate between them. A label
    may sit inside a box: only the box's lines count."""
    components = panel.faceplate_components()
    for component in components:
        if not isinstance(component, PositionedComponent):
            continue
        guard = component.guard_boxes()
        texts = [box for box in component.keepouts() if box not in guard]
        texts = texts if isinstance(component, Label) else texts[1:]  # but its hole and outline
        others = [other for other in components if other is not component]
        boxes = [box for other in others if isinstance(other, PositionedComponent) for box in other.keepouts()]
        lines = [line for other in others for line in other.segments()]
        for words in texts:
            assert not [box for box in boxes if box.overlaps(words)], component.id
            assert not [line for line in lines if _crosses(line, words.grow(TEXT_CLEARANCE))], component.id


def _crosses(line: tuple[Point, Point], box: Box) -> bool:
    """Whether a line passes through a box: some of the points along it are inside."""
    (x0, y0), (x1, y1) = line
    steps = max(1, math.ceil(math.dist(line[0], line[1]) / 0.1))
    return any(box.distance(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps) == 0 for i in range(steps + 1))


def test_the_back_prints_the_title_and_the_version_beside_the_barcode(panel: Panel) -> None:
    """The board's back prints its title, and the square where JLCPCB prints its barcode, with the boards' version
    and commit right after it as read on the back: on its left as seen from the front."""
    layout = panel.layout()
    (barcode,) = [part.ref for part in layout.circuit.parts if part.footprint == FOOTPRINTS['barcode']]
    square = layout.placements()[barcode]
    texts = {text.text: text for text in layout.texts() if text.back}
    assert square.back and layout.circuit.title in texts
    version = texts[VERSION_TEXT]
    beside = version_beside(Footprints()[FOOTPRINTS['barcode']].keepout).center
    assert (version.x, version.y) == pytest.approx((square.x + beside[0], square.y))
    assert beside[0] < 0


def test_each_faceplate_piece_is_screwed_to_the_board(panel: Panel) -> None:
    layout = panel.layout()
    keepouts = [box for component in panel.components for box in component.keepouts()]
    for piece in layout.pieces():
        screws = [(x, y) for x, y in layout.screws if piece.min_x < x < piece.max_x]
        assert len(screws) >= 3
        for x, y in screws:
            assert layout.board.distance(x, y) == 0
            assert not [box for box in keepouts if box.overlaps(Box.around(x, y, 3.3))]


def test_the_standoffs_stand_clear_of_the_boards_parts_and_the_faceplates_holes(panel: Panel) -> None:
    """The standoff at each screw (parts/standoff/standoff.scad), a hexagon, stands on the board clear of its parts,
    front and back (their leads come through), and under the faceplate clear of its holes."""
    corners = scad_settings(STANDOFF_SCAD)['across_flats'] / math.sqrt(3)  # the hexagon's circumradius
    layout = panel.layout()
    holes = {part.ref for part in layout.circuit.parts if part.footprint == FOOTPRINTS['screw']}
    parts = {ref: box for ref, box in layout.keepouts.items() if ref not in holes}
    keepouts = [box for component in panel.components for box in component.keepouts()]
    assert layout.screws
    for x, y in layout.screws:
        standoff = Box.around(x, y, corners)
        assert not [ref for ref, box in parts.items() if box.overlaps(standoff)], (x, y)
        assert not [box for box in keepouts if box.overlaps(standoff)], (x, y)


def test_the_round_pushbuttons_bases_stand_clear_of_what_reaches_the_faceplate(panel: Panel) -> None:
    """Each cap's base, wider than its hole (parts/pushbutton/pushbutton.scad), is just behind the faceplate, clear of
    the other parts the faceplate places and of the standoffs. The backlight's LEDs stay below it."""
    radius = scad_settings(PUSHBUTTON_SCAD)['base_dia'] / 2
    corners = scad_settings(STANDOFF_SCAD)['across_flats'] / math.sqrt(3)
    layout = panel.layout()
    front = [part for part in layout.circuit.parts if part.position and part.ref[0] != 'D']
    for button in front:
        if button.footprint != FOOTPRINTS['pushbutton']:
            continue
        x, y = layout.keepouts[button.ref].center
        for part in front:
            if part is not button:
                assert layout.keepouts[part.ref].distance(x, y) > radius, (button.ref, part.ref)
        assert not [at for at in layout.screws if math.dist(at, (x, y)) < radius + corners], button.ref


def test_the_digits_spacer_fits_every_display_and_the_digits_footprint(panel: Panel) -> None:
    """The spacer (parts/digit-spacer/digit-spacer.scad) is made for each display's number of digits, stands clear of
    the board's other parts, and has its slots over the footprint's rows of leads."""
    spacer = scad_settings(PANELS_SCAD, DIGIT_SPACER_SCAD)
    pads = Footprints()[FOOTPRINTS['digit']].pads
    xs, ys = {pad.x for pad in pads}, {pad.y for pad in pads}
    assert max(xs) - min(xs) == pytest.approx(2 * spacer['lead_row_x'])
    assert max(ys) - min(ys) == pytest.approx(spacer['lead_row_length'])
    layout = panel.layout()
    digits = {part.ref for part in layout.circuit.parts if part.lib_id == DIGIT}
    half_width = (spacer['digits'] * spacer['display_digit_pitch'] - spacer['side_gap']) / 2
    half_length = spacer['digit_length'] / 2
    for display in panel.components:
        if isinstance(display, SevenSegmentDisplay):
            assert display.digits == spacer['digits'], display.id
            x, y = display.x, display.y
            block = Box(x - half_width, y - half_length, x + half_width, y + half_length)
            assert not [ref for ref, box in layout.keepouts.items() if ref not in digits and box.overlaps(block)]


def test_boards_of_panels_as_wide_share_their_columns_and_fit_behind_the_faceplate(panel: Panel) -> None:
    board = panel.layout().board
    for other in PANELS:
        if other.width == panel.width:
            assert (board.min_x, board.max_x) == (other.layout().board.min_x, other.layout().board.max_x)
    assert board_area(panel.plate).contains(board)


def test_faceplates_are_their_panels_and_a_strip_over_each_rail(panel: Panel) -> None:
    assert (panel.plate.min_x, panel.plate.max_x) == (-RAIL_STRIP, panel.width + RAIL_STRIP)


def test_faceplate_is_screwed_to_both_rails_clear_of_the_board(panel: Panel) -> None:
    layout, plate = panel.layout(), panel.plate
    keepouts = [box for component in panel.components for box in component.keepouts()]
    lines = [line for component in panel.components for line in component.segments()]
    for x, rail in (
        (plate.min_x + RAIL / 2, Box(plate.min_x, plate.min_y, plate.min_x + RAIL, plate.max_y)),
        (plate.max_x - RAIL / 2, Box(plate.max_x - RAIL, plate.min_y, plate.max_x, plate.max_y)),
    ):
        screws = [(sx, sy) for sx, sy in layout.rails if sx == x]
        assert len(screws) >= 2
        assert not rail.grow(RAIL_CLEARANCE).overlaps(layout.board)
        for _, y in screws:
            assert plate.min_y + RAIL / 2 <= y <= plate.max_y - RAIL / 2
            assert not [box for box in keepouts if box.overlaps(Box.around(x, y, 3.3))]
            assert not [line for line in lines if segment_distance(x, y, *line) < 3.3]
    assert len(layout.rails) == len([kind for kind, *_ in _holes(panel) if kind == 'rail'])


def test_board_parts_do_not_overlap(panel: Panel) -> None:
    """The parts the layout places stay clear of each other; those the faceplate places have clear courtyards."""
    layout = panel.layout()
    footprints = Footprints()
    placed = {part.ref for part in layout.circuit.parts if part.position is None and part.ref in layout.spots}
    placed |= {part.ref for part in layout.circuit.parts if part.ref[0] in 'DH' and part.lib_id != DIGIT}
    boxes = layout.keepouts
    for ref, box in boxes.items():
        assert layout.board.contains(box), ref
    for ref in placed:
        assert not [other for other, box in boxes.items() if other != ref and box.overlaps(boxes[ref])], ref
    # On the KiCad board, where front footprints keep their orientation
    places = layout.placements()
    front = [part for part in layout.circuit.parts if part.position and part.ref not in placed]
    courtyards = [footprints[part.footprint].courtyard.shift(places[part.ref].x, places[part.ref].y) for part in front]
    for i, (part, courtyard) in enumerate(zip(front, courtyards, strict=True)):
        assert not [
            other.ref for other, box in zip(front[i + 1 :], courtyards[i + 1 :], strict=True) if box.overlaps(courtyard)
        ], part.ref


def test_resistors_sit_next_to_the_part_they_support(panel: Panel) -> None:
    """A switch's pull-ups right next to it on the board, as they are drawn off its contacts in the schematic."""
    layout = panel.layout()
    front = {part.ref for part in layout.circuit.parts if part.position}
    attached = [part for part in layout.circuit.parts if part.attached and part.near in front]
    assert attached
    for part in attached:
        assert part.near
        assert layout.keepouts[part.ref].grow(SUPPORT_GAP).overlaps(layout.keepouts[part.near]), (part.ref, part.near)


def test_schematic_has_the_circuit_connectivity(panel: Panel) -> None:
    nets, _ = read_nets(panel.schematic)
    assert nets == {net: set(pins) for net, pins in panel.circuit().nets().items()}


# The pinouts that don't fit beside their connector, left out: io-map.md has them
MISSING_PINOUTS: dict[str, set[str]] = {}


def test_cable_pinouts_are_printed_beside_their_connectors_clear_of_parts_and_pads(panel: Panel) -> None:
    layout = panel.layout()
    footprints = Footprints()
    printed = {block.lines[0] for block, _, _ in layout.pinouts}
    assert printed == {block.lines[0] for block in cable_blocks(layout.circuit)} - MISSING_PINOUTS.get(
        panel.module, set()
    )
    for block, _, area in layout.pinouts:
        assert area.grow(LABEL_REACH).overlaps(layout.keepouts[block.near]), block.lines[0]  # right beside it
    texts = [area for _, _, area in layout.pinouts]
    back = [box for ref, box in layout.keepouts.items() if layout.spots[ref].back]
    through = [
        box
        for part in layout.circuit.parts
        if part.ref in layout.spots and not layout.spots[part.ref].back
        for box in silk_keepouts(part, layout.spots[part.ref], footprints)
    ]
    for i, area in enumerate(texts):
        assert layout.board.contains(area)
        assert not [box for box in back + through + texts[i + 1 :] if box.overlaps(area)]


def test_parts_carry_their_datasheets(panel: Panel) -> None:
    """Parts drawn with a generic symbol get their own datasheet, in the schematic and on the board."""
    circuit = panel.circuit()
    pots = [part for part in circuit.parts if part.lib_id == 'Device:R_Potentiometer_MountingPin']
    power = [part for part in circuit.parts if part.value == 'Power cable']
    for part in pots + power:
        assert part.datasheet and part.datasheet.startswith('https://')
        assert f'(property "Datasheet" "{part.datasheet}"' in ' '.join(panel.schematic.read_text().split())
    board = panel.board.read_text()
    for part in pots + power:
        assert board.count(f'"{part.datasheet}"') >= 1


# Alignment of the faceplate's holes with the parts behind them. Both sides are read back from the
# committed files, independently of the generators: the holes from the faceplate's .scad, the parts
# from the board's .kicad_pcb, with each part's center taken from its footprint's own drawing.

# The footprint behind each kind of hole: <kind>_hole() in the faceplate
HOLE_FOOTPRINTS = {
    'korry': 'a320:Korry Switch',
    'fire': 'a320:Fire Switch',
    'pushbutton': 'Button_Switch_THT:SW_PUSH_6mm_H13mm',
    'switch': 'a320:ToggleSwitch_MTS-102_SPDT',
    'pot': 'a320:Potentiometer_Bourns_PTV09A-1_Single_Vertical',
    'selector': 'a320:rotary_switch_Lorlin_CK',
    'screw': 'MountingHole:MountingHole_3.2mm_M3',
    'display': 'a320:Sx39-1xxxxx',  # one digit per position in the window
}
ALIGNMENT_TOLERANCE = 0.01  # mm
SUPPORT_GAP = 10.0  # mm, at most between a resistor and the part it supports, on the board: about its length
HOLE_PATTERN = re.compile(r'^translate\(\[(-?[\d.]+), (-?[\d.]+)\]\) (\w+)_hole\(([^)]*)\);$', re.MULTILINE)


def _scad_setting(name: str) -> float:
    """A dimension set at the top of panels.scad."""
    found = re.search(rf'^{name}\s*=\s*(-?[\d.]+);', PANELS_SCAD.read_text(), re.MULTILINE)
    assert found, name
    return float(found.group(1))


def _holes(panel: Panel) -> list[tuple[str, float, float, str]]:
    """The faceplate's holes: kind, center on the KiCad board (mm, y down), arguments."""
    return [
        (kind, ORIGIN[0] + float(x), ORIGIN[1] + panel.height - float(y), arguments)
        for x, y, kind, arguments in HOLE_PATTERN.findall(panel.faceplate.read_text())
    ]


def _point(node: list[Node], name: str) -> tuple[float, float]:
    """The x and y of a node's child, such as (at x y) or (center x y)."""
    found = child(node, name)
    assert found, name
    return number(found[1]), number(found[2])


def _layer(node: list[Node]) -> str:
    found = child(node, 'layer')
    assert found
    return text(found[1])


def _footprint_center(footprint: list[Node]) -> tuple[float, float]:
    """The center of a part on the board: its footprint's largest outline, else its pads.

    A switch, pot or rotary switch draws its body or shaft as a circle or a
    rectangle around its center; a display digit draws neither, and its pads
    surround its window.
    """
    outlines: list[tuple[float, float, float]] = []  # (area, x, y), in footprint coordinates
    for node in children(footprint, 'fp_circle'):
        if _layer(node) in ('F.SilkS', 'F.Fab'):
            (cx, cy), (ex, ey) = _point(node, 'center'), _point(node, 'end')
            outlines.append((math.pi * ((ex - cx) ** 2 + (ey - cy) ** 2), cx, cy))
    for node in children(footprint, 'fp_rect'):
        if _layer(node) in ('F.SilkS', 'F.Fab'):
            (sx, sy), (ex, ey) = _point(node, 'start'), _point(node, 'end')
            outlines.append((abs((ex - sx) * (ey - sy)), (sx + ex) / 2, (sy + ey) / 2))
    if outlines:
        _, x, y = max(outlines)
    else:
        pads = [_point(pad, 'at') for pad in children(footprint, 'pad')]
        x = (min(px for px, _ in pads) + max(px for px, _ in pads)) / 2
        y = (min(py for _, py in pads) + max(py for _, py in pads)) / 2
    return _on_board(footprint, x, y)


def _on_board(footprint: list[Node], x: float, y: float) -> tuple[float, float]:
    """A point of a footprint, on the board: KiCad turns footprints counterclockwise, with y down."""
    at = child(footprint, 'at')
    assert at
    angle = math.radians(number(at[3]) if len(at) > 3 else 0)
    return (
        number(at[1]) + x * math.cos(angle) + y * math.sin(angle),
        number(at[2]) - x * math.sin(angle) + y * math.cos(angle),
    )


def _front_footprints(panel: Panel, lib_id: str) -> list[list[Node]]:
    """The board's footprints of a library id, checked to be on the front, facing the faceplate."""
    board = parse(panel.board.read_text())
    found = [node for node in children(board, 'footprint') if text(node[1]) == lib_id]
    for node in found:
        assert _layer(node) == 'F.Cu', (lib_id, _point(node, 'at'))
    return found


def _close(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return math.dist(a, b) <= ALIGNMENT_TOLERANCE


@pytest.mark.parametrize('kind', ['korry', 'pushbutton', 'switch', 'pot', 'selector', 'screw'])
def test_each_hole_has_its_part_behind_it(panel: Panel, kind: str) -> None:
    """Every hole of a kind has its part centered behind it, and every such part has its hole: but the holes of a
    board the panel carries, which the faceplate doesn't have."""
    holes = [(x, y) for hole_kind, x, y, _ in _holes(panel) if hole_kind == kind]
    centers = [_footprint_center(node) for node in _front_footprints(panel, HOLE_FOOTPRINTS[kind])]
    if kind == 'screw':
        mounts = [board_point(mount, panel.height) for mount in panel.layout().mounts]
        carried = [center for center in centers if any(_close(center, mount) for mount in mounts)]
        assert len(carried) == len(mounts)
        centers = [center for center in centers if center not in carried]
    assert len(centers) == len(holes)
    for hole in holes:
        matching = [center for center in centers if _close(center, hole)]
        assert len(matching) == 1, (kind, hole, matching)
        centers.remove(matching[0])


def test_display_digits_sit_behind_their_window(panel: Panel) -> None:
    """Each window shows as many digits as it is made for, centered in it, one digit pitch apart."""
    pitch = _scad_setting('display_digit_pitch')
    height = _scad_setting('display_height')
    digits = [_footprint_center(node) for node in _front_footprints(panel, HOLE_FOOTPRINTS['display'])]
    windows = [(x, y, arguments) for kind, x, y, arguments in _holes(panel) if kind == 'display']
    for x, y, arguments in windows:
        count_match = re.fullmatch(r'digits=(\d+)', arguments)
        assert count_match, arguments
        count = int(count_match.group(1))
        width = count * pitch + 2
        shown = sorted((dx, dy) for dx, dy in digits if abs(dx - x) < width / 2 and abs(dy - y) < height / 2)
        assert len(shown) == count, (x, y)
        assert all(math.isclose(dy, y, abs_tol=ALIGNMENT_TOLERANCE) for _, dy in shown)
        gaps = [right[0] - left[0] for left, right in pairwise(shown)]
        assert all(math.isclose(gap, pitch, abs_tol=ALIGNMENT_TOLERANCE) for gap in gaps)
        assert math.isclose(sum(dx for dx, _ in shown) / count, x, abs_tol=ALIGNMENT_TOLERANCE)
    assert len(digits) == sum(int(arguments.split('=')[1]) for _, _, arguments in windows)


def test_selector_pin_hole_faces_the_switch_stop(panel: Panel) -> None:
    """The faceplate's hole for the rotary switch's anti-rotation pin is on the side of the gap
    between its positions 1 and 12, where the switch has its pin."""
    pin_angle = _scad_setting('selector_pin_angle')  # counterclockwise from +x, faceplate y up
    for node in _front_footprints(panel, HOLE_FOOTPRINTS['selector']):
        pads = {text(pad[1]): pad for pad in children(node, 'pad')}
        first, last = (_on_board(node, *_point(pads[pad_number], 'at')) for pad_number in ('1', '12'))
        cx, cy = _footprint_center(node)
        gap_x, gap_y = (first[0] + last[0]) / 2 - cx, (first[1] + last[1]) / 2 - cy
        gap_angle = math.degrees(math.atan2(-gap_y, gap_x))  # back to y up
        assert math.isclose((gap_angle - pin_angle + 180) % 360 - 180, 0, abs_tol=1), _point(node, 'at')


# Where each knob points, its pot halfway through its travel, in degrees counterclockwise from the faceplate's +x: the
# temperature and dimmer knobs straight up, on the middle of the arc pot_outline() draws; LDG ELEV's 140° clockwise
# of AUTO, so that it stands on AUTO at the pot's counterclockwise stop, where the MobiFlight configuration reads
# AUTO (panel/overhead/lights/fenix.py)
KNOB_POINTERS = {'temperature': 90.0, 'integ-lt': 90.0, 'ldg-elev': LDG_ELEV_SCALE['AUTO'] - POT_TURN / 2}


def test_each_knob_points_at_its_scale(panel: Panel) -> None:
    """Each pot's knob points where its scale has it, its bore keyed on the shaft's flat as the pot's footprint
    turns it.

    Halfway through the PT01's travel, its shaft's flat faces its terminals (its datasheet: at its counterclockwise
    stop, the flat faces 40° clockwise of the side away from them, and it turns 280° clockwise from there). A knob's
    pointer stands `<knob>_pointer` degrees clockwise of its bore's flat (knob.scad).
    """
    settings = scad_settings(KNOB_SCAD)
    pots = [component for component in panel.components if isinstance(component, Potentiometer)]
    footprints = _front_footprints(panel, HOLE_FOOTPRINTS['pot'])
    assert len(footprints) == len(pots)
    for node in footprints:
        center = _footprint_center(node)
        (pot,) = [pot for pot in pots if _close(board_point((pot.x, pot.y), panel.height), center)]
        pads = {text(pad[1]): pad for pad in children(node, 'pad')}
        terminals = [_on_board(node, *_point(pads[pad_number], 'at')) for pad_number in ('1', '2', '3')]
        towards_x = sum(x for x, _ in terminals) / 3 - center[0]
        towards_y = sum(y for _, y in terminals) / 3 - center[1]
        flat = math.degrees(math.atan2(-towards_y, towards_x))  # back to y up
        pointer = flat - settings[f'{pot.knob.replace("-", "_")}_pointer']
        assert math.isclose((pointer - KNOB_POINTERS[pot.knob] + 180) % 360 - 180, 0, abs_tol=1), pot.id
