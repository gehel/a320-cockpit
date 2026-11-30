"""Plane geometry shared by the faceplate and board layouts."""

from __future__ import annotations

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

    @property
    def center(self) -> Point:
        return (self.min_x + self.max_x) / 2, (self.min_y + self.max_y) / 2
