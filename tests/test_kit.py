"""The build kit: each board's files in its own folder, and a README that lists the panels and what they take."""

import re
import tomllib
from pathlib import Path

import pytest

from panel import kit
from panel.commons.kicad.version import VERSION
from panel.mobiflight import DEVICES, LINKED, PROJECT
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
    assert 'or its 4 sheets of 10 \N{MULTIPLICATION SIGN} 10 cm on film cut to that size' in readme
    assert '(`korry-legends-10x10cm-1.svg`…)' in readme
    assert "each also mirrored (`korry-legends-A4-mirrored.svg`…), to print on the film's back face" in readme
    assert 'print the mirrored ones (`…-mirrored`) instead' in readme
    korrys = kit.counts(panel for _, panel in panels)['korry-button']
    assert f'  - `korry-button`: {korrys}, opaque, face up;' in readme
    assert '  - `guard-blocks`: ' in readme
    assert 'face up, in the colour `overhead/controls.md` gives its guard;' in readme


def test_each_board_is_linked_to_its_assembly_guide() -> None:
    """The kit's README links to each board's interactive assembly guide, and the build guide names it."""
    panels = kit.built_panels(OVERHEAD.stacks)
    readme = kit.readme(panels, 'commit `abc1234`')
    guide = (kit.REPO / 'doc' / 'build-guide.md').read_text()
    for board in [kit.controller_board(), *(kit.panel_board(panel) for _, panel in panels)]:
        path = f'{board.folder}/pcb/{board.project}-ibom.html'
        assert f']({path})' in readme
        assert f'`{path}`' in guide
    for link in re.findall(r'\]\((?!https:)([^)#]+)', guide):
        assert (kit.REPO / 'doc' / link).exists(), link


def test_the_kit_holds_the_legend_sheets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The A4 sheet and the 10 cm ones, plain and mirrored, as `make legends` writes them, beside the printed
    parts."""
    copied: dict[Path, Path] = {}
    monkeypatch.setattr(kit, 'copy_built', lambda source, target: copied.update({target: source}))
    (tmp_path / 'kit').mkdir()
    monkeypatch.setattr(kit.shutil, 'rmtree', lambda *args, **kwargs: None)
    kit.build_kit(tmp_path / 'kit')
    folder = tmp_path / 'kit' / 'printed-parts'
    assert {
        target: source for target, source in copied.items() if target.parent == folder and target.suffix == '.svg'
    } == {
        folder / f'korry-{name}': kit.BUILD / 'legends' / name
        for kind in ('', '-mirrored')
        for name in (f'legends-A4{kind}.svg', *(f'legends-10x10cm{kind}-{n}.svg' for n in range(1, 5)))
    }
    assert kit.LEGEND_SHEET == 'korry-legends-A4.svg'


def test_the_kit_holds_the_mobiflight_configuration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """As committed, and its README names both files, and only the panels they cover."""
    copied: dict[Path, Path] = {}
    monkeypatch.setattr(kit, 'copy_built', lambda source, target: copied.update({target: source}))
    (tmp_path / 'kit').mkdir()
    monkeypatch.setattr(kit.shutil, 'rmtree', lambda *args, **kwargs: None)
    kit.build_kit(tmp_path / 'kit')
    folder = tmp_path / 'kit' / 'mobiflight'
    assert {target: source for target, source in copied.items() if target.parent == folder} == {
        folder / file.name: file for file in (DEVICES, PROJECT)
    }
    section = (tmp_path / 'kit' / 'README.md').read_text().split('\n## Setting up MobiFlight\n')[1].split('\n## ')[0]
    assert all(f'`mobiflight/{file.name}`' in section for file in (DEVICES, PROJECT))
    for _, panel in kit.built_panels(OVERHEAD.stacks):
        assert (panel.title in section) == (panel.module in LINKED)


def test_the_kits_licenses_are_the_repositorys() -> None:
    """As REUSE.toml gives them to the boards' projects and to the faceplates' sources, with their texts."""
    annotations = tomllib.loads((kit.REPO / 'REUSE.toml').read_text())['annotations']
    by_path = {
        path: annotation['SPDX-License-Identifier']
        for annotation in annotations
        for path in ([annotation['path']] if isinstance(annotation['path'], str) else annotation['path'])
    }
    assert by_path['panel/**/pcb/**'] == kit.LICENSES['boards']
    assert by_path['panel/**/*.scad'] == by_path['parts/**/*.scad'] == kit.LICENSES['panels']
    assert by_path['**'] == kit.LICENSES['mobiflight']  # no annotation of its own
    assert not any(path.startswith('panel/mobiflight') for path in by_path)
    for name in kit.LICENSES.values():
        assert (kit.REPO / 'LICENSES' / f'{name}.txt').is_file()
    readme = kit.readme(kit.built_panels(OVERHEAD.stacks), 'commit `abc1234`')
    assert '## License' in readme and all(f'`licenses/{name}.txt`' in readme for name in kit.LICENSES.values())


def test_each_guard_takes_a_cover_and_a_pair_of_blocks() -> None:
    panels = [panel for _, panel in kit.built_panels(OVERHEAD.stacks)]
    counts = kit.counts(panels)
    guarded = [c for panel in panels for c in panel.components if getattr(c, 'guard', None)]
    covers = counts['guard-korry'] + counts['guard-fire'] + counts['guard-switch']
    assert counts['guard-blocks'] == len(guarded) == covers
    assert counts['guard-switch'] == 2  # the cargo compartments' DISCH toggles
    assert counts['guard-fire'] == counts['fire-button'] == 3  # ENG 1, APU and ENG 2


def test_the_readme_says_how_to_print_each_part() -> None:
    printing = (kit.REPO / 'README.md').read_text().split('\n## Printing\n')[1].split('\n## ')[0]
    assert [name for name in kit.PRINTED_PARTS if f'`{name}`' not in printing] == []


def test_the_hardware_comes_from_the_readme() -> None:
    items = kit.hardware()
    assert items and all(item.startswith('- for ') for item in items)
