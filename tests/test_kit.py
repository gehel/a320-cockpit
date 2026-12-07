"""The build kit: each board's files in its own folder, and a README that lists the panels and what they take."""

from pathlib import Path

import pytest

from panel import kit
from panel.commons.kicad.version import VERSION
from panel.overhead import adirs, lights
from panel.overhead.lanes import OVERHEAD


def _sources(board: kit.Board) -> list[Path]:
    """The build outputs and repository files a board's kit folder is copied from."""
    whole = (board.whole,) if board.whole else ()
    pieces = [piece.with_suffix(f'.{extension}') for piece in (*board.pieces, *whole) for extension in kit.FORMATS]
    outputs = [board.outputs / name.format(project=board.project) for name in kit.BOARD_FILES]
    return [*pieces, *outputs]


def test_a_panels_files_go_in_its_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kit, 'BUILD', tmp_path / 'build')
    board = kit.panel_board(lights.PANEL)
    for source in _sources(board):
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(source.name)
    kit.copy_board(board, tmp_path / 'kit')
    copied = sorted(str(path.relative_to(tmp_path / 'kit')) for path in (tmp_path / 'kit').rglob('*') if path.is_file())
    project = 'overhead/lights/pcb/a320-overhead-lights'
    assert copied == [
        'overhead/lights/faceplate/a320-overhead-lights-left.3mf',
        'overhead/lights/faceplate/a320-overhead-lights-left.stl',
        'overhead/lights/faceplate/a320-overhead-lights-right.3mf',
        'overhead/lights/faceplate/a320-overhead-lights-right.stl',
        'overhead/lights/faceplate/whole/a320-overhead-lights.3mf',
        'overhead/lights/faceplate/whole/a320-overhead-lights.stl',
        'overhead/lights/io-map.md',
        f'{project}-assembly.pdf',
        f'{project}-bom.csv',
        f'{project}-bottom.png',
        f'{project}-fabrication.zip',
        f'{project}-ibom.html',
        f'{project}-schematic.pdf',
        f'{project}-top.png',
    ]


def test_a_faceplate_printed_whole_has_no_whole_copy() -> None:
    """A side lane's faceplate fits the bed in one piece: that piece is the whole faceplate already."""
    board = kit.panel_board(adirs.PANEL)
    assert len(board.pieces) == 1 and board.whole is None


def test_a_missing_output_says_how_to_build_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kit, 'BUILD', tmp_path / 'build')
    with pytest.raises(kit.Missing, match='run `make kit`'):
        kit.copy_board(kit.controller_board(), tmp_path / 'kit')


def test_the_readme_lists_the_panels_their_ports_and_what_they_take() -> None:
    panels = kit.built_panels(OVERHEAD.stacks)
    readme = kit.readme(panels, 'commit `abc1234`')
    assert f'at version {VERSION}, from commit `abc1234` of the repository' in readme
    # Each faceplate's size, for a bed that takes it whole
    assert (
        '| Center lane | A320 overhead lights panel | `overhead/lights/` | 330 \N{MULTIPLICATION SIGN} 130 mm | 2'
        ' | P4 |' in readme
    )
    assert (
        '| Left lane | A320 overhead COCKPIT DOOR VIDEO and ADIRS panel | `overhead/adirs/`'
        ' | 170 \N{MULTIPLICATION SIGN} 187 mm | 1 | not yet |' in readme
    )
    for item in kit.hardware():
        assert f'   {item}' in readme
    assert f'Print `printed-parts/{kit.LEGEND_SHEET}` at its actual size' in readme
    korrys = kit.counts(panel for _, panel in panels)['korry-button']
    assert f'  - `korry-button`: {korrys}, opaque, face up;' in readme
    assert '  - `guard-blocks`: ' in readme
    assert 'face up, in the colour `overhead/controls.md` gives its guard;' in readme


def test_each_guard_takes_a_cover_and_a_pair_of_blocks() -> None:
    panels = [panel for _, panel in kit.built_panels(OVERHEAD.stacks)]
    counts = kit.counts(panels)
    guarded = [c for panel in panels for c in panel.components if getattr(c, 'guard', None)]
    covers = counts['guard-korry'] + counts['guard-fire'] + counts['guard-switch']
    assert counts['guard-blocks'] == len(guarded) == covers
    assert counts['guard-switch'] == 2  # the cargo compartments' DISCH toggles
    assert counts['guard-fire'] == counts['fire-button'] == 3  # ENG 1, APU and ENG 2


def test_the_hardware_comes_from_the_readme() -> None:
    items = kit.hardware()
    assert items and all(item.startswith('- for ') for item in items)
