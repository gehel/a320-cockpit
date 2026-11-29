import re
from collections import Counter
from pathlib import Path

from schematic_nets import read_nets

from panel.commons import write_scad
from panel.commons.electronics import io_map
from panel.commons.kicad.schematic import write_schematic
from panel.overhead.lights import PCB_DIR, PROJECT, circuit, components, panel_x, panel_y

REFERENCE_SCAD = Path(__file__).parents[1] / 'panel' / 'overhead' / 'lights' / 'a320-overhead-lights.scad'

HOLE = re.compile(r'translate\(\[([^\]]+)\]\)\s*(\w+_hole)\(\)')
LINE = re.compile(r'line\(\[([^\]]+)\],\s*\[([^\]]+)\]\)')
ASSIGNMENT = re.compile(r'^(\w+)\s*=\s*(\d+);', re.MULTILINE)


def _evaluate(point: str, variables: dict[str, int]) -> tuple[int, ...]:
    """Evaluate an OpenSCAD point like `panel_x-5, line3` with the file's top-level variables."""
    return tuple(int(eval(coordinate, {'__builtins__': {}}, variables)) for coordinate in point.split(','))


def _holes_and_lines(scad: str) -> tuple[Counter, Counter]:
    variables = {name: int(value) for name, value in ASSIGNMENT.findall(scad)}
    holes = Counter((_evaluate(at, variables), module) for at, module in HOLE.findall(scad))
    lines = Counter((_evaluate(start, variables), _evaluate(end, variables)) for start, end in LINE.findall(scad))
    return holes, lines


def test_component_ids_are_unique() -> None:
    ids = [c.id for c in components]
    assert len(ids) == len(set(ids))


def test_description_matches_the_hand_written_faceplate(tmp_path: Path) -> None:
    generated = tmp_path / 'out.scad'
    write_scad(generated, components, panel_x, panel_y)

    reference_holes, reference_lines = _holes_and_lines(REFERENCE_SCAD.read_text())
    generated_holes, generated_lines = _holes_and_lines(generated.read_text())

    assert sum(reference_holes.values()) == 26
    assert generated_holes == reference_holes
    assert generated_lines == reference_lines


def test_generated_files_are_up_to_date(tmp_path: Path) -> None:
    """The committed schematic and I/O map match the description: run `make generate` after changing it."""
    board = circuit()
    write_schematic(board, tmp_path / f'{PROJECT}.kicad_sch')
    assert (tmp_path / f'{PROJECT}.kicad_sch').read_text() == (PCB_DIR / f'{PROJECT}.kicad_sch').read_text()
    assert io_map(board) == (PCB_DIR / 'io-map.md').read_text()


def test_schematic_has_the_circuit_connectivity() -> None:
    nets, _ = read_nets(PCB_DIR / f'{PROJECT}.kicad_sch')
    assert nets == {net: set(pins) for net, pins in circuit().nets().items()}
