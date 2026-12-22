"""The Korrys' legends, on one A4 sheet to print on transparency film, or on 10 cm square sheets of it: `make legends`
writes them into build/legends/.

A Korry's button takes its legend in a recess on its face (parts/korry-switch/korry.scad): a square of film,
black but for its upper and lower legends, which stay clear over the button's two windows. As the A320's
(panel/overhead/screenshots/msfs-elec-lights.png), a pushbutton's lower legend is in a box, which shows how the button
stands (OFF, ON…); a light's legends aren't. Only the letters and boxes light up, in the colour of the LED
behind them; unlit, they show as dark as the button. The squares abut in one block, with cut marks around it
on every line between them, so that each cut runs across the whole block. The Korrys with the same legends,
boxed the same, take the same square, side by side in the block: the notes under it say which switches take
each.

The FIRE pushbuttons' pieces, as wide as their buttons, are the other way round: clear, FIRE and PUSH black on
them, as the A320's, which glows red all over, its legends dark (msfs-overhead-lights.png). They take a column of
their own, beside the notes.

The 10 cm sheets, for film cut in 10 cm squares, take the same pieces, as many sheets as they need: the squares, then
the FIRE pushbuttons' pieces, each sheet its blocks one under the other, with its number, a scale bar and a line on
what to do with it. They leave the notes out: the A4 sheet, printed on paper, says which switch takes each square.

Each sheet also comes mirrored, to print on the film's back face: glued printed side down, against the button, its
ink is out of reach, and its legends read right through the film. A mirrored sheet is the other one, seen from
behind, its title and its instructions saying so; the A4 one's are a line longer, which moves its blocks down.

SVG in mm, at the paper's size. The text takes Arial's metrics, which Liberation Sans and Helvetica share, to fit
the legends in their windows and wrap the notes.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from html import escape

from panel.commons import PANELS_SCAD, FirePushButton, KorrySwitch
from panel.commons.font import text_width
from panel.commons.kicad.models import KORRY_SCAD, scad_settings
from panel.commons.overview import Stack
from panel.commons.panel import Panel

PAGE = (210.0, 297.0)  # A4, portrait
MARGIN = 12.0
FONT = 'Liberation Sans, Arial, Helvetica, sans-serif'
CAP_HEIGHT = 0.716  # Arial's capitals, in its font size
TITLE = "A320 cockpit: the Korrys' legends"
# The 10 cm sheets: their size, the room their printer leaves around them, and their shorter cut marks
SMALL_PAGE = (100.0, 100.0)
SMALL_MARGIN = 5.0
SMALL_MARK = 3.5
SMALL_SCALE_BAR = 20.0
SMALL_TITLE = 2.5  # the title's font size
SMALL_NOTE = 1.8  # the instructions', short enough for five rows of squares under them
SMALL_INSTRUCTIONS = (
    'Print at its actual size (100 %, not fit to the page), on transparency film, as black as it prints, and cut along'
    ' the marks. The A4 legend sheet says how, and which switch takes each square.'
)
# On a mirrored sheet: in its title, and in front of its instructions
MIRRORED = 'mirrored'
MIRRORED_INSTRUCTIONS = (
    "Mirrored, to print on the film's back face: glue each square printed side down, and its legends read right"
    ' through the film.'
)

_SCAD = scad_settings(PANELS_SCAD, KORRY_SCAD)
# The button's face, through the faceplate's hole; the square that fits its recess, inside the rim; and the two
# windows under it, either side of the divider, as korry.scad makes them
BUTTON = (
    _SCAD['korry_width'] + _SCAD['tolerance'] - 2 * _SCAD['button_clearance'],
    _SCAD['korry_heigth'] + _SCAD['tolerance'] - 2 * _SCAD['button_clearance'],
)
RECESS = (BUTTON[0] - 2 * _SCAD['legend_rim'], BUTTON[1] - 2 * _SCAD['legend_rim'])
PIECE = (RECESS[0] - _SCAD['legend_fit'], RECESS[1] - _SCAD['legend_fit'])
WINDOW = (BUTTON[0] - 2 * _SCAD['button_wall'], BUTTON[1] / 2 - _SCAD['button_wall'] - _SCAD['button_divider'] / 2)
WINDOW_OFFSET = _SCAD['button_divider'] / 2 + WINDOW[1] / 2  # each window's center, above and below the square's
# The FIRE pushbutton's button and the piece in its recess, as korry.scad makes them with control="fire"; its legends,
# as the A320's: FIRE large above the middle, PUSH small below, their capitals' heights and their centers' heights
FIRE_BUTTON = (
    _SCAD['fire_width'] + _SCAD['tolerance'] - 2 * _SCAD['button_clearance'],
    _SCAD['fire_height'] + _SCAD['tolerance'] - 2 * _SCAD['button_clearance'],
)
FIRE_PIECE = (
    FIRE_BUTTON[0] - 2 * _SCAD['legend_rim'] - _SCAD['legend_fit'],
    FIRE_BUTTON[1] - 2 * _SCAD['legend_rim'] - _SCAD['legend_fit'],
)
FIRE_LEGENDS = (('FIRE', 5.9, 3.4), ('PUSH', 2.5, -4.6))

LEGEND_SIZE = 3.2  # a legend's font size, unless it is too long for its window
LEGEND_MARGIN = 0.6  # each side of a legend, in its window
# The box around a boxed legend, centered in its window, as large for every legend as the A320's: its line's middle,
# the line's width, and the room between the line and the legend, which shrinks to fit it
BOX = (10.5, 4.0)
BOX_LINE = 0.4
BOX_MARGIN = 0.6
MARK = 5.0  # the cut marks' length
MARK_GAP = 1.5  # between the block and its cut marks
SCALE_BAR = 50.0
TEXT = 2.5  # the instructions' font size
NOTE = 2.2  # the notes'
NAME_PAD = 0.35  # between a boxed legend and its box, in the notes
LINE = 1.3  # line height, in font sizes


@dataclass(frozen=True)
class Legend:
    """A square of film: its upper and lower legends (None leaves a half black), the switches that take it, and
    which legends are boxed; or a FIRE pushbutton's piece."""

    texts: tuple[str | None, str | None]
    switches: tuple[tuple[str, str], ...]  # (panel, switch), the panel as its folder in the kit
    boxed: tuple[bool, bool] = (False, False)
    fire: bool = False

    @property
    def name(self) -> str:
        return 'blank' if self.texts == (None, None) else ' / '.join(text or '—' for text in self.texts)


