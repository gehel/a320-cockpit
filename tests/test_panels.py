"""Checks that apply to every panel."""

from pathlib import Path

import pytest
from schematic_nets import read_nets

from panel.commons import scad
from panel.commons.electronics import io_map
from panel.commons.kicad.schematic import write_schematic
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
    board = panel.circuit()
    write_schematic(board, tmp_path / panel.schematic.name)
    assert (tmp_path / panel.schematic.name).read_text() == panel.schematic.read_text()
    assert io_map(board) == panel.io_map.read_text()


def test_schematic_has_the_circuit_connectivity(panel: Panel) -> None:
    nets, _ = read_nets(panel.schematic)
    assert nets == {net: set(pins) for net, pins in panel.circuit().nets().items()}
