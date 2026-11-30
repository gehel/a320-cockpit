import pytest

from panel.commons.geometry import Box
from panel.commons.layout import faceplate_cuts


def test_faceplates_that_fit_the_bed_are_not_cut() -> None:
    assert faceplate_cuts(200, 100, []) == []


def test_cuts_go_round_holes_and_labels() -> None:
    # Halfway is taken: the closest cut clear of the box, 1 mm away
    assert faceplate_cuts(300, 100, [Box(140, 0, 160, 10)]) == [139.0]
    assert faceplate_cuts(600, 100, []) == [200.0, 400.0]


def test_faceplates_taller_than_the_bed_are_refused() -> None:
    with pytest.raises(ValueError, match='does not fit'):
        faceplate_cuts(300, 205, [])
