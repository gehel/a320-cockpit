"""Checks that apply to every panel."""

from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons import scad
from panel.commons.electronics import io_map
from panel.commons.geometry import Box
from panel.commons.kicad.schematic import write_schematic
from panel.commons.layout import PRINT_BED, PRINT_MARGIN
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
    assert scad(panel.faceplate, panel.components, panel.width, panel.height) == panel.faceplate.read_text()
    pieces = panel.piece_regions() if len(panel.pieces) > 1 else [None]
    for path, region in zip(panel.pieces, pieces, strict=True):
        assert scad(path, panel.components, panel.width, panel.height, region) == path.read_text()
    assert sorted(panel.pieces) == sorted((panel.directory / 'print').glob('*.scad'))
    board = panel.circuit()
    write_schematic(board, tmp_path / panel.schematic.name)
    assert (tmp_path / panel.schematic.name).read_text() == panel.schematic.read_text()
    assert io_map(board) == panel.io_map.read_text()


def test_faceplate_pieces_fit_the_printer(panel: Panel) -> None:
    bed = Box(0, 0, PRINT_BED[0] - 2 * PRINT_MARGIN, PRINT_BED[1] - 2 * PRINT_MARGIN)
    plate = Box(0, 0, panel.width, panel.height)
    for piece in panel.piece_regions():
        left, right = max(piece.min_x, plate.min_x), min(piece.max_x, plate.max_x)
        bottom, top = max(piece.min_y, plate.min_y), min(piece.max_y, plate.max_y)
        assert Box(0, 0, right - left, top - bottom).union(bed) == bed


def test_faceplate_cuts_miss_holes_and_labels(panel: Panel) -> None:
    keepouts = [box for component in panel.components for box in component.keepouts()]
    for cut in panel.cuts():
        assert not [box for box in keepouts if box.min_x < cut < box.max_x]


def test_schematic_has_the_circuit_connectivity(panel: Panel) -> None:
    nets, _ = read_nets(panel.schematic)
    assert nets == {net: set(pins) for net, pins in panel.circuit().nets().items()}
