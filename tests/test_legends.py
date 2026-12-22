"""The Korrys' legends: a square for each Korry, cut to its button's recess, on one A4 sheet and on 10 cm sheets,
that `make legends` writes."""

import re
from pathlib import Path

import pytest

from panel.commons import FirePushButton, KorrySwitch
from panel.commons.legends import (
    BOX,
    BOX_LINE,
    BOX_MARGIN,
    CAP_HEIGHT,
    FIRE_LEGENDS,
    FIRE_PIECE,
    LEGEND_SIZE,
    PAGE,
    PIECE,
    RECESS,
    SMALL_MARGIN,
    SMALL_PAGE,
    WINDOW,
    WINDOW_OFFSET,
    Legend,
    legend_size,
    legends,
    sheet,
    sheets,
    small_sheets,
    text_width,
)
from panel.commons.panel import Panel
from panel.overhead.lanes import OVERHEAD
from panel.overhead.legends import write


def test_make_legends_writes_every_sheet_from_scratch(tmp_path: Path) -> None:
    """Into build/legends/, generated for each build rather than committed: what an earlier run left goes."""
    folder = tmp_path / 'legends'
    folder.mkdir()
    (folder / 'stale.svg').write_text('')
    found = sheets(legends(OVERHEAD.stacks))
    written = write(folder)
    assert written == [folder / name for name in found] and sorted(written) == sorted(folder.iterdir())
    assert [path.read_text() for path in written] == list(found.values())
    small = small_sheets(legends(OVERHEAD.stacks))
    mirrored = small_sheets(legends(OVERHEAD.stacks), mirrored=True)
    assert found == {
        'legends-A4.svg': sheet(legends(OVERHEAD.stacks)),
        **{f'legends-10x10cm-{number}.svg': svg for number, svg in enumerate(small, 1)},
        'legends-A4-mirrored.svg': sheet(legends(OVERHEAD.stacks), mirrored=True),
        **{f'legends-10x10cm-mirrored-{number}.svg': svg for number, svg in enumerate(mirrored, 1)},
    }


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
    found = [legend for legend in legends(OVERHEAD.stacks) if not legend.fire]
    assert sorted(switch for legend in found for switch in legend.switches) == sorted(korrys)
    assert len({(legend.texts, legend.boxed) for legend in found}) == len(found)
    # The most taken first. No Korry is blank: the unlit guarded pushbuttons are round ones
    assert found[0].name == 'FAULT / OFF'
    assert (None, None) not in {legend.texts for legend in found}


def test_each_fire_pushbutton_takes_a_clear_piece_its_legends_black() -> None:
    """As the A320's, which glows red all over: FIRE large above the middle, PUSH small below, in the button's
    recess, under the Korrys' squares."""
    *_, fire = legends(OVERHEAD.stacks)
    assert fire.fire and fire.name == 'FIRE / PUSH' == ' / '.join(FirePushButton.legends)
    assert [switch for _, switch in fire.switches] == ['ENG 1 FIRE', 'APU FIRE', 'ENG 2 FIRE']
    assert pytest.approx((38.2, 18.2)) == FIRE_PIECE
    for text, cap, height in FIRE_LEGENDS:
        assert text_width(text, cap / CAP_HEIGHT, bold=True) <= FIRE_PIECE[0] - 2, text
        assert abs(height) + cap / 2 <= FIRE_PIECE[1] / 2 - 1, text
    alone = sheet([fire])
    assert alone.count('fill="black">FIRE</text>') == alone.count('fill="black">PUSH</text>') == 3
    assert '<rect' not in alone.split('</text>', 3)[-1].split('Which switches')[0]  # clear: no black square


def test_a_blank_square_is_named_so() -> None:
    blank = Legend((None, None), (('panel', 'PLAIN'),))
    assert blank.name == 'blank'
    assert '>blank</text>' in sheet([Legend(('FAULT', 'OFF'), (('panel', 'PUMP'),)), blank])


def test_a_square_fits_its_buttons_recess_and_covers_its_windows() -> None:
    """As korry.scad makes the button: a 13.3 mm recess, and two windows either side of the divider."""
    assert pytest.approx((13.3, 13.3)) == RECESS
    assert pytest.approx((13.2, 13.2)) == PIECE
    assert pytest.approx((12.5, 5.85)) == WINDOW
    assert WINDOW[0] < PIECE[0]
    assert WINDOW_OFFSET + WINDOW[1] / 2 < PIECE[1] / 2


def test_every_legend_fits_its_window() -> None:
    texts = {text for legend in legends(OVERHEAD.stacks) for text in legend.texts if text}
    for text in texts:
        assert text_width(text, legend_size(text), bold=True) <= WINDOW[0] - 1, text
    assert legend_size('FAULT') == 3.2
    assert legend_size('ON BAT') < 3.2


def test_a_pushbuttons_lower_legend_is_boxed_and_a_lights_none() -> None:
    """As the A320's: OFF, ON, ALTN… in a box, which shows how the button stands; a light has none, as EMER EXIT LT's
    OFF, which takes a square of its own."""
    found = {legend.texts: legend for legend in legends(OVERHEAD.stacks) if legend.boxed == (False, True)}
    assert {('FAULT', 'OFF'), ('FAULT', 'ALTN'), ('AVAIL', 'ON'), ('SQUIB', 'DISCH'), (None, 'OFF')} <= set(found)
    assert ('adirs', 'COCKPIT DOOR VIDEO') in found[(None, 'OFF')].switches
    lights = {legend.texts: legend for legend in legends(OVERHEAD.stacks) if legend.boxed == (False, False)}
    assert {('ON BAT', None), ('DISCH 1', 'DISCH 2'), (None, 'OFF')} <= set(lights)
    assert ('lights', 'EMER EXIT LT LIGHT') in lights[(None, 'OFF')].switches
    assert KorrySwitch('K', 0, 0, legends=(None, None)).boxed == (False, False)


