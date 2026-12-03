"""The Korrys' legends: a square for each Korry, cut to its button's recess, on one A4 sheet kept up to date."""

import pytest

from panel.commons import KorrySwitch
from panel.commons.legends import (
    PIECE,
    RECESS,
    WINDOW,
    WINDOW_OFFSET,
    Legend,
    legend_size,
    legends,
    sheet,
    text_width,
)
from panel.commons.panel import Panel
from panel.overhead.lanes import LEGENDS, OVERHEAD


def test_legend_sheet_is_up_to_date() -> None:
    """The committed sheet matches the panels: run `make generate` after changing one."""
    assert sheet(legends(OVERHEAD.stacks)) == LEGENDS.read_text()


def test_each_korry_takes_one_square_and_the_same_legends_the_same() -> None:
    korrys = [
        (panel.directory.name.replace('_', '-'), component.id)
        for stack in OVERHEAD.stacks
        for section in stack.sections
        for panel in section.panels
        if isinstance(panel, Panel)
        for component in panel.components
        if isinstance(component, KorrySwitch)
    ]
    found = legends(OVERHEAD.stacks)
    assert sorted(switch for legend in found for switch in legend.switches) == sorted(korrys)
    assert len({legend.texts for legend in found}) == len(found)
    # The most taken first, the blank ones last
    assert found[0].name == 'FAULT / OFF'
    assert found[-1].name == 'blank'


def test_a_square_fits_its_buttons_recess_and_covers_its_windows() -> None:
    """As korry.scad makes the button: a 13.9 mm recess, and two windows either side of the divider."""
    assert pytest.approx((13.9, 13.9)) == RECESS
    assert pytest.approx((13.8, 13.8)) == PIECE
    assert pytest.approx((13.1, 6.15)) == WINDOW
    assert WINDOW[0] < PIECE[0]
    assert WINDOW_OFFSET + WINDOW[1] / 2 < PIECE[1] / 2


def test_every_legend_fits_its_window() -> None:
    texts = {text for legend in legends(OVERHEAD.stacks) for text in legend.texts if text}
    for text in texts:
        assert text_width(text, legend_size(text), bold=True) <= WINDOW[0] - 1, text
    assert legend_size('FAULT') == 3.2
    assert legend_size('ON BAT') < 3.2


def test_widths_are_arials() -> None:
    assert text_width('FAULT', 1, bold=True) == pytest.approx(3.277)
    assert text_width('Il 1', 10) == pytest.approx(10 * (0.278 + 0.222 + 0.278 + 0.556))


def test_the_notes_wrap_and_name_each_panel_once_per_square() -> None:
    svg = sheet(legends(OVERHEAD.stacks))
    assert '<tspan font-weight="bold">adirs:</tspan> IR 1, IR 3, IR 2, ADR 1, ADR 3, ADR 2;' in svg
    # Its IRs and ADRs, its COCKPIT DOOR VIDEO and its ON BAT light: three kinds of square
    assert svg.count('<tspan font-weight="bold">adirs:</tspan>') == 3


def test_too_many_squares_for_a_sheet() -> None:
    many = [Legend(('FAULT', 'OFF'), tuple(('panel', f'PUMP {index}') for index in range(400)))]
    with pytest.raises(ValueError, match='more than an A4 sheet'):
        sheet(many)
