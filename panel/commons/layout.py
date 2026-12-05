"""Layout of a panel: where its board's parts go, and how its faceplate is cut to fit the printer.

Coordinates are the panel's: millimetres from the bottom-left corner of the panel as drawn,
y up. The faceplate is wider: a strip down each side, over the rail it is screwed to.

The board's front faces the faceplate. The parts mounted through the faceplate
(switches, Korrys, pots, selectors, display digits) sit there at the panel's
positions, with the backlight LEDs and the mounting holes. Everything else
(chips, resistors, capacitors, connectors) goes on the back, each part where
it fits closest to the parts it connects to: a switch's pull-ups first, right
next to it, before the backlight's LEDs take the room.

The panels are mounted on two rails, 1515 aluminium profiles behind the
faceplates' sides, each faceplate screwed into both. Every board spans the
same columns, between the rails, as wide as the widest panel needs, and is
as tall as its own parts need. Faceplates wider than the printer's bed are cut
in pieces, between holes and labels; each piece gets its own screws to the
board, which holds the pieces together.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from itertools import pairwise

from panel.commons import Component
from panel.commons.electronics import FOOTPRINTS, Backlight, PanelCircuit, SilkBlock, cable_blocks
from panel.commons.geometry import Box, Point, segment_distance
from panel.commons.kicad.board import Placement, Text, text_extent
from panel.commons.kicad.footprints import Footprints
from panel.commons.kicad.schematic import POWER_NETS, Part
from panel.commons.kicad.version import VERSION_LENGTH, VERSION_TEXT

PRINT_BED = (250.0, 210.0)  # Prusa MK3S
PRINT_MARGIN = 3.0  # left free around a piece on the bed
PLATE_MARGIN = 3.0  # faceplate edge to board edge, top and bottom
RAIL = 15.0  # the rail behind each side of the faceplates, flush with its edge: a 1515 aluminium profile
RAIL_STRIP = 10.0  # the faceplate past the panel as drawn, each side, over its rail
RAIL_CLEARANCE = 2.0  # rail to board edge
RAIL_INSET = RAIL / 2  # rail screw center to the faceplate's top or bottom edge, as far as to its side
RAIL_PITCH = 120.0  # at most between rail screws along a side
EDGE_MARGIN = 1.0  # board edge to part keepouts
CLEARANCE = 1.0  # between parts' keepouts
CUT_CLEARANCE = 1.0  # faceplate cut to holes and labels
SCREW_INSET = 5.0  # screw center to board edge or faceplate cut
SCREW_PITCH = 160.0  # at most between screws along a piece's edge
SCREW_SEARCH = 40.0  # how far a screw may move from its ideal spot
SCREW_CLEARANCE = 4.2  # screw center to faceplate lines: the head's radius, half a line and 0.5 mm
SCREW_DIA = 6.6  # the countersunk head, as screw_head_dia in panels.scad
TEXT_SIZE = 1.5  # the board's title on the silkscreen, as in kicad.board
IO_TEXT_SIZE = 1.0  # the pinouts and the I/O map on the silkscreen: the smallest text boards are commonly made with
IO_TEXT_THICKNESS = 0.15
SILK_CLEARANCE = 0.5  # silkscreen to pads and cutouts
LABEL_REACH = 5.0  # at most between a connector and its pinout, when they can't be placed together
GROWTH = 5.0  # board growth when the back parts don't fit
GRID = 1.27  # back parts' positions
CELL = 0.635  # occupancy grid
ORIGIN = (50.0, 40.0)  # where the faceplate's top-left corner lands on the KiCad page

# Footprints whose origin isn't their center: the offset from origin to center, in footprint coordinates
ANCHORS = {FOOTPRINTS['digit']: (3.81, 5.08), FOOTPRINTS['led']: (1.27, 0.0), FOOTPRINTS['pushbutton']: (3.25, 2.25)}


class NoRoom(ValueError):
    pass


@dataclass(frozen=True)
class Spot:
    """Where a footprint's origin goes, in faceplate coordinates, and on which side."""

    x: float
    y: float
    back: bool = False


