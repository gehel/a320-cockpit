"""The build kit: what it takes to build the panels, gathered from build/ into build/kit/: `python -m panel.kit`.

`make kit` renders and builds everything first (faceplates, printed parts, PCBs, BoM), then runs this. The kit
holds only what a builder needs, one folder a board: what to print (STL and 3MF), what to order (each board's
fabrication files, every board's parts together), how to put it together (assembly guides, schematics, MobiFlight
maps), and MobiFlight's configuration, with a README to start from. It needs only Python's standard library.
"""

import re
import shutil
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from panel.commons import (
    KNOBS,
    PANELS_SCAD,
    SELECTOR_KNOB,
    Component,
    FirePushButton,
    FlipSwitch,
    KorrySwitch,
    PositionedComponent,
    Potentiometer,
    PushButton,
    RotarySelector,
    SevenSegmentDisplay,
)
from panel.commons.controller import PANELS as PORTS
from panel.commons.controller import PCB_DIR as CONTROLLER_PCB
from panel.commons.controller import PROJECT as CONTROLLER
from panel.commons.kicad.models import scad_settings
from panel.commons.kicad.version import VERSION
from panel.commons.legends import legends, sheets
from panel.commons.overview import Stack
from panel.commons.panel import Panel
from panel.mobiflight import BOARD, DEVICES, LINKED
from panel.mobiflight import PROJECT as MOBIFLIGHT_PROJECT
from panel.overhead.lanes import CONTROLS, OVERHEAD, OVERVIEW

REPO = Path(__file__).resolve().parent.parent
BUILD = REPO / 'build'
KIT = BUILD / 'kit'
FORMATS = ('stl', '3mf')
BUILD_GUIDE = 'https://github.com/gehel/a320-cockpit/blob/main/doc/build-guide.md'
WHOLE = 'whole'  # a faceplate cut in pieces, in one piece: the board folder's faceplate/whole/

# What each board's KiBot outputs (build/pcb/<path>/) give its kit folder's pcb/, and what each is for
BOARD_FILES = {
    'fab/{project}-fabrication.zip': 'its gerbers and drill file: upload them to a PCB maker',
    'docs/{project}-ibom.html': 'the interactive assembly guide: where each part goes, to tick off as you solder',
    'docs/{project}-bom.csv': "the board's parts",
    'docs/{project}-schematic.pdf': 'the schematic',
    'docs/{project}-assembly.pdf': "the board's copper and silkscreen layers, to print",
    'docs/{project}-top.png': "a render of the board's front",
    'docs/{project}-bottom.png': 'a render of its back',
}
BOM_FILES = ('a320-cockpit-bom.html', 'a320-cockpit-bom.csv', 'a320-cockpit-digikey.csv')
# The licenses of what the kit holds (REUSE.toml): the boards', the faceplates' and printed parts', and the MobiFlight
# configuration's
LICENSES = {'boards': 'CERN-OHL-P-2.0', 'panels': 'CC0-1.0', 'mobiflight': 'Apache-2.0'}


def _guarded(component: Component) -> bool:
    return isinstance(component, PositionedComponent) and component.guard is not None


def _each(takes: Callable[[Component], bool]) -> Callable[[Panel], int]:
    """One for each of a panel's components that `takes` one."""
    return lambda panel: sum(takes(component) for component in panel.components)


def _korry(component: Component) -> bool:
    return isinstance(component, KorrySwitch)


def _fire(component: Component) -> bool:
    return isinstance(component, FirePushButton)


def _knob(knob: str) -> Callable[[Component], bool]:
    """Whether a component is a pot that takes `knob`."""
    return lambda component: isinstance(component, Potentiometer) and component.knob == knob


