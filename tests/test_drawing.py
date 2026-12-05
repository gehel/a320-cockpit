"""The faceplates drawn as SVG, for the overview: every component's hole and markings, as panels.scad makes them."""

import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from itertools import pairwise

import pytest

from panel.commons import (
    PANELS_SCAD,
    Arc,
    Component,
    FlipSwitch,
    KorrySwitch,
    Label,
    PositionedComponent,
    RotarySelector,
    SevenSegmentDisplay,
)
from panel.commons.drawing import CAP, EM, TTB_PITCH, faceplate
from panel.commons.kicad.models import scad_settings
from panel.commons.panel import all_panels

SETTINGS = scad_settings(PANELS_SCAD)
SVG = '{http://www.w3.org/2000/svg}'


def _draw(components: Sequence[Component]) -> ElementTree.Element:
    """The components drawn at their own coordinates, y flipped."""
    elements = faceplate(components, lambda x, y: (x, -y), SETTINGS, 'blue')
    return ElementTree.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{"".join(elements)}</svg>')


def _texts(svg: ElementTree.Element) -> list[ElementTree.Element]:
    return list(svg.iter(f'{SVG}text'))


def _written(component: Component) -> list[str]:
    """What the component writes on the faceplate: a vertical text letter by letter."""
    texts: list[str | None] = []
    vertical: list[str | None] = []
    if isinstance(component, Label):
        (vertical if component.direction == 'ttb' else texts).append(component.text)
    elif isinstance(component, (KorrySwitch, FlipSwitch)):
        right = [getattr(component, name, None) for name in ('text_right_up', 'text_right', 'text_right_down')]
        (vertical if component.text_right_direction == 'ttb' else texts).extend(right)
        texts += [getattr(component, name, None) for name in ('text', 'text_top_1', 'text_top_2', 'text_bottom')]
    elif isinstance(component, RotarySelector):
        texts += [component.text, *component.positions]
    elif isinstance(component, SevenSegmentDisplay):
        texts += [component.text, component.unit]
    elif isinstance(component, PositionedComponent):
        texts += [value for name, value in vars(component).items() if name.startswith('text')]
    letters = [letter for text in vertical if text for letter in text if letter != ' ']
    return [text for text in texts if text] + letters


@pytest.mark.parametrize('panel', all_panels(), ids=lambda panel: panel.module)
def test_every_component_is_drawn_with_all_its_text(panel) -> None:
    components = panel.faceplate_components()
    svg = _draw(components)
    assert sorted(text.text or '' for text in _texts(svg)) == sorted(t for c in components for t in _written(c))


def test_a_korry_is_drawn_to_panels_scads_sizes() -> None:
    s = SETTINGS
    svg = _draw([KorrySwitch('K', 0, 0, text='WING')])
    hole, frame = svg.iter(f'{SVG}rect')
    assert float(hole.get('width', 0)) == pytest.approx(s['korry_width'] + s['tolerance'])
    # The frame's outer edge, outline_distance around the hole, a line wide
    outer = float(frame.get('width', 0)) + float(frame.get('stroke-width', 0))
    assert outer == pytest.approx(s['korry_width'] + s['outline_distance'])
    (text,) = _texts(svg)
    assert text.text == 'WING'
    assert float(text.get('y', 0)) == pytest.approx(-(s['korry_width'] / 2 + s['outline_distance']))
    assert float(text.get('font-size', 0)) == pytest.approx(s['text_size'] * EM, abs=0.01)


def test_text_is_aligned_as_openscad_aligns_it() -> None:
    """A label centered on its place, its capitals CAP high; vertical text letter under letter, centered too."""
    (label,) = _texts(_draw([Label('L', 0, 0, text='HYD', size=4)]))
    assert label.get('text-anchor') == 'middle'
    assert float(label.get('y', 0)) == pytest.approx(4 * CAP / 2, abs=0.01)
    letters = _texts(_draw([Label('L', 0, 0, text='FIRE', size=4, direction='ttb')]))
    assert [letter.text for letter in letters] == list('FIRE')
    baselines = [float(letter.get('y', 0)) for letter in letters]
    assert [b - a for a, b in pairwise(baselines)] == pytest.approx([4 * TTB_PITCH] * 3, abs=0.02)
    assert sum(baselines) / 4 - 4 * CAP / 2 == pytest.approx(0, abs=0.01)


def test_an_arc_turns_counterclockwise() -> None:
    """From 0° to 90°: from the right to the top, the same way round once y points down (a sweep flag of 0)."""
    (path,) = _draw([Arc('A', (0, 0), 10, start=0, angle=90)]).iter(f'{SVG}path')
    assert path.get('d') == 'M10,0 A10,10 0 0 0 0,-10'


def test_a_component_without_a_drawing_is_refused() -> None:
    class Gizmo(PositionedComponent):
        def _hole(self) -> str:
            return 'gizmo_hole()'

        def _outline(self) -> str:
            return ''

    with pytest.raises(TypeError, match='how is a Gizmo drawn'):
        _draw([Gizmo('G', 0, 0)])