@dataclass
class Layout:
    board: Box
    cuts: list[float]  # x of each faceplate cut, left to right
    screws: list[Point]
    leds: list[Point]
    circuit: PanelCircuit
    spots: dict[str, Spot]
    keepouts: dict[str, Box]  # each part's, front and back
    plate: Box  # the faceplate
    rails: list[Point]  # the screws into the rails, down each side of the faceplate
    pinouts: list[tuple[SilkBlock, Point, Box]] = field(default_factory=list)  # each block, its anchor and its area
    title: Point | None = None  # where the board's title goes, on the back
    mounts: list[Point] = field(
        default_factory=list
    )  # the holes of a board carried behind this one: not the faceplate's
    version: Point | None = None  # where the boards' version and commit go, on the back, beside the barcode

    def texts(self) -> list[Text]:
        """The board's silkscreen texts, on the back: its cables' pinouts, its title, and the boards' version and the
        commit they are built from, beside the barcode."""
        texts = [
            Text(
                '\n'.join(block.lines),
                *board_point(anchor, self.plate.max_y),
                back=True,
                size=IO_TEXT_SIZE,
                thickness=IO_TEXT_THICKNESS,
                block=True,
            )
            for block, anchor, _ in self.pinouts
        ]
        if self.title is not None:
            texts.append(Text(self.circuit.title, *board_point(self.title, self.plate.max_y), back=True))
        if self.version is not None:
            texts.append(Text(VERSION_TEXT, *board_point(self.version, self.plate.max_y), back=True))
        return texts

    def pieces(self) -> list[Box]:
        """The faceplate pieces, left to right, each a little larger than the plate on its outer sides."""
        edges = [self.plate.min_x - 1, *self.cuts, self.plate.max_x + 1]
        return [Box(left, self.plate.min_y - 1, right, self.plate.max_y + 1) for left, right in pairwise(edges)]

    def placements(self) -> dict[str, Placement]:
        """The parts' places on the KiCad board: y down, the faceplate's top-left corner at ORIGIN."""
        return {
            ref: Placement(*board_point((spot.x, spot.y), self.plate.max_y), spot.back)
            for ref, spot in self.spots.items()
        }

    def outline(self) -> tuple[float, float, float, float]:
        left, top = board_point((self.board.min_x, self.board.max_y), self.plate.max_y)
        right, bottom = board_point((self.board.max_x, self.board.min_y), self.plate.max_y)
        return left, top, right, bottom


def board_point(point: Point, height: float) -> Point:
    """A point of a panel `height` mm tall, on the KiCad board: the panel's top-left corner at ORIGIN."""
    return round(ORIGIN[0] + point[0], 4), round(ORIGIN[1] + height - point[1], 4)


def front_spot(part: Part) -> Spot:
    assert part.position, part.ref
    ax, ay = ANCHORS.get(part.footprint, (0.0, 0.0))
    return Spot(part.position[0] - ax, part.position[1] + ay)


def _place(box: Box, spot: Spot) -> Box:
    """A box of a footprint (y down) in faceplate coordinates: a back footprint is flipped top to bottom."""
    if spot.back:
        return box.shift(spot.x, spot.y)
    return Box(spot.x + box.min_x, spot.y - box.max_y, spot.x + box.max_x, spot.y - box.min_y)


def keepout(part: Part, spot: Spot, footprints: Footprints) -> Box:
    """The area a part takes, in faceplate coordinates."""
    return _place(footprints[part.footprint].keepout, spot)


def silk_keepouts(part: Part, spot: Spot, footprints: Footprints) -> list[Box]:
    """What silkscreen on the other side of the board must avoid: the part's pads and cutouts, or the screw's head."""
    footprint = footprints[part.footprint]
    if part.footprint == FOOTPRINTS['screw']:
        return [_place(footprint.keepout, spot)]
    return [_place(box, spot).grow(SILK_CLEARANCE) for box in footprint.through]


def front_span(parts: Sequence[Part], footprints: Footprints) -> Box | None:
    """The area the front parts take, with the board's edge margin."""
    boxes = [keepout(part, front_spot(part), footprints) for part in parts if part.position]
    if not boxes:
        return None
    span = boxes[0]
    for box in boxes[1:]:
        span = span.union(box)
    return span.grow(EDGE_MARGIN)


