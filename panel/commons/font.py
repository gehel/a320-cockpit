"""Arial's advance widths, which Liberation Sans and Helvetica share, to measure text without the font.

OpenSCAD writes the faceplates' text in Liberation Sans Bold, and the legend sheet takes Arial: both measure their
text with these.
"""


def _widths(table: str) -> dict[str, float]:
    return {chr(32 + i): int(width) / 1000 for i, width in enumerate(table.split())}


# Arial's advance widths, in its font size, of the printable ASCII characters from the space on
_REGULAR = _widths(
    '278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 '
    '556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 '
    '722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 '
    '500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584'
)
_BOLD = _widths(
    '278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 '
    '556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 '
    '722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 '
    '556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584'
)
_OTHER = {'—': 1.0}  # and anything else as wide as an M


def text_width(text: str, size: float, bold: bool = False) -> float:
    widths = _BOLD if bold else _REGULAR
    return size * sum(widths.get(char, _OTHER.get(char, 0.833)) for char in text)