# The printed parts that belong to no single panel (build/parts/), how to print each ({controls}: where the list of
# controls is), and how many a panel takes
PRINTED_PARTS: dict[str, tuple[str, Callable[[Panel], int]]] = {
    'korry-button': ('opaque, face up', _each(_korry)),
    'korry-housing': ('black, top down', _each(_korry)),
    'korry-spacer': ('as it stands on the board', _each(_korry)),
    'fire-button': ('translucent red, face up', _each(_fire)),
    'fire-housing': ('black, top down', _each(_fire)),
    'fire-spacer': ('as it stands on the board', _each(_fire)),
    'pushbutton-cap': ('standing on its base', _each(lambda component: isinstance(component, PushButton))),
    # On each pot's shaft, after the A320's knob it stands for
    **{f'knob-{knob}': ('light grey, on its skirt, its line painted black', _each(_knob(knob))) for knob in KNOBS},
    # On each rotary selector's knurled shaft
    f'knob-{SELECTOR_KNOB}': (
        'light grey, on its skirt, its line painted black',
        _each(lambda component: isinstance(component, RotarySelector)),
    ),
    # Over a Korry, or a round pushbutton in its square housing
    'guard-korry': (
        'face up, in the colour {controls} gives its guard',
        _each(lambda component: isinstance(component, (KorrySwitch, PushButton)) and _guarded(component)),
    ),
    'guard-fire': ('face up, in its colour', _each(lambda component: _fire(component) and _guarded(component))),
    'guard-switch': (
        "on its plate's top, in its colour",
        _each(lambda component: isinstance(component, FlipSwitch) and _guarded(component)),
    ),
    'guard-blocks': ('on their bottoms, a pair for each guard', _each(_guarded)),
    # Between each board and its faceplate, at each of their screws
    'standoff': (
        'on a flat side, solid, one for each screw between a board and its faceplate',
        lambda panel: len(panel.layout().screws),
    ),
    # Under each display's digits
    'digit-spacer': (
        'as it stands on the board, one for each display',
        _each(lambda component: isinstance(component, SevenSegmentDisplay)),
    ),
}
# The Korrys' legends, every panel's on one A4 sheet, and on 10 cm sheets, each also mirrored: `make legends`
# writes them into build/legends/
LEGENDS = 'legends'
LEGEND_SHEET = 'korry-legends-A4.svg'


class Missing(FileNotFoundError):
    pass


@dataclass(frozen=True)
class Board:
    """A board and what goes with it: its kit folder, its project, its KiBot outputs and its own files."""

    folder: str
    title: str
    project: str
    outputs: Path  # its KiBot outputs, in build/pcb/
    files: tuple[Path, ...]  # copied as they are: its MobiFlight maps, its cables
    pieces: tuple[Path, ...] = ()  # its faceplate's pieces, as rendered, without their extension
    whole: Path | None = None  # its faceplate in one piece, when it is cut in several, for a bed that takes it


def rendered(panel: Panel) -> Path:
    """Where `make faceplates` renders a panel's whole faceplate, without its extension: its pieces are in print/
    beside it."""
    return BUILD / 'faceplates' / panel.directory.relative_to(REPO / 'panel') / panel.faceplate.stem


def panel_board(panel: Panel) -> Board:
    """A panel's board, faceplate and MobiFlight map, in overhead/fire-hyd-fuel/ for panel.overhead.fire_hyd_fuel."""
    path = panel.directory.relative_to(REPO / 'panel')
    folder = '/'.join([*path.parts[:-1], path.name.replace('_', '-')])
    faceplate = rendered(panel)
    names = sorted(scad.stem for scad in (panel.directory / 'print').glob('*.scad'))
    pieces = tuple(faceplate.parent / 'print' / name for name in names)
    whole = faceplate if len(pieces) > 1 else None
    return Board(folder, panel.title, panel.project, BUILD / 'pcb' / path, (panel.io_map,), pieces, whole)


def controller_board() -> Board:
    outputs = BUILD / 'pcb' / CONTROLLER_PCB.parent.relative_to(REPO / 'panel')
    files = (CONTROLLER_PCB / 'pin-map.md', CONTROLLER_PCB / 'cables.csv')
    return Board('controller', 'A320 cockpit controller', CONTROLLER, outputs, files)


def built_panels(stacks: Iterable[Stack]) -> list[tuple[Stack, Panel]]:
    """The described panels, lane by lane, top to bottom: the planned ones have nothing to build yet."""
    return [
        (stack, panel)
        for stack in stacks
        for section in stack.sections
        for panel in section.panels
        if isinstance(panel, Panel)
    ]