def board_area(plate: Box) -> Box:
    """Where a board fits behind a faceplate: clear of the rails, and inside its top and bottom edges."""
    return Box(
        plate.min_x + RAIL + RAIL_CLEARANCE,
        plate.min_y + PLATE_MARGIN,
        plate.max_x - RAIL - RAIL_CLEARANCE,
        plate.max_y - PLATE_MARGIN,
    )


def columns(spans: Sequence[Box | None], plate: Box) -> tuple[float, float]:
    """The x range every board spans: the union of the panels' needs, which must stay clear of the rails."""
    found = [span for span in spans if span]
    middle = plate.center[0]
    left = min((span.min_x for span in found), default=middle)
    right = max((span.max_x for span in found), default=middle)
    area = board_area(plate)
    if left < area.min_x or right > area.max_x:
        raise ValueError(f'the boards, from x = {left} to {right}, reach the rails: widen RAIL_STRIP')
    return left, right


def faceplate_cuts(plate: Box, keepouts: Sequence[Box]) -> list[float]:
    """Where to cut the faceplate so that each piece fits the bed: straight cuts that miss every hole and label."""
    bed_x, bed_y = PRINT_BED[0] - 2 * PRINT_MARGIN, PRINT_BED[1] - 2 * PRINT_MARGIN
    width, height = plate.max_x - plate.min_x, plate.max_y - plate.min_y
    if height > bed_y:
        raise ValueError(f'a {height:g} mm tall faceplate does not fit the {PRINT_BED[1]:g} mm bed')
    pieces = math.ceil(width / bed_x)
    boxes = [box.grow(CUT_CLEARANCE) for box in keepouts]
    cuts: list[float] = []
    for i in range(1, pieces):
        left = cuts[-1] if cuts else plate.min_x
        ideal = plate.min_x + width * i / pieces
        candidates = sorted(
            (x / 2 for x in range(math.floor(2 * left) + 1, math.ceil(2 * plate.max_x))), key=lambda x: abs(x - ideal)
        )
        for x in candidates:
            fits = x - left <= bed_x and plate.max_x - x <= bed_x * (pieces - i)
            if fits and not any(box.min_x < x < box.max_x for box in boxes):
                cuts.append(x)
                break
        else:
            raise ValueError(f'no straight cut between the holes and labels for piece {i} of the faceplate')
    return cuts


def _screws(
    board: Box,
    cuts: Sequence[float],
    plate: Box,
    faceplate: Sequence[Box],
    lines: Sequence[tuple[Point, Point]],
    parts: Sequence[Box],
) -> list[Point]:
    """Screws for each faceplate piece, near the corners of the board behind it, and along its long edges."""
    edges = [plate.min_x, *cuts, plate.max_x]
    head = SCREW_DIA / 2
    mounting = 3.45 + CLEARANCE  # the mounting hole footprint's courtyard
    screws: list[Point] = []
    for left, right in pairwise(edges):
        area = Box(
            max(left, board.min_x) + SCREW_INSET,
            board.min_y + SCREW_INSET,
            min(right, board.max_x) - SCREW_INSET,
            board.max_y - SCREW_INSET,
        )
        nx = max(2, math.ceil((area.max_x - area.min_x) / SCREW_PITCH) + 1)
        ny = max(2, math.ceil((area.max_y - area.min_y) / SCREW_PITCH) + 1)
        xs = [area.min_x + (area.max_x - area.min_x) * i / (nx - 1) for i in range(nx)]
        ys = [area.min_y + (area.max_y - area.min_y) * j / (ny - 1) for j in range(ny)]
        targets = [(x, y) for y in ys for x in xs if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])]
        found = 0
        for tx, ty in targets:
            near = Box.around(tx, ty, SCREW_SEARCH + 10)
            near_plate = [box for box in faceplate if box.overlaps(near)]
            board_parts = [box for box in parts if box.overlaps(near)]
            near_lines = [
                line for line in lines if Box.around(*line[0], 0).union(Box.around(*line[1], 0)).overlaps(near)
            ]
            steps = int(SCREW_SEARCH)
            candidates = sorted(
                (
                    (tx + dx, ty + dy)
                    for dx in range(-steps, steps + 1)
                    for dy in range(-steps, steps + 1)
                    if dx * dx + dy * dy <= steps * steps
                ),
                key=lambda p: (p[0] - tx) ** 2 + (p[1] - ty) ** 2,
            )
            for x, y in candidates:
                if not (area.min_x <= x <= area.max_x and area.min_y <= y <= area.max_y):
                    continue
                if any(math.hypot(x - sx, y - sy) < SCREW_PITCH / 4 for sx, sy in screws):
                    continue
                if any(box.overlaps(Box.around(x, y, head + CLEARANCE)) for box in near_plate):
                    continue
                if any(segment_distance(x, y, *line) < SCREW_CLEARANCE for line in near_lines):
                    continue
                if any(box.overlaps(Box.around(x, y, mounting)) for box in board_parts):
                    continue
                screws.append((x, y))
                found += 1
                break
        if found < 3:
            raise NoRoom(f'only {found} screws fit behind the faceplate piece from x = {left} to {right}')
    return screws


