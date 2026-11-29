import re
from collections import Counter
from pathlib import Path

from panel.commons import write_scad
from panel.overhead.lights import PANEL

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


def test_description_matches_the_hand_written_faceplate(tmp_path: Path) -> None:
    generated = tmp_path / 'out.scad'
    write_scad(generated, PANEL.components, PANEL.width, PANEL.height)

    reference_holes, reference_lines = _holes_and_lines(REFERENCE_SCAD.read_text())
    generated_holes, generated_lines = _holes_and_lines(generated.read_text())

    assert sum(reference_holes.values()) == 26
    assert generated_holes == reference_holes
    assert generated_lines == reference_lines