def test_a_box_fits_its_window_and_its_legend_the_box() -> None:
    assert BOX[0] + BOX_LINE < WINDOW[0] - 1
    assert BOX[1] + BOX_LINE < WINDOW[1]
    assert BOX[1] - BOX_LINE - LEGEND_SIZE * CAP_HEIGHT > 1  # the capitals, 0.5 mm clear of the line
    found = legends(OVERHEAD.stacks)
    boxed = {text for legend in found for text, box in zip(legend.texts, legend.boxed, strict=True) if text and box}
    room = BOX[0] - BOX_LINE - 2 * BOX_MARGIN
    for text in boxed:
        assert text_width(text, legend_size(text, boxed=True), bold=True) == pytest.approx(
            min(room, text_width(text, LEGEND_SIZE, bold=True))
        ), text
    assert legend_size('OFF', boxed=True) == LEGEND_SIZE
    assert legend_size('DISCH', boxed=True) < legend_size('DISCH')
    # One box on the film for each boxed legend
    pieces = sum(len(legend.switches) * sum(legend.boxed) for legend in found)
    assert sheet(found).count(f'fill="none" stroke="white" stroke-width="{BOX_LINE:g}"') == pieces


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


# A piece's legends, white on a square, black on a FIRE pushbutton's piece
PIECE_TEXT = re.compile(r'text-anchor="middle" fill="(?:white|black)">([^<]+)</text>')


def test_the_10cm_sheets_hold_the_a4_sheets_pieces_in_its_order() -> None:
    """Five rows of six squares a sheet, and the FIRE pushbuttons' pieces on a sheet of their own: they don't fit
    under the last squares."""
    found = legends(OVERHEAD.stacks)
    sheets = small_sheets(found)
    assert len(sheets) == 4
    assert PIECE_TEXT.findall(''.join(sheets)) == PIECE_TEXT.findall(sheet(found))
    squares = [svg.count('fill="black"/>') for svg in sheets]
    assert squares == [30, 30, 25, 0] and sum(squares) == sum(len(legend.switches) for legend in found[:-1])
    assert sheets[-1].count('>FIRE</text>') == 3
    assert 'legends, 1 of 4</title>' in sheets[0] and 'legends, 4 of 4</title>' in sheets[3]


def test_the_10cm_sheets_stay_within_their_margins() -> None:
    """The printer leaves SMALL_MARGIN around them: the squares, the cut marks and the text's anchors stay inside."""
    low, high = SMALL_MARGIN, SMALL_PAGE[0] - SMALL_MARGIN
    for svg in small_sheets(legends(OVERHEAD.stacks)):
        for element in re.findall(r'<(?:rect|line|text) [^>]*>', svg):
            numbers = dict(re.findall(r' (x|y|x1|y1|x2|y2|width|height)="([-\d.]+)"', element))
            x = [float(numbers[key]) for key in ('x', 'x1', 'x2') if key in numbers]
            y = [float(numbers[key]) for key in ('y', 'y1', 'y2') if key in numbers]
            if element.startswith('<rect'):
                x.append(x[0] + float(numbers['width']))
                y.append(y[0] + float(numbers['height']))
            assert all(low <= value <= high for value in x + y), element


def test_a_piece_larger_than_the_10cm_sheet() -> None:
    fire = Legend(FirePushButton.legends, (('panel', 'ENG 1 FIRE'),), fire=True)
    assert len(small_sheets([fire])) == 1
    with pytest.raises(ValueError, match='piece takes more than a 30 mm sheet'):
        small_sheets([fire], page=(30, 30))


# What a sheet draws: its pieces' and its cut marks' shapes, and the scale bar
SHAPES = re.compile(r'<(?:rect|line) [^>]*>')


@pytest.mark.parametrize('small', [False, True], ids=['A4', '10x10cm'])
def test_a_mirrored_sheet_is_the_other_seen_from_behind(small: bool) -> None:
    """To print on the film's back face: the same pieces and marks, mirrored across the sheet, its title and its
    instructions saying so. The A4 one's instructions are a line longer: its blocks move down."""
    found = legends(OVERHEAD.stacks)
    if small:
        plain, mirrored = small_sheets(found), small_sheets(found, mirrored=True)
        assert len(plain) == len(mirrored) == 4
    else:
        plain, mirrored = [sheet(found)], [sheet(found, mirrored=True)]
    width = SMALL_PAGE[0] if small else PAGE[0]
    for one, other in zip(plain, mirrored, strict=True):
        if small:
            assert SHAPES.findall(one) == SHAPES.findall(other)
        else:
            across = re.compile(r' y\d?="[^"]*"')
            assert [across.sub('', shape) for shape in SHAPES.findall(one)] == [
                across.sub('', shape) for shape in SHAPES.findall(other)
            ]
        assert PIECE_TEXT.findall(one) == PIECE_TEXT.findall(other)
        assert 'transform' not in one
        assert other.count(f'<g transform="matrix(-1 0 0 1 {width:g} 0)">') == 1 and other.endswith('</g>\n</svg>\n')
        assert 'legends, mirrored' in other.split('</title>')[0]
        assert 'Mirrored,' in other and 'back face' in other and 'Mirrored' not in one