def _mounts(board: Box, span: Point, taken: Sequence[Box]) -> list[Point]:
    """The holes of a board carried behind this one, `span` apart across and down, clear of the `taken` boxes and at
    least SCREW_INSET from the board's edges: as close to its center as they fit. NoRoom if they don't."""
    half_x, half_y = span[0] / 2, span[1] / 2
    mounting = 3.45 + CLEARANCE  # the mounting hole footprint's courtyard
    center_x, center_y = board.center
    room_x = (board.max_x - board.min_x) / 2 - SCREW_INSET - half_x
    room_y = (board.max_y - board.min_y) / 2 - SCREW_INSET - half_y
    shifts = (
        sorted(
            (
                (dx, dy)
                for dx in range(-math.floor(room_x), math.floor(room_x) + 1)
                for dy in range(-math.floor(room_y), math.floor(room_y) + 1)
            ),
            key=lambda shift: shift[0] ** 2 + shift[1] ** 2,
        )
        if room_x >= 0 and room_y >= 0
        else []
    )
    for dx, dy in shifts:
        holes = [(center_x + dx + sx * half_x, center_y + dy + sy * half_y) for sy in (1, -1) for sx in (-1, 1)]
        if not any(box.overlaps(Box.around(x, y, mounting)) for x, y in holes for box in taken):
            return holes
    raise NoRoom(f'no room for the holes of the board carried behind, {span[0]} x {span[1]} mm apart')


def rail_screws(plate: Box, faceplate: Sequence[Box], lines: Sequence[tuple[Point, Point]]) -> list[Point]:
    """Screws into the rails, on their slots down each side of the faceplate: near its corners, and every RAIL_PITCH.

    Each one moves up or down, but not past the ends of its side, to miss the faceplate's holes, labels and lines.
    """
    head = SCREW_DIA / 2
    low, high = plate.min_y + RAIL_INSET, plate.max_y - RAIL_INSET
    count = math.ceil((high - low) / RAIL_PITCH) + 1
    steps = int(2 * SCREW_SEARCH)
    screws: list[Point] = []
    for x in (plate.min_x + RAIL / 2, plate.max_x - RAIL / 2):
        for i in range(count):
            target = low + (high - low) * i / (count - 1)
            candidates = sorted((target + step / 2 for step in range(-steps, steps + 1)), key=lambda y: abs(y - target))
            for y in candidates:
                if not low <= y <= high or any(sx == x and abs(sy - y) < RAIL_PITCH / 4 for sx, sy in screws):
                    continue
                if any(box.overlaps(Box.around(x, y, head + CLEARANCE)) for box in faceplate):
                    continue
                if any(segment_distance(x, y, *line) < SCREW_CLEARANCE for line in lines):
                    continue
                screws.append((x, y))
                break
            else:
                raise NoRoom(f'no room for a screw into the rail at x = {x:g}, near y = {target:g}')
    return screws


