import re
from collections import Counter
from pathlib import Path

from skip import Schematic

from panel.commons import FlipSwitch, write_scad
from panel.overhead.lights import components, kicad_schematic, panel_x, panel_y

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


def test_kicad_schematic_places_one_spdt_per_flip_switch(tmp_path: Path) -> None:
    schematic_file = tmp_path / 'out.kicad_sch'
    kicad_schematic(schematic_file, components)

    symbols = list(Schematic(str(schematic_file)).symbol)
    flip_switches = {c.id: c for c in components if isinstance(c, FlipSwitch)}

    assert {s.property.Reference.value for s in symbols} == set(flip_switches)
    for symbol in symbols:
        assert symbol.lib_id.value == 'Switch:SW_SPDT'
        switch = flip_switches[symbol.property.Reference.value]
        assert symbol.at.value[:2] == [switch.x, switch.y]
