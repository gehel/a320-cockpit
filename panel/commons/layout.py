"""Layout of a panel: how its faceplate is cut to fit the printer.

Coordinates are the faceplate's: millimetres from its bottom-left corner, y up.

Faceplates wider than the printer's bed are cut in pieces, between holes and
labels.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from panel.commons.geometry import Box

PRINT_BED = (250.0, 210.0)  # Prusa MK3S
PRINT_MARGIN = 3.0  # left free around a piece on the bed
CUT_CLEARANCE = 1.0  # faceplate cut to holes and labels


def faceplate_cuts(width: float, height: float, keepouts: Sequence[Box]) -> list[float]:
    """Where to cut the faceplate so that each piece fits the bed: straight cuts that miss every hole and label."""
    bed_x, bed_y = PRINT_BED[0] - 2 * PRINT_MARGIN, PRINT_BED[1] - 2 * PRINT_MARGIN
    if height > bed_y:
        raise ValueError(f'a {height} mm tall faceplate does not fit the {PRINT_BED[1]} mm bed')
    pieces = math.ceil(width / bed_x)
    boxes = [box.grow(CUT_CLEARANCE) for box in keepouts]
    cuts: list[float] = []
    for i in range(1, pieces):
        left = cuts[-1] if cuts else 0.0
        ideal = width * i / pieces
        candidates = sorted((x / 2 for x in range(int(2 * left) + 1, int(2 * width))), key=lambda x: abs(x - ideal))
        for x in candidates:
            fits = x - left <= bed_x and width - x <= bed_x * (pieces - i)
            if fits and not any(box.min_x < x < box.max_x for box in boxes):
                cuts.append(x)
                break
        else:
            raise ValueError(f'no straight cut between the holes and labels for piece {i} of the faceplate')
    return cuts