def _leds(board: Box, backlight: Backlight, obstacles: Sequence[Box], footprints: Footprints) -> list[Point]:
    """Backlight LEDs on a grid over the board, each moved to the nearest free spot of its cell."""
    led = Part('D', 'Device:LED', 'LED', FOOTPRINTS['led'], {}, position=(0, 0))
    led_box = keepout(led, front_spot(led), footprints).grow(CLEARANCE)
    inner = board.grow(-EDGE_MARGIN)
    nx = max(1, round((board.max_x - board.min_x) / backlight.pitch))
    ny = max(1, round((board.max_y - board.min_y) / backlight.pitch))
    cell_x, cell_y = (board.max_x - board.min_x) / nx, (board.max_y - board.min_y) / ny
    rows = []
    for j in range(ny):
        row = []
        for i in range(nx):
            cx, cy = board.min_x + (i + 0.5) * cell_x, board.min_y + (j + 0.5) * cell_y
            cell = Box.around(cx, cy, cell_x / 2, cell_y / 2)
            near = [box for box in obstacles if box.overlaps(cell.grow(5))]
            candidates = sorted(
                (
                    (cx + dx / 2, cy + dy / 2)
                    for dx in range(-int(cell_x), int(cell_x) + 1)
                    for dy in range(-int(cell_y), int(cell_y) + 1)
                ),
                key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2,
            )
            for x, y in candidates:
                box = led_box.shift(x, y)
                if inner.contains(box) and not any(box.overlaps(other) for other in near):
                    row.append((x, y))
                    break
        # Snake through the rows, so that each string's LEDs are neighbours
        rows.append(row if j % 2 == 0 else row[::-1])
    leds = [led for row in rows for led in row]
    return leds[: len(leds) - len(leds) % backlight.leds_per_string]


class _Occupancy:
    """The board's static obstacles on a fine grid, with a summed-area table for quick area checks."""

    def __init__(self, area: Box, obstacles: Sequence[Box]):
        self.area = area
        self.nx = int((area.max_x - area.min_x) / CELL) + 1
        self.ny = int((area.max_y - area.min_y) / CELL) + 1
        blocked = [[0] * self.nx for _ in range(self.ny)]
        for box in obstacles:
            i0, i1, j0, j1 = self._cells(box)
            for j in range(max(0, j0), min(self.ny, j1)):
                row = blocked[j]
                for i in range(max(0, i0), min(self.nx, i1)):
                    row[i] = 1
        self.sums = [[0] * (self.nx + 1) for _ in range(self.ny + 1)]
        for j in range(self.ny):
            total = 0
            for i in range(self.nx):
                total += blocked[j][i]
                self.sums[j + 1][i + 1] = self.sums[j][i + 1] + total

    def _cells(self, box: Box) -> tuple[int, int, int, int]:
        return (
            math.floor((box.min_x - self.area.min_x) / CELL),
            math.ceil((box.max_x - self.area.min_x) / CELL),
            math.floor((box.min_y - self.area.min_y) / CELL),
            math.ceil((box.max_y - self.area.min_y) / CELL),
        )

    def free(self, box: Box) -> bool:
        if not self.area.contains(box):
            return False
        i0, i1, j0, j1 = self._cells(box)
        i0, j0, i1, j1 = max(0, i0), max(0, j0), min(self.nx, i1), min(self.ny, j1)
        s = self.sums
        return s[j1][i1] - s[j0][i1] - s[j1][i0] + s[j0][i0] == 0


