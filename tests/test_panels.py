"""Checks that apply to every panel."""

from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons import scad
from panel.commons.electronics import DIGIT, io_blocks, io_map
from panel.commons.geometry import Box
from panel.commons.kicad.board import write_board
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.schematic import write_schematic
from panel.commons.layout import PLATE_MARGIN, PRINT_BED, PRINT_MARGIN, silk_keepouts
from panel.commons.panel import Panel, all_panels

PANELS = all_panels()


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
    assert scad(panel.faceplate, components, panel.width, panel.height) == panel.faceplate.read_text()
    pieces = layout.pieces(panel.width) if len(panel.pieces) > 1 else [None]
    for path, region in zip(panel.pieces, pieces, strict=True):
        assert scad(path, components, panel.width, panel.height, region) == path.read_text()
    assert sorted(panel.pieces) == sorted((panel.directory / 'print').glob('*.scad'))
    circuit = panel.circuit()
    write_schematic(circuit, tmp_path / panel.schematic.name)
    assert (tmp_path / panel.schematic.name).read_text() == panel.schematic.read_text()
    write_board(circuit, panel.board_layout(), tmp_path / panel.board.name, routing=panel.board)
    assert (tmp_path / panel.board.name).read_text() == panel.board.read_text()
    assert io_map(circuit) == panel.io_map.read_text()


def test_faceplate_pieces_fit_the_printer(panel: Panel) -> None:
    bed = Box(0, 0, PRINT_BED[0] - 2 * PRINT_MARGIN, PRINT_BED[1] - 2 * PRINT_MARGIN)
    plate = Box(0, 0, panel.width, panel.height)
    for piece in panel.layout().pieces(panel.width):
        left, right = max(piece.min_x, plate.min_x), min(piece.max_x, plate.max_x)
        bottom, top = max(piece.min_y, plate.min_y), min(piece.max_y, plate.max_y)
        assert Box(0, 0, right - left, top - bottom).union(bed) == bed


def test_faceplate_cuts_miss_holes_and_labels(panel: Panel) -> None:
    keepouts = [box for component in panel.components for box in component.keepouts()]
    for cut in panel.layout().cuts:
        assert not [box for box in keepouts if box.min_x < cut < box.max_x]


def test_each_faceplate_piece_is_screwed_to_the_board(panel: Panel) -> None:
    layout = panel.layout()
    keepouts = [box for component in panel.components for box in component.keepouts()]
    for piece in layout.pieces(panel.width):
        screws = [(x, y) for x, y in layout.screws if piece.min_x < x < piece.max_x]
        assert len(screws) >= 3
        for x, y in screws:
            assert layout.board.distance(x, y) == 0
            assert not [box for box in keepouts if box.overlaps(Box.around(x, y, 3.3))]


def test_boards_share_their_columns_and_fit_behind_the_faceplate(panel: Panel) -> None:
    board = panel.layout().board
    assert (board.min_x, board.max_x) == (PANELS[0].layout().board.min_x, PANELS[0].layout().board.max_x)
    assert Box(0, 0, panel.width, panel.height).grow(-PLATE_MARGIN).contains(board)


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


def test_schematic_has_the_circuit_connectivity(panel: Panel) -> None:
    nets, _ = read_nets(panel.schematic)
    assert nets == {net: set(pins) for net, pins in panel.circuit().nets().items()}


def test_io_map_is_printed_clear_of_parts_and_pads(panel: Panel) -> None:
    layout = panel.layout()
    footprints = Footprints()
    texts = [area for _, _, area in layout.io]
    lines = [line for block, _, _ in layout.io for line in block.lines]
    assert len(lines) == sum(len(block.lines) for block in io_blocks(layout.circuit))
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
    power = [part for part in circuit.parts if part.value == '12V cable']
    for part in pots + power:
        assert part.datasheet and part.datasheet.startswith('https://')
        assert f'(property "Datasheet" "{part.datasheet}"' in ' '.join(panel.schematic.read_text().split())
    board = panel.board.read_text()
    for part in pots + power:
        assert board.count(f'"{part.datasheet}"') >= 1
