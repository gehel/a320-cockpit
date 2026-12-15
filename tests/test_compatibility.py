"""The version's levels: what each change since the last release requires, and that the version went as far.

A small panel, changed one way at a time, shows which level each change takes (panel/compatibility.py lists them).
"""

from dataclasses import replace

import pytest

from panel import release
from panel.commons import PANELS_SCAD, Component, KorrySwitch, Label
from panel.commons.electronics import Backlight, Cable
from panel.commons.kicad.board import Board
from panel.commons.kicad.version import PYPROJECT, VERSION
from panel.commons.layout import Spot
from panel.commons.panel import Panel
from panel.compatibility import (
    Fingerprint,
    changes,
    controller_fingerprint,
    digest,
    faceplates_fingerprint,
    fingerprint,
    page_fingerprint,
    panel_fingerprint,
    required,
)
from panel.overhead.side import GRID, WIDTH
from panel.printables import PAGE

ROW = 30


def _panel(*components: Component) -> Panel:
    return Panel('a320-test', 'A320 test panel', 'panel.overhead.ventilation', WIDTH, 60, list(components))


def _korrys(**changed: object) -> list[Component]:
    """Two Korrys and a title: the first Korry with `changed`."""
    first = {'id': 'BLOWER', 'x': GRID[0], 'y': ROW, 'text': 'BLOWER', 'legends': ('FAULT', 'OVRD')} | changed
    return [
        Label('TITLE', WIDTH / 2, 52, 'VENTILATION'),
        KorrySwitch(**first),  # type: ignore[arg-type]
        KorrySwitch('EXTRACT', GRID[1], ROW, text='EXTRACT', legends=('FAULT', 'OVRD')),
    ]


@pytest.fixture(scope='module')
def base() -> Fingerprint:
    return panel_fingerprint(_panel(*_korrys()))


def _changes(base: Fingerprint, panel: Panel) -> dict[str, list[str]]:
    found = changes(base, panel_fingerprint(panel))
    return {level: [what.removeprefix('overhead.ventilation: ') for what in whats] for level, whats in found.items()}


def test_the_version_has_moved_as_far_as_the_changes_since_the_last_release() -> None:
    """After a release, the version is its next patch, minor or major release, as far as what changed since.
    Before the first, anything goes."""
    current = release.version(PYPROJECT.read_text())
    problem = release.problem(current, release.load(), fingerprint())
    assert problem is None, problem


def test_a_digest_is_the_same_wherever_the_repository_is() -> None:
    """Paths count from the repository: CI checks it out elsewhere."""
    assert digest({PYPROJECT: 1.0, 'list': [PYPROJECT]}) == digest({'pyproject.toml': 1.0, 'list': ['pyproject.toml']})


# Major: a faceplate or a board made from the last release can't be reused


def test_moving_a_control_is_major(base: Fingerprint) -> None:
    found = _changes(base, _panel(*_korrys(x=GRID[0] + 1)))
    assert found['major'] == ['MobiFlight numbers', 'holes', 'parts behind the holes']


def test_guarding_a_control_is_major(base: Fingerprint) -> None:
    """Its guard stands on blocks screwed to the faceplate."""
    assert _changes(base, _panel(*_korrys(guard='red')))['major'] == ['holes']


def test_another_footprint_behind_a_hole_is_major(base: Fingerprint) -> None:
    """The boards no longer take the part."""
    panel = _panel(*_korrys())
    parts = panel.layout().circuit.parts
    index = next(n for n, part in enumerate(parts) if part.ref.startswith('SW'))
    parts[index] = replace(parts[index], footprint='a320:Fire Switch')
    assert _changes(base, panel)['major'] == ['parts behind the holes']


def test_moving_a_screw_between_the_board_and_the_faceplate_is_major(base: Fingerprint) -> None:
    panel = _panel(*_korrys())
    layout = panel.layout()
    (x, y), *others = layout.screws
    panel._layout = replace(layout, screws=[(x + 1, y), *others])
    assert _changes(base, panel)['major'] == ['screws']


def test_changing_a_cables_pinout_is_major(base: Fingerprint) -> None:
    panel = _panel(*_korrys())
    cables = panel.layout().circuit.cables
    cables[0] = Cable(cables[0].name, tuple(reversed(cables[0].lines)))
    assert _changes(base, panel)['major'] == ['cables']


def test_another_mobiflight_number_for_a_control_is_major(base: Fingerprint) -> None:
    """The Korrys swapped in the description: each in its place, but on the other's input and outputs."""
    title, first, second = _korrys()
    assert _changes(base, _panel(title, second, first))['major'] == ['MobiFlight numbers']


@pytest.mark.parametrize(
    ('old', 'new', 'level'),
    [
        ('korry_width=15;', 'korry_width=15.5;', 'major'),  # a hole's size
        ('screw_dia=3.4;', 'screw_dia=3.5;', 'major'),  # a screw's hole
        ('board_gap=15;', 'board_gap=16;', 'minor'),  # the standoffs' length: the printed parts' alone
        (
            'translate([0, korry_width/2+outline_distance])',
            'translate([0, korry_width/2+outline_distance+1])',
            'minor',
        ),  # a label
        ('text_size=2.9;', 'text_size=3;', 'minor'),  # the markings' text
        ('module korry_hole(guard=false) {\n', 'module korry_hole(guard=false) {\n    // cut\n', 'major'),
        ('module rounded_square(', 'module rounded_square(\n', 'major'),  # what the holes are cut with
        ('module rail_hole() {\n', 'module rail_hole() {\n    // rail\n', 'minor'),  # the rails' screws: the plate's
    ],
)
def test_panels_scad_holes_are_major_its_markings_minor(old: str, new: str, level: str) -> None:
    source = PANELS_SCAD.read_text()
    assert source.count(old) >= 1
    assert (
        required(changes(faceplates_fingerprint(source), faceplates_fingerprint(source.replace(old, new, 1)))) == level
    )


