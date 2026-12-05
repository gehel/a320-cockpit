import pytest

from panel.commons.geometry import Box
from panel.commons.layout import RAIL, RAIL_CLEARANCE, NoRoom, board_area, columns, faceplate_cuts, rail_screws


def test_faceplates_that_fit_the_bed_are_not_cut() -> None:
    assert faceplate_cuts(Box(0, 0, 200, 100), []) == []


def test_cuts_go_round_holes_and_labels() -> None:
    # Halfway is taken: the closest cut clear of the box, 1 mm away
    assert faceplate_cuts(Box(0, 0, 300, 100), [Box(140, 0, 160, 10)]) == [139.0]
    assert faceplate_cuts(Box(0, 0, 600, 100), []) == [200.0, 400.0]


def test_cuts_share_the_whole_plate_strips_included() -> None:
    assert faceplate_cuts(Box(-10, 0, 320, 100), []) == [155.0]


def test_faceplates_taller_than_the_bed_are_refused() -> None:
    with pytest.raises(ValueError, match='does not fit'):
        faceplate_cuts(Box(0, 0, 300, 205), [])


def test_boards_stay_clear_of_the_rails() -> None:
    plate = Box(-10, 0, 320, 100)
    area = board_area(plate)
    assert (area.min_x, area.max_x) == (-10 + RAIL + RAIL_CLEARANCE, 320 - RAIL - RAIL_CLEARANCE)
    assert columns([Box(8, 0, 200, 10), None, Box(100, 0, 298, 10)], plate) == (8, 298)
    with pytest.raises(ValueError, match='reach the rails'):
        columns([Box(area.min_x - 0.5, 0, 200, 10)], plate)


def test_rail_screws_go_down_each_side_on_the_rails_slot() -> None:
    plate = Box(-10, 0, 320, 300)
    left, right = -10 + RAIL / 2, 320 - RAIL / 2
    # Near the corners, and between them no more than RAIL_PITCH apart
    assert rail_screws(plate, [], []) == [(x, y) for x in (left, right) for y in (7.5, 102.5, 197.5, 292.5)]


def test_rail_screws_move_along_the_side_round_labels_and_lines() -> None:
    plate = Box(-10, 0, 320, 100)
    label = Box(-3, 0, 2, 12)  # over the bottom-left screw's spot
    line = ((-10.0, 90.0), (0.0, 90.0))  # across the top-left one's
    screws = rail_screws(plate, [label], [line])
    assert screws[:2] == [(-2.5, 16.5), (-2.5, 85.5)]  # 4.5 mm past the label and the line, in half-mm steps
    with pytest.raises(NoRoom, match=r'near y = 7\.5'):
        rail_screws(plate, [Box(-10, 0, 0, 100)], [])
