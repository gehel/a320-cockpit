"""The Printables page and its files: every faceplate and printed part, the legend sheet, the list of controls, and
the page, its lists generated from the panels."""

from pathlib import Path

import pytest

from panel import kit, printables
from panel.commons.kicad.version import VERSION
from panel.overhead.lanes import CONTROLS, OVERHEAD


@pytest.fixture(scope='module')
def panels() -> list:
    return kit.built_panels(OVERHEAD.stacks)


def test_the_page_is_up_to_date(panels: list) -> None:
    text = printables.PAGE.read_text()
    assert text == printables.page(text, panels), 'doc/printables.md is out of date: run `make generate`'


def test_the_page_gives_the_version_and_links_to_it(panels: list) -> None:
    version = printables.blocks(panels)['version']
    major = VERSION.split('.')[0]
    assert f'**Version {VERSION}**' in version and f'any {major}.x version' in version
    assert f'({printables.REPOSITORY}/releases/tag/v{VERSION})' in version
    assert f'({printables.REPOSITORY}/blob/v{VERSION}/panel/overhead/controls.md)' in version
    assert printables.at_version(CONTROLS).endswith(f'/blob/v{VERSION}/panel/overhead/controls.md')


def test_the_page_lists_each_faceplate_by_lane_and_each_part(panels: list) -> None:
    blocks = printables.blocks(panels)
    faceplates = blocks['faceplates'].splitlines()
    assert faceplates[0].startswith('Print them face up in clear PLA or PETG.')
    assert [line for line in faceplates if line.startswith('- ')] == [
        '- Left lane, top to bottom:',
        '- Center lane, top to bottom:',
        '- Right lane, top to bottom:',
    ]
    assert (
        '  - A320 overhead lights panel, 330 \N{MULTIPLICATION SIGN} 130 mm: `a320-overhead-lights-left` and'
        ' `a320-overhead-lights-right`, or whole, `a320-overhead-lights`' in faceplates
    )
    assert (
        '  - A320 overhead COCKPIT DOOR VIDEO and ADIRS panel, 170 \N{MULTIPLICATION SIGN} 187 mm:'
        ' `a320-overhead-adirs`' in faceplates
    )
    korrys = kit.counts(panel for _, panel in panels)['korry-button']
    parts = blocks['parts'].splitlines()
    assert f'- `korry-button`: {korrys}, opaque, face up' in parts
    assert len(parts) == len(kit.PRINTED_PARTS)
    assert f'[the list of controls]({printables.at_version(CONTROLS)}) gives its guard' in blocks['parts']


@pytest.mark.parametrize(
    'text',
    [
        '<!-- generated: version -->\n<!-- end -->\n<!-- generated: parts -->\n<!-- end -->\n',
        '<!-- generated: version -->\n<!-- end -->\n<!-- generated: faceplates -->\n<!-- end -->\n'
        '<!-- generated: parts -->\n<!-- end -->\n<!-- generated: pictures -->\n<!-- end -->\n',
    ],
    ids=['a block missing', 'an unknown block'],
)
def test_the_page_takes_each_block_once(panels: list, text: str) -> None:
    with pytest.raises(ValueError, match='has the generated blocks'):
        printables.page(text, panels)


def test_a_block_is_replaced_and_the_text_around_it_kept(panels: list) -> None:
    text = '# Page\n\n<!-- generated: version -->\nold\n<!-- end -->\n\nHand written.\n'
    text += '<!-- generated: faceplates -->\n<!-- end -->\n<!-- generated: parts -->\n<!-- end -->\n'
    updated = printables.page(text, panels)
    assert updated.startswith('# Page\n\n<!-- generated: version -->\n\n**Version')
    assert 'old' not in updated and '\n\n<!-- end -->\n\nHand written.\n' in updated
    assert printables.page(updated, panels) == updated


def test_what_gets_printed_goes_to_printables(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, panels: list) -> None:
    """Each faceplate in its panel's folder, its pieces and the whole one, every printed part in parts/, as STL and
    as 3MF under the same names, and a picture of each faceplate, whole."""
    monkeypatch.setattr(kit, 'BUILD', tmp_path / 'build')
    # Each panel's faceplate, by its folder
    faceplates = {
        printables.panel_folder(panel): [*board.pieces, *([board.whole] if board.whole else [])]
        for _, panel in panels
        for board in [kit.panel_board(panel)]
    }
    parts = [tmp_path / 'build' / 'parts' / name for name in kit.PRINTED_PARTS]
    models = [*(model for pieces in faceplates.values() for model in pieces), *parts]
    built = [model.with_suffix(f'.{extension}') for model in models for extension in kit.FORMATS]
    images = [kit.rendered(panel).with_suffix('.png') for _, panel in panels]
    for path in (*built, *images, *kit.legend_sheets().values()):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(path.name)
    printables.build_printables(panels, tmp_path / 'printables')
    found = {str(path.relative_to(tmp_path / 'printables')) for path in (tmp_path / 'printables').rglob('*.*')}
    assert found == {
        *(
            f'{folder}/{model.name}.{extension}'
            for folder, pieces in faceplates.items()
            for model in pieces
            for extension in kit.FORMATS
        ),
        *(f'parts/{model.name}.{extension}' for model in parts for extension in kit.FORMATS),
        *(f'images/{image.name}' for image in images),
        kit.LEGEND_SHEET,
        *(f'korry-legends-10x10cm-{number}.svg' for number in range(1, 5)),
        'korry-legends-A4-mirrored.svg',
        *(f'korry-legends-10x10cm-mirrored-{number}.svg' for number in range(1, 5)),
        'controls.md',
        'printables.md',
    }
    # A faceplate cut in pieces, whole beside them, both formats in one folder
    assert {
        f'lights/{name}.{extension}'
        for name in ('a320-overhead-lights-left', 'a320-overhead-lights-right', 'a320-overhead-lights')
        for extension in ('stl', '3mf')
    } <= found
    assert {'adirs/a320-overhead-adirs.stl', 'fire-hyd-fuel/a320-overhead-fire-hyd-fuel-left.3mf'} <= found
    assert {'parts/korry-button.3mf', 'parts/guard-blocks.stl'} <= found
    # One folder deep: a folder for each panel, none shared, none another's name
    assert all(path.count('/') <= 1 for path in found)
    assert len(faceplates) == len(panels) and not {printables.PARTS, 'images'} & faceplates.keys()
    # One picture of each panel, whole, beside its pieces when it takes several
    assert len(images) == len(panels) == 9
    assert {'images/a320-overhead-lights.png', 'images/a320-overhead-adirs.png'} <= found
    lights = next(panel for _, panel in panels if panel.project == 'a320-overhead-lights')
    whole = kit.rendered(lights)
    assert kit.panel_board(lights).whole == whole
    assert [piece.parent for piece in kit.panel_board(lights).pieces] == [whole.parent / 'print'] * 2


def test_a_missing_model_says_how_to_build_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, panels: list) -> None:
    monkeypatch.setattr(kit, 'BUILD', tmp_path / 'build')
    with pytest.raises(kit.Missing, match='run `make kit`'):
        printables.build_printables(panels, tmp_path / 'printables')