def legends(stacks: Iterable[Stack]) -> list[Legend]:
    """Each square the built panels' Korrys take, the most taken first, the blank ones last, then the FIRE
    pushbuttons' pieces."""
    switches: dict[tuple[tuple[str | None, str | None], tuple[bool, bool]], list[tuple[str, str]]] = {}
    fires: list[tuple[str, str]] = []
    for stack in stacks:
        for section in stack.sections:
            for panel in section.panels:
                if not isinstance(panel, Panel):
                    continue
                name = panel.directory.name.replace('_', '-')
                for component in panel.components:
                    if isinstance(component, KorrySwitch):
                        key = (component.legends, component.boxed)
                        switches.setdefault(key, []).append((name, component.id))
                    elif isinstance(component, FirePushButton):
                        fires.append((name, component.id))
    found = [Legend(texts, tuple(taken), boxed) for (texts, boxed), taken in switches.items()]
    found.sort(key=lambda legend: (legend.texts == (None, None), -len(legend.switches)))
    return found + ([Legend(FirePushButton.legends, tuple(fires), fire=True)] if fires else [])


def legend_size(text: str, boxed: bool = False) -> float:
    """A legend's font size: LEGEND_SIZE, or as large as its window, or its box, takes it."""
    room = BOX[0] - BOX_LINE - 2 * BOX_MARGIN if boxed else WINDOW[0] - 2 * LEGEND_MARGIN
    return min(LEGEND_SIZE, room / text_width(text, 1, bold=True))


def _n(value: float) -> str:
    return f'{round(value, 3):g}'


def _text(x: float, y: float, content: str, size: float, extra: str = '') -> str:
    return f'<text x="{_n(x)}" y="{_n(y)}" font-size="{_n(size)}"{extra}>{content}</text>'