class BackSide:
    """The back of the board, filling up: free spots for parts and text.

    Parts stay clear of the front parts' keepouts: through-hole pins come out on
    both sides. Text only stays clear of what comes through: pads, cutouts and
    screw heads.
    """

    def __init__(self, board: Box, front: Sequence[Box], through: Sequence[Box]):
        self.area = board.grow(-EDGE_MARGIN)
        self.occupancy = _Occupancy(self.area, [box.grow(CLEARANCE) for box in front])
        self.silk = _Occupancy(self.area, through)
        self.placed: list[Box] = []

    def find(self, box: Box, target: Point, text: bool = False, label: Box | None = None) -> Point | None:
        """The grid point closest to `target` where `box` (relative to the point) fits, and take it.

        A `label` goes with it, also relative to the point: text, beside it.
        """
        occupancy = self.silk if text else self.occupancy
        whole = box.union(label) if label else box
        cx, cy = box.center
        lo_x, hi_x = self.area.min_x - whole.min_x, self.area.max_x - whole.max_x
        lo_y, hi_y = self.area.min_y - whole.min_y, self.area.max_y - whole.max_y
        candidates = sorted(
            (
                (round(i * GRID, 4), round(j * GRID, 4))
                for i in range(math.ceil(lo_x / GRID), math.floor(hi_x / GRID) + 1)
                for j in range(math.ceil(lo_y / GRID), math.floor(hi_y / GRID) + 1)
            ),
            key=lambda p: ((p[0] + cx - target[0]) ** 2 + (p[1] + cy - target[1]) ** 2, p),
        )
        for x, y in candidates:
            placed = box.shift(x, y)
            grown = placed.grow(CLEARANCE)
            if not occupancy.free(placed) or any(grown.overlaps(other) for other in self.placed):
                continue
            if label:
                text_box = label.shift(x, y)
                if not self.silk.free(text_box) or any(text_box.grow(CLEARANCE).overlaps(o) for o in self.placed):
                    continue
                self.placed.append(text_box)
            self.placed.append(placed)
            return x, y
        return None


def _place_supports(circuit: PanelCircuit, board: Box, footprints: Footprints) -> dict[str, tuple[Part, Spot, Box]]:
    """The parts supporting a front part, such as a switch's pull-ups, on the back, each as close to it as it fits.

    They go first, before the backlight, whose LEDs then take the room they leave: `circuit` has no LEDs yet.
    """
    spots = {part.ref: front_spot(part) for part in circuit.parts if part.position}
    boxes = {ref: keepout(part, spots[ref], footprints) for part in circuit.parts if (ref := part.ref) in spots}
    back = BackSide(board, list(boxes.values()), [])
    placed: dict[str, tuple[Part, Spot, Box]] = {}
    for part in circuit.parts:
        if part.footprint and part.ref not in spots and part.near in spots:
            box = footprints[part.footprint].keepout
            spot = back.find(box, boxes[part.near].center)
            if spot is None:
                raise NoRoom(f'no room for {part.ref} ({part.footprint}) next to {part.near} on the back of the board')
            placed[part.ref] = (part, Spot(*spot, back=True), box.shift(*spot))
    return placed


def _place_back(
    circuit: PanelCircuit,
    back: BackSide,
    spots: dict[str, Spot],
    boxes: dict[str, Box],
    footprints: Footprints,
    pinouts: dict[str, SilkBlock],
    strict: bool = True,
) -> list[tuple[SilkBlock, Point, Box]]:
    """Place the back parts, each where it fits closest to the parts it shares signals with.

    A connector in `pinouts` is placed with its pinout beside it, on its left as seen from the front: on its right
    as read from the back. If they don't fit together, NoRoom, or the connector goes alone if not `strict`. The
    pinouts, as placed: each block, its anchor and its area.
    """
    parts = [part for part in circuit.parts if part.footprint and not part.ref.startswith('#')]
    by_net: dict[str, list[str]] = {}
    for part in parts:
        for net in part.nets.values():
            by_net.setdefault(net, []).append(part.ref)
    labels = []
    for part in parts:
        if part.ref in spots or part.footprint == FOOTPRINTS['barcode']:
            continue
        if part.near:
            target = boxes[part.near].center
        else:
            others = {ref for net in part.nets.values() if net not in POWER_NETS for ref in by_net[net]}
            centers = [boxes[ref].center for ref in sorted(others) if ref in boxes]
            target = (
                (sum(c[0] for c in centers) / len(centers), sum(c[1] for c in centers) / len(centers))
                if centers
                else back.area.center
            )
        box = footprints[part.footprint].keepout
        block = pinouts.get(part.ref)
        text = None
        if block:
            # Read on the back, a block grows from its anchor to the left of the board's front, and down
            width, height = text_extent(block.lines, IO_TEXT_SIZE)
            anchor = (box.min_x - CLEARANCE, box.max_y)
            text = Box(anchor[0] - width, anchor[1] - height, *anchor).grow(0.5)
        spot = back.find(box, target, label=text)
        if spot is None and text and not strict:
            block = text = None
            spot = back.find(box, target)
        if spot is None:
            raise NoRoom(f'no room for {part.ref} ({part.footprint}) on the back of the board')
        spots[part.ref] = Spot(*spot, back=True)
        boxes[part.ref] = box.shift(*spot)
        if block and text:
            labels.append((block, (anchor[0] + spot[0], anchor[1] + spot[1]), text.shift(*spot)))
    return labels