def copy_built(source: Path, target: Path) -> None:
    """Copy a file `make kit` builds, or say how to build it."""
    if not source.is_file():
        shown = source.relative_to(REPO) if source.is_relative_to(REPO) else source
        raise Missing(f'{shown} is missing: run `make kit`, which builds it first')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def copy_board(board: Board, kit: Path) -> None:
    folder = kit / board.folder
    models = [(piece, folder / 'faceplate') for piece in board.pieces]
    if board.whole:
        models.append((board.whole, folder / 'faceplate' / WHOLE))
    for model, target in models:
        for extension in FORMATS:
            copy_built(model.with_suffix(f'.{extension}'), target / f'{model.name}.{extension}')
    for pattern in BOARD_FILES:
        name = pattern.format(project=board.project)
        copy_built(board.outputs / name, folder / 'pcb' / Path(name).name)
    for file in board.files:
        copy_built(file, folder / file.name)


def _commit() -> str:
    try:
        found = subprocess.run(
            # As the boards print it: its short hash, not the last release's tag
            ['git', 'describe', '--always', '--dirty', '--exclude=*'],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return 'an unknown commit'
    return f'commit `{found.stdout.strip()}`'


def hardware() -> list[str]:
    """The README's list of what the boards' BoM leaves out (rails, standoffs, screws…), as markdown items."""
    section = (REPO / 'README.md').read_text().split('\n## Hardware\n')[1].split('\n## ')[0]
    found = re.search(r'you need:\n\n((?:- .*\n)+)', section)
    assert found, "README.md's Hardware section has no list of what you need"
    return found.group(1).splitlines()


def counts(panels: Iterable[Panel]) -> dict[str, int]:
    """How many of each printed part the panels take."""
    panels = list(panels)
    return {name: sum(takes(panel) for panel in panels) for name, (_, takes) in PRINTED_PARTS.items()}


def printed_parts(panels: Iterable[Panel], controls: str) -> list[str]:
    """Each printed part, how many the panels take and how to print it, as markdown items; `controls` is where the
    list of controls is."""
    return [
        f'- `{name}`: {count}, {PRINTED_PARTS[name][0].format(controls=controls)}'
        for name, count in counts(panels).items()
    ]


def legend_sheets() -> dict[str, Path]:
    """The legend sheets `make legends` writes, by their names in the kit."""
    return {f'korry-{name}': BUILD / LEGENDS / name for name in sheets(legends(OVERHEAD.stacks))}


def faceplate_finish() -> str:
    """How to print a faceplate, and finish it."""
    scad = scad_settings(PANELS_SCAD)
    plate, markings = scad['backplate_thickness'], scad['outline_height']
    return (
        'face up in clear PLA or PETG. Paint their faces grey, then sand the paint off the markings, raised'
        f' {markings:g} mm on the {plate:g} mm plate: the backlight shines through them.'
    )


def faceplate_size(panel: Panel) -> str:
    face = panel.plate
    return f'{face.max_x - face.min_x:g} \N{MULTIPLICATION SIGN} {face.max_y - face.min_y:g} mm'


def ibom_link(board: Board) -> str:
    """A link, from the kit's README, to a board's interactive assembly guide."""
    name = f'{board.project}-ibom.html'
    return f'[{name}]({board.folder}/pcb/{name})'


def readme(panels: list[tuple[Stack, Panel]], commit: str) -> str:
    rows = []
    for stack, panel in panels:
        board = panel_board(panel)
        port = f'P{PORTS.index(panel.module) + 1}' if panel.module in PORTS else 'not yet'
        pieces = len(board.pieces)
        rows.append(
            f'| {stack.title} | {panel.title} | `{board.folder}/` | {faceplate_size(panel)} | {pieces} | {port}'
            f' | {ibom_link(board)} |'
        )
    board_files = [f'  - `{Path(name).name.format(project="…")}`: {what};' for name, what in BOARD_FILES.items()]
    parts = [f'  {item};' for item in printed_parts((p for _, p in panels), '`overhead/controls.md`')]
    parts[-1] = parts[-1][:-1] + '.'
    small = [name for name in legend_sheets() if re.fullmatch(r'korry-legends-10x10cm-\d+\.svg', name)]
    mirrored = [name for name in legend_sheets() if '-mirrored' in name]
    lines = [
        '# A320 cockpit: the build kit',
        '',
        f'What it takes to build the panels, at version {VERSION}, from {commit} of the repository: `make kit` writes'
        " it, don't edit it. The boards print the same on their back.",
        '',
        "## What's here",
        '',
        "- `bom/`: every board's parts together: `a320-cockpit-bom.html` (and `.csv`) lists them, with their LED"
        ' colours and switch types, and `a320-cockpit-digikey.csv` orders those DigiKey sells, through its BOM'
        ' Manager.',
        '- `printed-parts/`: the parts each Korry, FIRE pushbutton and round pushbutton takes, whatever its panel,'
        " the pots' and the rotary selectors' knobs, the guards over the guarded controls, the standoffs between each"
        " board and its faceplate, the spacers under the displays' digits,"
        ' and'
        f" `{LEGEND_SHEET}`, every Korry's and FIRE pushbutton's legend on one A4 sheet, with which switch takes"
        f' each, and the same legends on {len(small)} sheets of 10 \N{MULTIPLICATION SIGN} 10 cm (`{small[0]}`…),'
        f" for film cut to that size; each also mirrored (`{mirrored[0]}`…), to print on the film's back face.",
        '- `overhead/`: a folder for each panel, `controls.md`, how each control works, and `overview.svg`, the'
        ' lanes to scale, every faceplate with its markings.',
        '- `controller/`: the controller board, with `pin-map.md`, its cables to the panels, and `cables.csv`,'
        ' their parts.',
        "- `mobiflight/`: MobiFlight's configuration for the Fenix A320, so far for some of the panels (see Setting up"
        ' MobiFlight, below).',
        "- `licenses/`: the licenses' texts (see License, below).",
        '',
        "A board's folder holds:",
        '',
        '- `faceplate/`: its faceplate, in pieces that fit a Prusa MK3S bed, as STL and as 3MF (the 3MF keeps'
        f' their colours), and, when it takes several, in one piece in `{WHOLE}/`, for a bed that takes it (its size'
        ' is in the table below);',
        '- `pcb/`, its board:',
        *board_files,
        "- `io-map.md`: its MobiFlight inputs and outputs, and its cables' pinouts.",
        '',
        '## The panels',
        '',
        'Each lane top to bottom. The controller has a port for the center lane only so far.',
        '',
        '| Lane | Panel | Folder | Faceplate | Pieces | Controller port | Assembly guide |',
        '| --- | --- | --- | --- | --- | --- | --- |',
        *rows,
        '',
        f"The controller's assembly guide: {ibom_link(controller_board())}.",
        '',
        f'The [build guide]({BUILD_GUIDE}) takes you through the whole build.',
        '',
        '## Building a panel',
        '',
        '1. **Order the board**: upload its `pcb/…-fabrication.zip` to a PCB maker: two layers, 1.6 mm thick. Its'
        ' back prints its version and the commit it is built from. At JLCPCB, ask for a 2D barcode where the solid'
        ' square on its back marks it: Mark on PCB, 2D barcode, Specify position, 5 mm square.',
        '2. **Order the parts**: upload `bom/a320-cockpit-digikey.csv` to DigiKey. The Korrys, toggles, rotary'
        ' selectors and the Arduino come from elsewhere: `bom/a320-cockpit-bom.html` lists them. You also'
        ' need:',
        *[f'   {item}' for item in hardware()],
        f"3. **Print** its faceplate's pieces, or `faceplate/{WHOLE}/` if your bed takes it whole,"
        f' {faceplate_finish()}'
        ' Print the parts in `printed-parts/`, as many as all the panels take:',
        *[f' {item}' for item in parts],
        '',
        f'   Print `printed-parts/{LEGEND_SHEET}` at its actual size on transparency film, or its {len(small)}'
        ' sheets of 10 \N{MULTIPLICATION SIGN} 10 cm on film cut to that size, and cut the legends out: the A4 sheet'
        " says how. To print on the film's back face, glued printed side down, against the button, print the"
        ' mirrored ones (`…-mirrored`) instead.',
        '4. **Assemble the board** with its `pcb/…-ibom.html`. The silkscreen marks each Korry LED with its'
        " colour (RED, AMB, GRN, BLU, WHT). Glue each Korry's legend in its button's face, the upper legend"
        " toward the top of the panel: the legend sheet's notes say which switch takes which. A FIRE pushbutton"
        ' takes two Korry switches and four red LEDs.',
        '5. **Fit the guards** to the faceplate: an insert in each'
        " block's bottom, a magnet in each block and each cover's cheek, the blocks screwed on from the faceplate's"
        ' back, then the pin through the blocks and the cover.',
        '6. **Mount** the faceplate, or its pieces, on the board, on the standoffs, then the faceplate on its'
        " lane's rails. Push each pot's knob onto its shaft, until it stops on the shaft's end: `overhead/controls.md`"
        ' says which knob each pot takes, and its bore turns it the right way. Turn each rotary selector to its middle'
        ' position, and push its knob on with its pointer straight up.',
        '7. **Connect** it to the controller with the cables `controller/pin-map.md` lists, and set MobiFlight up'
        ' (below).',
        '',
        *mobiflight(panel for _, panel in panels),
        '',
        '## License',
        '',
        'The boards, with their `pcb/` files, their maps and the BoM, are under the CERN Open Hardware Licence'
        f' version 2, Permissive (`licenses/{LICENSES["boards"]}.txt`): keep its notice when you share them or'
        ' what you make of them. The faceplates and the printed parts, with the legend sheet, the overview and'
        f' the list of controls, are in the public domain (CC0 1.0, `licenses/{LICENSES["panels"]}.txt`). The'
        f' MobiFlight configuration is under the Apache License 2.0 (`licenses/{LICENSES["mobiflight"]}.txt`).',
    ]
    return '\n'.join(lines) + '\n'


def mobiflight(panels: Iterable[Panel]) -> list[str]:
    """How to set MobiFlight up with the configuration, as the README's section, and which of the panels it covers."""
    covered = ', '.join(panel.title for panel in panels if panel.module in LINKED)
    return [
        '## Setting up MobiFlight',
        '',
        f"`mobiflight/` holds MobiFlight 11.4's configuration for the Fenix A320. It covers only: {covered}. It hasn't"
        ' been tried on the hardware nor in the simulator yet. For the other panels, add the devices and their links'
        ' after each `io-map.md` and the Arduino pins in `controller/pin-map.md`.',
        '',
        "1. Flash MobiFlight's firmware onto the Arduino Mega with MobiFlight's connector.",
        f"2. In MobiFlight's settings, open `mobiflight/{DEVICES.name}`, the devices, on the Arduino, and upload it. It"
        f' replaces the devices already there, and names the board `{BOARD}`.',
        f"3. Open `mobiflight/{MOBIFLIGHT_PROJECT.name}`, the project. It finds the board by that name; if it doesn't,"
        ' bind its controller to your board by hand.',
        "4. Turn the lights panel's LDG ELEV knob fully counterclockwise: it points at AUTO, where the configuration"
        " reads AUTO. Its bore puts it there, within the pot's tolerance (10°).",
    ]


def build_kit(kit: Path = KIT) -> None:
    """Gather the kit into `kit`, from scratch."""
    panels = built_panels(OVERHEAD.stacks)
    shutil.rmtree(kit, ignore_errors=True)
    for _, panel in panels:
        copy_board(panel_board(panel), kit)
    copy_board(controller_board(), kit)
    for name in BOM_FILES:
        copy_built(BUILD / 'pcb' / 'bom' / name, kit / 'bom' / name)
    for name in PRINTED_PARTS:
        for extension in FORMATS:
            copy_built(BUILD / 'parts' / f'{name}.{extension}', kit / 'printed-parts' / f'{name}.{extension}')
    for name, path in legend_sheets().items():
        copy_built(path, kit / 'printed-parts' / name)
    for file in (CONTROLS, OVERVIEW):
        copy_built(file, kit / 'overhead' / file.name)
    for file in (DEVICES, MOBIFLIGHT_PROJECT):
        copy_built(file, kit / 'mobiflight' / file.name)
    for name in LICENSES.values():
        copy_built(REPO / 'LICENSES' / f'{name}.txt', kit / 'licenses' / f'{name}.txt')
    (kit / 'README.md').write_text(readme(panels, _commit()))


if __name__ == '__main__':
    build_kit()
    print(f'{KIT.relative_to(REPO)}/: {sum(1 for path in KIT.rglob("*") if path.is_file())} files')
