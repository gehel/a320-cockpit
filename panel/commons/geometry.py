"""Plane geometry shared by the faceplate and board layouts."""

from __future__ import annotations

import math
from dataclasses import dataclass

Point = tuple[float, float]


@dataclass(frozen=True)
class Box:
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @staticmethod
    def around(x: float, y: float, half_width: float, half_height: float | None = None) -> Box:
        half_height = half_width if half_height is None else half_height
        return Box(x - half_width, y - half_height, x + half_width, y + half_height)

    def union(self, other: Box) -> Box:
        return Box(
            min(self.min_x, other.min_x),
            min(self.min_y, other.min_y),
            max(self.max_x, other.max_x),
            max(self.max_y, other.max_y),
        )

    def grow(self, margin: float) -> Box:
        return Box(self.min_x - margin, self.min_y - margin, self.max_x + margin, self.max_y + margin)

    def shift(self, dx: float, dy: float) -> Box:
        return Box(self.min_x + dx, self.min_y + dy, self.max_x + dx, self.max_y + dy)

    def overlaps(self, other: Box) -> bool:
        return (
            self.min_x < other.max_x
            and other.min_x < self.max_x
            and self.min_y < other.max_y
            and other.min_y < self.max_y
        )

    def contains(self, other: Box) -> bool:
        return (
            self.min_x <= other.min_x
            and self.min_y <= other.min_y
            and other.max_x <= self.max_x
            and other.max_y <= self.max_y
        )

    def distance(self, x: float, y: float) -> float:
        """Distance from a point to the box, 0 inside."""
        dx = max(self.min_x - x, 0, x - self.max_x)
        dy = max(self.min_y - y, 0, y - self.max_y)
        return math.hypot(dx, dy)

    @property
    def center(self) -> Point:
        return (self.min_x + self.max_x) / 2, (self.min_y + self.max_y) / 2


def segment_distance(x: float, y: float, start: Point, end: Point) -> float:
    """Distance from a point to a segment."""
    (x1, y1), (x2, y2) = start, end
    dx, dy = x2 - x1, y2 - y1
    length = dx * dx + dy * dy
    t = 0.0 if length == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