def _box(x: float, y: float, width: float, height: float, line: float, colour: str) -> str:
    """A rectangle's outline, its top-left corner at (x, y), the line's middle on its sides."""
    return (
        f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(width)}" height="{_n(height)}" fill="none" stroke="{colour}"'
        f' stroke-width="{_n(line)}"/>'
    )


def _line(x1: float, y1: float, x2: float, y2: float, width: float = 0.2, colour: str = 'black') -> str:
    return (
        f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" stroke="{colour}" stroke-width="{_n(width)}"/>'
    )


# A run of text, bold or not; a word, made of runs, that a line never breaks
Run = tuple[str, bool]
Word = list[Run]


def _wrap(words: list[Word], size: float, width: float) -> list[list[Word]]:
    space = text_width(' ', size)
    lines: list[list[Word]] = [[]]
    used = 0.0
    for word in words:
        needed = sum(text_width(text, size, bold) for text, bold in word)
        if lines[-1] and used + space + needed > width:
            lines.append([])
            used = 0.0
        used += (space if lines[-1] else 0.0) + needed
        lines[-1].append(word)
    return lines


def _runs(line: list[Word]) -> str:
    """A line's words, spaced, its bold runs in tspans."""
    runs: list[Run] = []
    for index, word in enumerate(line):
        for position, (text, bold) in enumerate(word):
            text = (' ' if index and not position else '') + text
            if runs and runs[-1][1] == bold:
                runs[-1] = (runs[-1][0] + text, bold)
            else:
                runs.append((text, bold))
    return ''.join(f'<tspan font-weight="bold">{escape(text)}</tspan>' if bold else escape(text) for text, bold in runs)


def _paragraph(text: str, x: float, y: float, size: float, width: float) -> tuple[list[str], float]:
    """A paragraph wrapped to `width`, its first baseline at `y`: its elements, and the next baseline."""
    lines = _wrap([[(word, False)] for word in text.split()], size, width)
    elements = [_text(x, y + index * size * LINE, _runs(line), size) for index, line in enumerate(lines)]
    return elements, y + len(lines) * size * LINE


def _piece(legend: Legend, x: float, y: float) -> list[str]:
    """A square, its top-left corner at (x, y): black, its legends clear, each centered in its window, and their
    boxes."""
    out = [f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(PIECE[0])}" height="{_n(PIECE[1])}" fill="black"/>']
    middle = (x + PIECE[0] / 2, y + PIECE[1] / 2)
    for text, boxed, side in zip(legend.texts, legend.boxed, (-1, 1), strict=True):
        if text:
            size = legend_size(text, boxed)
            center = middle[1] + side * WINDOW_OFFSET
            out.append(
                _text(
                    middle[0],
                    center + size * CAP_HEIGHT / 2,
                    escape(text),
                    size,
                    ' font-weight="bold" text-anchor="middle" fill="white"',
                )
            )
            if boxed:
                out.append(_box(middle[0] - BOX[0] / 2, center - BOX[1] / 2, *BOX, BOX_LINE, 'white'))
    return out


def _fire_piece(legend: Legend, x: float, y: float) -> list[str]:
    """A FIRE pushbutton's piece, its top-left corner at (x, y): clear, FIRE and PUSH black on it."""
    middle = (x + FIRE_PIECE[0] / 2, y + FIRE_PIECE[1] / 2)
    return [
        _text(
            middle[0],
            middle[1] - height + cap / 2,
            escape(text),
            cap / CAP_HEIGHT,
            ' font-weight="bold" text-anchor="middle" fill="black"',
        )
        for text, cap, height in FIRE_LEGENDS
    ]


def _pieces(legends: list[Legend], fire: bool) -> list[Legend]:
    """Each square, as many times as switches take it, the same ones side by side; or each FIRE pushbutton's
    piece."""
    return [legend for legend in legends if legend.fire == fire for _ in legend.switches]