def test_a_panel_removed_is_major_a_new_one_minor(base: Fingerprint) -> None:
    empty: Fingerprint = {'major': {}, 'minor': {}}
    assert required(changes(base, empty)) == 'major'
    assert required(changes(empty, base)) == 'minor'


def test_the_controllers_pins_are_major(monkeypatch: pytest.MonkeyPatch) -> None:
    from panel.commons import controller

    before = controller_fingerprint()
    pins = dict(controller.port_pins())
    port = 1
    pins[port, 'IN_A_CLK'], pins[port, 'IN_A_LATCH'] = pins[port, 'IN_A_LATCH'], pins[port, 'IN_A_CLK']
    monkeypatch.setattr(controller, 'port_pins', lambda: pins)
    found = changes(before, controller_fingerprint())
    assert [what for what in found['major'] if what.startswith('controller: port')] == [
        f'controller: port of {controller.PANELS[port - 1].removeprefix("panel.")}'
    ]


# Minor: the faceplates and the boards made from the last release can be reused


def test_renaming_a_control_or_its_label_is_minor(base: Fingerprint) -> None:
    found = _changes(base, _panel(*_korrys(id='BLOWERS', text='BLOWERS')))
    assert found['major'] == []
    assert {'MobiFlight map', 'circuit', 'faceplate'} <= set(found['minor'])


def test_another_part_on_the_same_footprint_is_minor(base: Fingerprint) -> None:
    """A momentary switch for a self-locking one, its input's action another: the board takes either."""
    found = _changes(base, _panel(*_korrys(momentary=True)))
    assert found['major'] == []
    assert {'MobiFlight map', 'circuit'} <= set(found['minor'])


def test_another_legend_or_colour_is_minor(base: Fingerprint) -> None:
    found = _changes(base, _panel(*_korrys(legends=('FAULT', ('ON', 'blue')))))
    assert found['major'] == []
    assert 'circuit' in found['minor']


def test_moving_a_part_on_the_back_of_the_board_is_minor(base: Fingerprint) -> None:
    panel = _panel(*_korrys())
    layout = panel.layout()
    ref = next(part.ref for part in layout.circuit.parts if part.ref.startswith('R'))
    spot = layout.spots[ref]
    panel._layout = replace(layout, spots={**layout.spots, ref: Spot(spot.x + 1.27, spot.y, spot.back)})
    assert _changes(base, panel) == {'major': [], 'minor': ['board']}


def test_another_resistor_on_the_board_is_minor(base: Fingerprint) -> None:
    """Another value for a pull-up: the BoM changes, what was built still works."""
    panel = _panel(*_korrys())
    parts = panel.layout().circuit.parts
    index = next(n for n, part in enumerate(parts) if part.ref.startswith('R'))
    parts[index] = replace(parts[index], value='4.7k')
    assert _changes(base, panel) == {'major': [], 'minor': ['circuit']}


def test_moving_the_backlight_is_minor() -> None:
    """Its LEDs are on the faceplate's grid, but behind no hole: the board's own. As many, MobiFlight's the same."""
    lit = Panel('a320-test', 'A320 test panel', 'panel.overhead.ventilation', WIDTH, 90, _korrys(), Backlight(20))
    before = panel_fingerprint(lit)
    layout = lit.layout()
    leds = [(x + 1, y) for x, y in layout.leds]
    lit._layout = replace(layout, leds=leds, circuit=lit.build(leds, layout.screws))
    found = changes(before, panel_fingerprint(lit))
    assert layout.leds and found['major'] == [] and found['minor']


def test_the_printables_pages_text_is_minor() -> None:
    text = PAGE.read_text()
    old = 'A home cockpit project, not affiliated with Airbus.'
    assert text.count(old) == 1
    assert required(
        changes(page_fingerprint(text), page_fingerprint(text.replace(old, 'A home cockpit project.')))
    ) == ('minor')


# Patch: nothing a builder gets changes


def test_the_same_panel_is_a_patch(base: Fingerprint) -> None:
    assert required(changes(base, panel_fingerprint(_panel(*_korrys())))) == 'patch'


def test_the_printables_pages_version_is_left_out() -> None:
    """Every release moves it: in its text, in its links to the version's tag, and as its major."""
    text = PAGE.read_text()
    major = VERSION.split('.')[0]
    moved = text.replace(VERSION, '9.9.9').replace(f'any {major}.x', 'any 9.x')
    assert '/blob/v9.9.9/panel/overhead/controls.md) gives its guard' in moved  # a link outside the version's block
    assert required(changes(page_fingerprint(text), page_fingerprint(moved))) == 'patch'


def test_the_board_leaves_out_what_moves_with_the_versions_length(monkeypatch: pytest.MonkeyPatch) -> None:
    """From 1.0.9 to 1.0.10, the version's text grows, and the barcode's square beside it may move: a patch."""
    panel = _panel(*_korrys())
    before = panel_fingerprint(panel)
    board = panel.board_layout()
    barcode = next(part.ref for part in panel.circuit().parts if part.lib_id == 'a320:JLCPCB_Barcode')
    moved = {
        ref: replace(place, x=place.x + 10) if ref == barcode else place for ref, place in board.placements.items()
    }
    texts = [replace(text, x=text.x + 10) if text.text.startswith('v') else text for text in board.texts]
    monkeypatch.setattr(Panel, 'board_layout', lambda self: Board(moved, board.outline, texts))
    assert required(changes(before, panel_fingerprint(panel))) == 'patch'
