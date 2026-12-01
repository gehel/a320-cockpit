"""The overhead's overview: every panel in its lane, drawn from the descriptions, the planned ones marked."""

import dataclasses
import xml.etree.ElementTree as ElementTree

import pytest

from panel.commons.layout import PRINT_BED, PRINT_MARGIN
from panel.commons.overview import PLANNED_MARK, PLANNED_STATUS, Section, Stack, faceplate_size
from panel.commons.panel import all_panels
from panel.overhead import lights
from panel.overhead.lanes import CENTER, LEFT, OVERHEAD, OVERVIEW, RIGHT, ROW_HEIGHT, SIDE_WIDTH


def test_overview_is_up_to_date() -> None:
    """The committed overview matches the panels: run `make generate` after changing one."""
    assert OVERHEAD.svg() == OVERVIEW.read_text()


def test_every_overhead_panel_is_in_a_lane_once() -> None:
    built = [panel.module for stack in OVERHEAD.stacks for panel in stack.built]
    assert sorted(built) == sorted(panel.module for panel in all_panels() if panel.module.startswith('panel.overhead.'))
    assert len(built) == len(set(built))


def test_planned_panels_are_estimated_by_their_rows_and_fit_the_bed() -> None:
    planned = [panel for stack in OVERHEAD.stacks for panel in stack.planned]
    assert planned
    for panel in planned:
        assert panel.height == round(len(panel.rows) * ROW_HEIGHT)
        assert 0 < panel.height <= PRINT_BED[1] - 2 * PRINT_MARGIN, panel.title
        assert panel.controls > 0


def test_side_lanes_are_narrower_and_estimated_the_center_one_is_built() -> None:
    assert CENTER.width == lights.PANEL.width and not CENTER.estimated
    assert LEFT.width == RIGHT.width == SIDE_WIDTH < CENTER.width
    assert LEFT.estimated and RIGHT.estimated


def test_lanes_line_up_on_the_forward_overhead_the_aft_panels_above_the_center() -> None:
    assert LEFT.lead == RIGHT.lead == 0
    assert CENTER.lead == sum(panel.height for panel in CENTER.sections[0].panels) > 0
    assert all(panel in CENTER.planned for panel in CENTER.sections[0].panels)


def test_overview_lists_each_panel_with_its_size_and_marks_the_planned_ones() -> None:
    svg = ElementTree.fromstring(OVERHEAD.svg())
    texts = [''.join(element.itertext()) for element in svg.iter('{http://www.w3.org/2000/svg}text')]
    for stack in OVERHEAD.stacks:
        for panel in stack.panels:
            assert panel.title in texts
            assert faceplate_size(stack, panel) in texts
        for planned in stack.planned:
            assert '~' in faceplate_size(stack, planned)
    count = sum(len(stack.planned) for stack in OVERHEAD.stacks)
    assert texts.count(PLANNED_MARK) == texts.count(PLANNED_STATUS) == count


def test_a_stack_refuses_panels_of_different_widths() -> None:
    narrow = dataclasses.replace(lights.PANEL, width=lights.PANEL.width - 10)
    with pytest.raises(ValueError, match='all as wide'):
        _ = Stack('lane', (Section('forward', (lights.PANEL, narrow)),)).width