def _block(pieces: list[Legend], left: float, top: float, columns: int, mark: float = MARK) -> tuple[list[str], float]:
    """Squares, or FIRE pushbuttons' pieces, `columns` to a row in a block, its cut marks around it.

    Between the squares, a thin clear line: on its square's edge, over the button's rim, where nothing shows
    through; between the FIRE pushbuttons' pieces, clear, a black one. `left` is the block's left edge, `top` the
    top of the cut marks. Returns the elements, and the bottom of the cut marks below the block.
    """
    if not pieces:
        return [], top
    fire = pieces[0].fire
    size, draw, line = (FIRE_PIECE, _fire_piece, 'black') if fire else (PIECE, _piece, 'white')
    reach = MARK_GAP + mark
    rows = math.ceil(len(pieces) / columns)
    top += reach
    right, bottom = left + columns * size[0], top + rows * size[1]
    out: list[str] = []
    for index, legend in enumerate(pieces):
        out += draw(legend, left + index % columns * size[0], top + index // columns * size[1])
    xs = [left + column * size[0] for column in range(columns + 1)]
    ys = [top + row * size[1] for row in range(rows + 1)]
    out += [_line(x, top, x, bottom, 0.15, line) for x in xs[1:-1]]
    out += [_line(left, y, right, y, 0.15, line) for y in ys[1:-1]]
    for x in xs:
        out += [_line(x, top - reach, x, top - MARK_GAP), _line(x, bottom + MARK_GAP, x, bottom + reach)]
    for y in ys:
        out += [_line(left - reach, y, left - MARK_GAP, y), _line(right + MARK_GAP, y, right + reach, y)]
    return out, bottom + reach


def _slot(text: str | None, boxed: bool) -> float:
    """The width a legend takes in the notes: its own, and its box's."""
    return text_width(text or '—', NOTE, bold=True) + (2 * NAME_PAD if text and boxed else 0)


def _name(legend: Legend, x: float, y: float, upper: float) -> tuple[list[str], float]:
    """A square's name, in the notes, bold: its legends either side of a slash `upper` mm right of x, each boxed one
    centered in its box as on the film. Each part is anchored on its own, so that the font's kerning moves none of
    them. Its elements, and its width."""
    bold = ' font-weight="bold"'
    if legend.texts == (None, None):
        return [_text(x, y, legend.name, NOTE, bold)], text_width(legend.name, NOTE, bold=True)
    space, slash = text_width(' ', NOTE, bold=True), text_width('/', NOTE, bold=True)
    height = NOTE * CAP_HEIGHT
    out = [_text(x + upper + space, y, '/', NOTE, bold)]
    # Each legend's edge by the slash, and which way it goes from there
    edges = ((x + upper, -1), (x + upper + 2 * space + slash, 1))
    for text, boxed, (edge, side) in zip(legend.texts, legend.boxed, edges, strict=True):
        width = _slot(text, boxed)
        if text and boxed:
            left = edge if side > 0 else edge - width
            out.append(_box(left, y - height - NAME_PAD, width, height + 2 * NAME_PAD, 0.15, 'black'))
            out.append(_text(left + width / 2, y, escape(text), NOTE, f'{bold} text-anchor="middle"'))
        else:
            anchor = ' text-anchor="end"' if side < 0 else ''
            out.append(_text(edge, y, escape(text or '—'), NOTE, bold + anchor))
    return out, edges[1][0] + _slot(legend.texts[1], legend.boxed[1]) - x


def _notes(legends: list[Legend], y: float, width: float) -> tuple[list[str], float]:
    """Each square, how many, and the switches that take it by panel, `width` wide: the elements, and the next
    baseline."""
    upper = max(_slot(legend.texts[0], legend.boxed[0]) for legend in legends)
    name = max(_name(legend, 0, 0, upper)[1] for legend in legends) + 2
    count = text_width('00', NOTE) + 2
    out: list[str] = []
    for legend in legends:
        panels: dict[str, list[str]] = {}
        for panel, switch in legend.switches:
            panels.setdefault(panel, []).append(switch)
        words: list[Word] = []
        for index, (panel, switches) in enumerate(panels.items()):
            end = ';' if index < len(panels) - 1 else ''
            for position, switch in enumerate(switches):
                text = switch + (',' if position < len(switches) - 1 else end)
                words.append([(f'{panel}:', True), (f' {text}', False)] if not position else [(text, False)])
        lines = _wrap(words, NOTE, width - name - count)
        out += [
            *_name(legend, MARGIN, y, upper)[0],
            _text(MARGIN + name + count - 2, y, str(len(legend.switches)), NOTE, ' text-anchor="end"'),
        ]
        out += [
            _text(MARGIN + name + count, y + index * NOTE * LINE, _runs(line), NOTE) for index, line in enumerate(lines)
        ]
        y += len(lines) * NOTE * LINE + 0.6
    return out, y


def _scale_bar(right: float, y: float, length: float) -> list[str]:
    """A bar `length` mm long, its right end at (right, y), and its length under it."""
    left = right - length
    return [
        _line(left, y, right, y, 0.3),
        _line(left, y - 1, left, y + 1, 0.3),
        _line(right, y - 1, right, y + 1, 0.3),
        _text(left + length / 2, y + 3.5, f'{length:g} mm', NOTE, ' text-anchor="middle"'),
    ]


def _svg(page: tuple[float, float], title: str, elements: list[str], mirrored: bool = False) -> str:
    """The sheet's SVG, its elements mirrored across it, left for right, if `mirrored`."""
    if mirrored:
        elements = [f'<g transform="matrix(-1 0 0 1 {_n(page[0])} 0)">', *elements, '</g>']
    return (
        '\n'.join(
            [
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(page[0])}mm" height="{_n(page[1])}mm"'
                f' viewBox="0 0 {_n(page[0])} {_n(page[1])}" font-family="{FONT}">',
                f'<title>{escape(title)}</title>',
                *elements,
                '</svg>',
            ]
        )
        + '\n'
    )