def _place_barcode(
    circuit: PanelCircuit,
    back: BackSide,
    spots: dict[str, Spot],
    boxes: dict[str, Box],
    footprints: Footprints,
    target: Point,
) -> Point | None:
    """The square where JLCPCB prints its 2D barcode, on the back as close to `target` as it fits, clear of the
    parts on both sides, as a back part, with the boards' version and commit beside it: where they go."""
    for part in circuit.parts:
        if part.footprint == FOOTPRINTS['barcode']:
            box = footprints[part.footprint].keepout
            text = version_beside(box)
            spot = back.find(box, target, label=text)
            if spot is None:
                raise NoRoom(f'no room for {part.ref}, the barcode, on the back of the board')
            spots[part.ref] = Spot(*spot, back=True)
            boxes[part.ref] = box.shift(*spot)
            return text.shift(*spot).center
    return None


def version_beside(barcode: Box) -> Box:
    """Where the boards' version and commit go, relative to the barcode's square, `barcode` its keepout: after it
    as read on the back, mirrored, so toward the front's left."""
    width = VERSION_LENGTH * TEXT_SIZE
    right = barcode.min_x - CLEARANCE
    return Box(right - width, -TEXT_SIZE * 0.8, right, TEXT_SIZE * 0.8)


def _label_beside(
    blocks: dict[str, SilkBlock], back: BackSide, boxes: dict[str, Box]
) -> list[tuple[SilkBlock, Point, Box]]:
    """With the parts placed, each connector's pinout at the free spot closest to it, if that's within LABEL_REACH:
    for those that didn't fit with their connector."""
    labels = []
    for ref, block in blocks.items():
        box = boxes[ref]
        width, height = text_extent(block.lines, IO_TEXT_SIZE)
        # Read on the back, a block grows from its anchor to the left of the board's front, and down
        text = Box(-width, -height, 0, 0).grow(0.5)
        anchor = back.find(text, box.center, text=True)
        if anchor is None:
            continue
        area = text.shift(*anchor)
        if area.grow(LABEL_REACH).overlaps(box):
            labels.append((block, anchor, area))
        else:
            back.placed.remove(area)
    return labels


