"""The model's page on Printables, and its files: `python -m panel.printables` gathers them into build/printables/.

Printables has no API to upload to, so each release's files go up by hand. `make kit` gathers them, and the Release
workflow publishes them as a zip, one folder deep: each faceplate in its panel's folder (lights/), its pieces and
the whole one, as STL and as 3MF; every printed part in parts/, as STL and as 3MF; a picture of each faceplate, in
images/, for the page's gallery; the Korrys' legend sheets, A4 and 10 cm, plain and mirrored (`make legends`), the
list of controls, and the page, doc/printables.md.

The page is written by hand, but for its blocks between `<!-- generated: <name> -->` and `<!-- end -->`: the version
and its links, the faceplates and the printed parts. `make generate` writes them (`page`), from the panels'
descriptions. It needs only Python's standard library, as the kit.
"""

import re
import shutil
from collections.abc import Iterable
from itertools import groupby
from pathlib import Path

from panel import kit
from panel.commons.kicad.version import VERSION
from panel.commons.overview import Stack
from panel.commons.panel import Panel
from panel.overhead.lanes import CONTROLS, OVERHEAD

PAGE = kit.REPO / 'doc' / 'printables.md'
PRINTABLES = kit.BUILD / 'printables'
PARTS = 'parts'  # the printed parts' folder, beside the panels'
REPOSITORY = 'https://github.com/gehel/a320-cockpit'
BLOCK = re.compile(r'(<!-- generated: (\S+) -->\n).*?(<!-- end -->)', re.DOTALL)


def at_version(path: Path) -> str:
    """A file of the repository, as it is at this version's tag."""
    return f'{REPOSITORY}/blob/v{VERSION}/{path.relative_to(kit.REPO).as_posix()}'


def faceplate_files(panel: Panel) -> str:
    """The names of a faceplate's files: its pieces, and when it takes several, the whole one."""
    names = [f'`{piece.stem}`' for piece in panel.pieces]
    if len(names) == 1:
        return names[0]
    return f'{", ".join(names[:-1])} and {names[-1]}, or whole, `{panel.faceplate.stem}`'


def blocks(panels: list[tuple[Stack, Panel]]) -> dict[str, str]:
    """The page's generated blocks, by name."""
    major = VERSION.split('.')[0]
    controls = f'[the list of controls]({at_version(CONTROLS)})'
    version = [
        f'**Version {VERSION}**, as the boards print it on their back: these files fit the boards of any {major}.x'
        ' version. Print the parts in `parts/` from one version: they are made for each other.',
        '',
        f"- [The build kit]({REPOSITORY}/releases/tag/v{VERSION}): the boards' fabrication files, their parts, the"
        ' assembly guides and the MobiFlight maps;',
        f'- the legend sheets, A4 and 10 \N{MULTIPLICATION SIGN} 10 cm, plain and mirrored, and {controls}, also'
        ' among the files here;',
        f'- [the sources]({REPOSITORY}/tree/v{VERSION}): OpenSCAD, KiCad and Python.',
    ]
    faceplates = [f'Print them {kit.faceplate_finish()}', '']
    for title, lane in groupby(panels, key=lambda pair: pair[0].title):
        faceplates.append(f'- {title}, top to bottom:')
        faceplates += [f'  - {panel.title}, {kit.faceplate_size(panel)}: {faceplate_files(panel)}' for _, panel in lane]
    parts = kit.printed_parts((panel for _, panel in panels), controls)
    return {'version': '\n'.join(version), 'faceplates': '\n'.join(faceplates), 'parts': '\n'.join(parts)}


def page(text: str, panels: list[tuple[Stack, Panel]]) -> str:
    """The page `text`, its generated blocks up to date."""
    generated = blocks(panels)
    names = [found.group(2) for found in BLOCK.finditer(text)]
    if sorted(names) != sorted(generated):
        raise ValueError(f'{PAGE.name} has the generated blocks {names}, not {list(generated)}')
    return BLOCK.sub(lambda found: f'{found.group(1)}\n{generated[found.group(2)]}\n\n{found.group(3)}', text)


def panel_folder(panel: Panel) -> str:
    """A panel's folder, at the top: its kit folder's last part, lights for overhead/lights/."""
    return Path(kit.panel_board(panel).folder).name


def copy_models(models: Iterable[Path], folder: Path) -> None:
    """Copy each model, rendered without its extension, into `folder`, as STL and as 3MF."""
    for model in models:
        for extension in kit.FORMATS:
            kit.copy_built(model.with_suffix(f'.{extension}'), folder / f'{model.name}.{extension}')


def build_printables(panels: list[tuple[Stack, Panel]], printables: Path = PRINTABLES) -> None:
    """Gather the page's files into `printables`, from scratch, from what `make kit` built."""
    shutil.rmtree(printables, ignore_errors=True)
    for _, panel in panels:
        board = kit.panel_board(panel)
        copy_models([*board.pieces, *([board.whole] if board.whole else [])], printables / panel_folder(panel))
        image = kit.rendered(panel).with_suffix('.png')
        kit.copy_built(image, printables / 'images' / image.name)
    copy_models((kit.BUILD / 'parts' / name for name in kit.PRINTED_PARTS), printables / PARTS)
    for name, path in kit.legend_sheets().items():
        kit.copy_built(path, printables / name)
    for file in (CONTROLS, PAGE):
        kit.copy_built(file, printables / file.name)


if __name__ == '__main__':
    build_printables(kit.built_panels(OVERHEAD.stacks))
    print(f'{PRINTABLES.relative_to(kit.REPO)}/: {sum(1 for path in PRINTABLES.rglob("*") if path.is_file())} files')
