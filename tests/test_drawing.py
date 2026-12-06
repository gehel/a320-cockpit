"""The faceplates drawn as SVG, for the overview: every component's hole and markings, as panels.scad makes them."""

import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from itertools import pairwise

import pytest

from panel.commons import (
    GUARD_SCAD,
    PANELS_SCAD,
    Arc,
    Component,
    FirePushButton,
    FlipSwitch,
    KorrySwitch,
    Label,
    PositionedComponent,
    PushButton,
    RotarySelector,
    SevenSegmentDisplay,
)
from panel.commons.drawing import BLOCK, CAP, COVERS, EM, TTB_PITCH, _Pen, faceplate, guard
from panel.commons.kicad.models import scad_settings
from panel.commons.panel import all_panels

SETTINGS = scad_settings(PANELS_SCAD, GUARD_SCAD)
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
    elif isinstance(component, (KorrySwitch, FlipSwitch, PushButton)):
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


def test_a_guard_goes_over_its_control_and_its_korrys_right_label_past_its_block() -> None:
    s = SETTINGS
    svg = _draw([KorrySwitch('K', 0, 0, text_right='AUTO', guard='red')])
    *_, cover = svg.iter(f'{SVG}g')
    assert cover.get('fill') == COVERS['red'][0]
    rects = list(svg.iter(f'{SVG}rect'))
    blocks = [rect for rect in rects if rect.get('fill') == BLOCK]
    assert sorted(float(block.get('x', 0)) for block in blocks) == pytest.approx(
        [-s['guard_block_x'] - s['guard_block_width'], s['guard_block_x']]
    )
    assert len(list(cover)) == 3  # the lid on the outline, its tab and its barrel
    (label,) = _texts(svg)
    assert float(label.get('x', 0)) == pytest.approx(s['guard_block_x'] + s['guard_block_width'] + 1)
    # A guarded round pushbutton stands in a Korry's outline, under a Korry's guard
    pushbutton = _draw([PushButton('P', 0, 0, text='MAN ON', text_right='AUTO', guard='red')])
    hole, *_ = pushbutton.iter(f'{SVG}circle')
    assert float(hole.get('r', 0)) == pytest.approx((s['pushbutton_dia'] + s['tolerance']) / 2)
    frame, *_ = pushbutton.iter(f'{SVG}rect')
    assert float(frame.get('width', 0)) + float(frame.get('stroke-width', 0)) == pytest.approx(
        s['korry_width'] + s['outline_distance']
    )
    *_, cover = pushbutton.iter(f'{SVG}g')
    assert len(list(cover)) == 3
    assert {text.text for text in _texts(pushbutton)} == {'MAN ON', 'AUTO'}
    # A toggle's, hinged on its left: its blocks above and below the hinge, its plate notched around the lever
    toggle = _draw([FlipSwitch('T', 0, 0, positions=3, guard='clear')])
    *_, cover = toggle.iter(f'{SVG}g')
    assert cover.get('fill') == COVERS['clear'][0]
    (plate,) = cover
    assert plate.tag == f'{SVG}path'
    xs = [float(point.split(',')[0]) for point in (plate.get('d') or '').strip('MZ ').split(' L')]
    assert max(xs) == pytest.approx(s['plate_front'])
    blocks = [rect for rect in toggle.iter(f'{SVG}rect') if rect.get('fill') == BLOCK]
    assert [float(block.get('x', 0)) for block in blocks] == pytest.approx(
        [-s['guard_hinge_switch'] - s['guard_block_back']] * 2
    )


def test_a_fire_pushbutton_is_a_wide_korry_under_a_wide_korrys_guard() -> None:
    s = SETTINGS
    svg = _draw([FirePushButton('F', 0, 0)])
    hole, frame, *_ = svg.iter(f'{SVG}rect')
    assert float(hole.get('width', 0)) == pytest.approx(s['fire_width'] + s['tolerance'])
    assert float(hole.get('height', 0)) == pytest.approx(s['fire_height'] + s['tolerance'])
    outer = float(frame.get('width', 0)) + float(frame.get('stroke-width', 0))
    assert outer == pytest.approx(s['fire_width'] + s['outline_distance'])
    blocks = [rect for rect in svg.iter(f'{SVG}rect') if rect.get('fill') == BLOCK]
    assert sorted(float(block.get('x', 0)) for block in blocks) == pytest.approx(
        [-s['guard_block_x_fire'] - s['guard_block_width'], s['guard_block_x_fire']]
    )
    *_, cover = svg.iter(f'{SVG}g')
    assert cover.get('fill') == COVERS['red'][0]
    lid, _, barrel = cover
    assert float(lid.get('width', 0)) == pytest.approx(s['fire_width'] + s['outline_distance'])
    assert float(barrel.get('width', 0)) == pytest.approx(2 * (s['guard_block_x_fire'] - s['gap']))
    assert not _texts(svg)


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


def test_a_guard_without_a_drawing_is_refused() -> None:
    class Gizmo(PositionedComponent):
        guard = 'red'

        def _hole(self) -> str:
            return ''

        def _outline(self) -> str:
            return ''

    with pytest.raises(TypeError, match="how is a Gizmo's guard drawn"):
        guard(_Pen(lambda x, y: (x, -y), SETTINGS, 'blue'), Gizmo('G', 0, 0))


def test_a_component_without_a_drawing_is_refused() -> None:
    class Gizmo(PositionedComponent):
        def _hole(self) -> str:
            return 'gizmo_hole()'

        def _outline(self) -> str:
            return ''

    with pytest.raises(TypeError, match='how is a Gizmo drawn'):
        _draw([Gizmo('G', 0, 0)])