def lay_out(
    plate: Box,
    components: Sequence[Component],
    board_columns: tuple[float, float],
    build: Callable[[Sequence[Point], Sequence[Point]], PanelCircuit],
    backlight: Backlight | None,
    footprints: Footprints | None = None,
    carried: Point | None = None,
) -> Layout:
    """Lay out a panel: cut its faceplate and screw it to the rails, then size its board, put in the screws, the
    holes of the board it carries if any (`carried` apart, across and down), the backlight and the back parts.

    `build(leds, holes)` makes the panel's circuit with those backlight LEDs and mounting holes.
    """
    footprints = footprints or Footprints()
    faceplate = [box for component in components for box in component.keepouts()]
    lines = [line for component in components for line in component.segments()]
    cuts = faceplate_cuts(plate, faceplate)
    rails = rail_screws(plate, faceplate, lines)
    front = [part for part in build((), ()).parts if part.position]
    front_boxes = [keepout(part, front_spot(part), footprints) for part in front]
    area = board_area(plate)
    span = front_span(front, footprints) or Box.around(*plate.center, 0)

    def attempt(board: Box, pinouts: str) -> Layout:
        """The layout on `board`, with the cables' pinouts beside their connectors on its back: 'all', or NoRoom;
        those that 'fit' with their connector, the others close to it once the parts are placed; all of them close to
        their connector 'after' the parts; or 'none'. NoRoom if a part doesn't fit."""
        screws = _screws(board, cuts, plate, faceplate, lines, front_boxes)
        screw_boxes = [Box.around(x, y, 3.45) for x, y in screws]
        mounts = _mounts(board, carried, front_boxes + screw_boxes) if carried else []
        holes = [*screws, *mounts]
        screw_boxes += [Box.around(x, y, 3.45) for x, y in mounts]
        supports = _place_supports(build((), holes), board, footprints)
        support_boxes = [box for _, _, box in supports.values()]
        leds = _leds(board, backlight, front_boxes + screw_boxes + support_boxes, footprints) if backlight else []
        circuit = build(leds, holes)
        spots = {part.ref: front_spot(part) for part in circuit.parts if part.position}
        boxes = {ref: keepout(part, spots[ref], footprints) for part in circuit.parts if (ref := part.ref) in spots}
        through = [
            box
            for part in circuit.parts
            if part.ref in spots
            for box in silk_keepouts(part, spots[part.ref], footprints)
        ]
        back = BackSide(board, list(boxes.values()), through)
        # The supports, as placed before the backlight: the same parts, their references unchanged by its LEDs
        parts = {part.ref: part for part in circuit.parts}
        for ref, (support, spot, box) in supports.items():
            assert (parts[ref].near, parts[ref].nets) == (support.near, support.nets), ref
            spots[ref], boxes[ref] = spot, box
            back.placed.append(box)
        blocks = {block.near: block for block in cable_blocks(circuit)} if pinouts != 'none' else {}
        together = blocks if pinouts in ('all', 'fit') else {}
        labels = _place_back(circuit, back, spots, boxes, footprints, together, strict=pinouts == 'all')
        if pinouts in ('fit', 'after'):
            placed = {block.near for block, _, _ in labels}
            labels += _label_beside({ref: block for ref, block in blocks.items() if ref not in placed}, back, boxes)
        # The title, bottom left on the back, as KiCad prints the back mirrored, and beside it the square where
        # JLCPCB prints its barcode, with the boards' version and commit
        half_width = len(circuit.title) * TEXT_SIZE * 0.5
        corner = (board.max_x, board.min_y)
        title = back.find(Box.around(0, 0, half_width, TEXT_SIZE * 0.8), corner, text=True)
        version = _place_barcode(circuit, back, spots, boxes, footprints, title or corner)
        return Layout(board, cuts, screws, leds, circuit, spots, boxes, plate, rails, labels, title, mounts, version)

    def grow(bottom: float, top: float, pinouts: str) -> tuple[Layout, float, float]:
        """The layout on the smallest board from `bottom` to `top` that fits, grown GROWTH at a time toward the
        faceplate's edge with the most room left: NoRoom if it doesn't fit on a board as tall as the faceplate."""
        while True:
            try:
                return attempt(Box(board_columns[0], bottom, board_columns[1], top), pinouts), bottom, top
            except NoRoom as error:
                room_bottom, room_top = bottom - area.min_y, area.max_y - top
                if room_bottom <= 0 and room_top <= 0:
                    raise NoRoom(f'{error}, and the board is as tall as the faceplate') from error
                if room_top >= room_bottom:
                    top = min(top + GROWTH, area.max_y)
                else:
                    bottom = max(bottom - GROWTH, area.min_y)

    # The smallest board the parts fit on, then grown for the pinouts. If they don't all fit even on a board as tall
    # as the faceplate, the smallest board takes those that fit: io-map.md has them all. A pinout placed with its
    # connector can take the room a later part needs: then the parts go first.
    bare, bottom, top = grow(max(area.min_y, span.min_y), min(area.max_y, span.max_y), 'none')
    try:
        return grow(bottom, top, 'all')[0]
    except NoRoom:
        pass
    try:
        return attempt(bare.board, 'fit')
    except NoRoom:
        return attempt(bare.board, 'after')