def sheet(legends: list[Legend], mirrored: bool = False) -> str:
    """The sheet: what to do with it, the block of squares, and which switches take each square; mirrored, to
    print on the film's back face."""
    width = PAGE[0] - 2 * MARGIN
    reach = MARK_GAP + MARK
    korrys = sum(len(legend.switches) for legend in legends if not legend.fire)
    fires = sum(len(legend.switches) for legend in legends if legend.fire)
    title = f'{TITLE}, {MIRRORED}' if mirrored else TITLE
    out = [_text(MARGIN, MARGIN + 4, escape(title), 5, ' font-weight="bold"')]
    out += _scale_bar(PAGE[0] - MARGIN, MARGIN + 1.5, SCALE_BAR)
    y = MARGIN + 11
    fit = _SCAD['legend_fit']
    for paragraph in (
        f"{korrys} squares of film, one for each Korry's button, and {fires} wider pieces, one for each FIRE"
        ' pushbutton: print the sheet at its actual size (100 %, not fit to the page), on transparency film for your'
        f' printer, as black as it prints. The bar above is {SCALE_BAR:g} mm long. If light shows through the black,'
        ' print it twice, and stack the two squares.' + (f' {MIRRORED_INSTRUCTIONS}' if mirrored else ''),
        'Cut along the marks, each cut across the whole block, a steel rule on the marks either side: a square is'
        f" {PIECE[0]:g} by {PIECE[1]:g} mm, {fit:g} mm smaller than its button's recess. The thin clear lines in"
        " the black fall on the squares' edges, over the button's rim.",
        "Glue each square in its button's recess, its upper legend toward the top of the panel. The letters and"
        ' the boxes stay clear: the LED behind each lights it in its colour. The squares with the same legends,'
        " boxed the same, are the same. The FIRE pushbuttons' pieces, beside the notes, are clear, their letters"
        " black: their translucent red buttons glow behind them, as the A320's.",
    ):
        elements, y = _paragraph(paragraph, MARGIN, y, TEXT, width)
        out += elements
        y += 1
    # The squares in a block centered across the page
    squares = _pieces(legends, fire=False)
    columns = min(int((width - 2 * reach) // PIECE[0]), len(squares))
    elements, y = _block(squares, (PAGE[0] - columns * PIECE[0]) / 2, y - TEXT, columns)
    out += elements
    y += 6
    out.append(_text(MARGIN, y, f'Which switches take each square: {len(legends)} kinds', 3, ' font-weight="bold"'))
    # The FIRE pushbuttons' pieces in a column beside the notes, at the right margin, its top level with the
    # heading's capitals
    left = PAGE[0] - MARGIN - reach - FIRE_PIECE[0]
    elements, bottom = _block(_pieces(legends, fire=True), left, y - 3 * CAP_HEIGHT, 1)
    out += elements
    beside = FIRE_PIECE[0] + 2 * reach + 3 if fires else 0
    elements, y = _notes(legends, y + 4.5, width - beside)
    out += elements
    y = max(y, bottom + NOTE * LINE)
    if y - NOTE * LINE > PAGE[1] - MARGIN:
        raise ValueError(f'the legends take {y - NOTE * LINE:.0f} mm, more than an A4 sheet')
    out.append(
        _text(
            MARGIN,
            PAGE[1] - MARGIN / 2,
            "Generated by make legends from the panels' descriptions: don't edit it.",
            1.8,
            ' fill="#666"',
        )
    )
    return _svg(PAGE, title, out, mirrored)


def small_sheets(legends: list[Legend], page: tuple[float, float] = SMALL_PAGE, mirrored: bool = False) -> list[str]:
    """The squares and the FIRE pushbuttons' pieces on sheets of `page`, as many as they take; mirrored, to print
    on the film's back face.

    Each sheet takes as many rows of squares as fit, in a block centered across it, and the next sheet the rest;
    the FIRE pushbuttons' pieces follow, under the last squares if they fit, else on a sheet of their own.
    """
    width = page[0] - 2 * SMALL_MARGIN
    reach = MARK_GAP + SMALL_MARK
    # Under the title and the scale bar's length, and above the instructions, as long as a mirrored sheet's: both
    # lay their pieces out the same
    top = SMALL_MARGIN + 6
    texts = (SMALL_INSTRUCTIONS, f'{MIRRORED_INSTRUCTIONS} {SMALL_INSTRUCTIONS}')

    def baseline(text: str) -> float:
        """The instructions' first baseline, their last on the margin."""
        lines = len(_wrap([[(word, False)] for word in text.split()], SMALL_NOTE, width))
        return page[1] - SMALL_MARGIN - (lines - 1) * SMALL_NOTE * LINE

    bottom = min(baseline(text) for text in texts) - SMALL_NOTE * CAP_HEIGHT - 1
    sheets: list[list[str]] = [[]]
    y = top
    for fire in (False, True):
        size = FIRE_PIECE if fire else PIECE
        pieces = _pieces(legends, fire)
        columns = min(int((width - 2 * reach) // size[0]), len(pieces))
        while pieces:
            rows = int((bottom - y - 2 * reach) // size[1]) if columns else 0
            if rows < 1:
                if not sheets[-1]:
                    raise ValueError(f'a {size[0]:g} by {size[1]:g} mm piece takes more than a {page[0]:g} mm sheet')
                sheets.append([])
                y = top
                continue
            taken, pieces = pieces[: rows * columns], pieces[rows * columns :]
            elements, y = _block(taken, (page[0] - columns * size[0]) / 2, y, columns, SMALL_MARK)
            sheets[-1] += elements
            y += 1
    text = texts[mirrored]
    out: list[str] = []
    for number, elements in enumerate(sheets, 1):
        title = f'{TITLE}, {MIRRORED + ", " if mirrored else ""}{number} of {len(sheets)}'
        header = [_text(SMALL_MARGIN, SMALL_MARGIN + 2, escape(title), SMALL_TITLE, ' font-weight="bold"')]
        header += _scale_bar(page[0] - SMALL_MARGIN, SMALL_MARGIN + 1.5, SMALL_SCALE_BAR)
        instructions, _ = _paragraph(text, SMALL_MARGIN, baseline(text), SMALL_NOTE, width)
        out.append(_svg(page, title, [*header, *elements, *instructions], mirrored))
    return out


def sheets(legends: list[Legend]) -> dict[str, str]:
    """Every sheet to print, by its file name: the A4 one, then the 10 cm ones, numbered; then each mirrored."""
    found: dict[str, str] = {}
    for mirrored in (False, True):
        suffix = f'-{MIRRORED}' if mirrored else ''
        found[f'legends-A4{suffix}.svg'] = sheet(legends, mirrored)
        for number, svg in enumerate(small_sheets(legends, mirrored=mirrored), 1):
            found[f'legends-10x10cm{suffix}-{number}.svg'] = svg
    return found
