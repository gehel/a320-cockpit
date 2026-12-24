import re
from pathlib import Path

import pytest

from panel.commons import (
    FIRE_SIZE,
    GUARD_BLOCK,
    GUARD_BLOCK_BACK,
    GUARD_BLOCK_X,
    GUARD_BLOCK_X_FIRE,
    GUARD_HINGE_FIRE,
    GUARD_HINGE_KORRY,
    GUARD_HINGE_SWITCH,
    GUARD_PLATE_FRONT,
    GUARD_SCAD,
    GUARD_TAB,
    KNOB_SCAD,
    KNOBS,
    KORRY_SIZE,
    OUTLINE_DISTANCE,
    PANELS_SCAD,
    PUSHBUTTON_RING,
    PUSHBUTTON_RING_SMALL,
    SELECTOR_KNOB,
    SWITCH_RING,
    TEXT_PITCH,
    TEXT_SIZE,
    Arc,
    Arrow,
    FirePushButton,
    FlipSwitch,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    Potentiometer,
    PushButton,
    RailHole,
    RotarySelector,
    ScrewHole,
    SevenSegmentDisplay,
    header,
    main_panel,
    scad,
    write_scad,
)
from panel.commons.geometry import Box
from panel.commons.kicad.models import KORRY_SCAD, scad_settings
from panel.commons.mobiflight import POT_TURN


def test_shared_files_exist() -> None:
    assert PANELS_SCAD.is_file()


def test_korry_dimensions_match_panels_scad() -> None:
    """The Korry's keepouts are computed from the dimensions panels.scad draws it with."""
    settings = dict(re.findall(r'^(\w+)\s*=\s*(-?[\d.]+);', PANELS_SCAD.read_text(), re.MULTILINE))
    assert float(settings['korry_width']) == float(settings['korry_heigth']) == KORRY_SIZE
    assert float(settings['outline_distance']) == OUTLINE_DISTANCE
    assert float(settings['pushbutton_ring']) == PUSHBUTTON_RING
    assert float(settings['pushbutton_ring_small']) == PUSHBUTTON_RING_SMALL
    assert float(settings['switch_dia_big']) + float(settings['outline_distance']) == SWITCH_RING
    assert (float(settings['fire_width']), float(settings['fire_height'])) == FIRE_SIZE


def test_text_dimensions_match_panels_scad() -> None:
    """The text's keepouts are measured in bold, at the size and pitch panels.scad writes a control's labels with."""
    text = PANELS_SCAD.read_text()
    settings = dict(re.findall(r'^(\w+)\s*=\s*(-?[\d.]+);', text, re.MULTILINE))
    assert float(settings['text_size']) == TEXT_SIZE
    assert float(settings['text_pitch']) == TEXT_PITCH
    assert 'font="Liberation Sans:style=Bold";' in text


def test_guard_dimensions_match_the_scad_files() -> None:
    """The guards' keepouts are computed from where panels.scad cuts their blocks' holes, and guard.scad's tab."""
    settings = dict(re.findall(r'^(\w+)\s*=\s*(-?[\d.]+);', PANELS_SCAD.read_text(), re.MULTILINE))
    assert (float(settings['guard_block_width']), float(settings['guard_block_length'])) == GUARD_BLOCK
    assert float(settings['guard_block_x']) == GUARD_BLOCK_X
    assert float(settings['guard_block_back']) == GUARD_BLOCK_BACK
    assert float(settings['guard_hinge_korry']) == GUARD_HINGE_KORRY
    assert float(settings['guard_hinge_switch']) == GUARD_HINGE_SWITCH
    assert float(settings['guard_block_x_fire']) == GUARD_BLOCK_X_FIRE
    assert float(settings['guard_hinge_fire']) == GUARD_HINGE_FIRE
    guard = scad_settings(GUARD_SCAD)
    assert guard['tab'] == GUARD_TAB
    assert guard['plate_front'] == GUARD_PLATE_FRONT


def test_a_guarded_korry_takes_its_blocks_holes_and_moves_its_right_label_past_them() -> None:
    korry = KorrySwitch('K', 50, 50, text='MAN ON', text_right='AUTO', guard='red')
    assert korry.hole() == 'translate([50, 50]) korry_hole(guard=true);'
    assert 'guard=true' in korry.outline()
    right, left, cover = korry.guard_boxes()
    assert (right.min_x, right.max_x) == (50 + GUARD_BLOCK_X, 50 + GUARD_BLOCK_X + GUARD_BLOCK[0])
    assert (left.min_x, left.max_x) == (50 - GUARD_BLOCK_X - GUARD_BLOCK[0], 50 - GUARD_BLOCK_X)
    assert right.max_y == 50 + GUARD_HINGE_KORRY + GUARD_BLOCK_BACK
    assert cover.min_y == 50 - (KORRY_SIZE + OUTLINE_DISTANCE) / 2 - GUARD_TAB
    label = korry.keepouts()[2]
    assert label.min_x == right.max_x + 1
    assert [box for box in korry.guard_boxes() if box in korry.keepouts()] == korry.guard_boxes()


def test_a_fire_pushbutton_is_a_wide_korry_under_a_wide_korrys_guard() -> None:
    """Its outline is a Korry's, around its wider hole; its guard's cover a Korry's on it, its blocks further out."""
    fire = FirePushButton('F', 50, 50)
    assert fire.guard == 'red'
    assert fire.hole() == 'translate([50, 50]) fire_hole(guard=true);'
    assert fire.outline() == 'translate([50, 50]) fire_outline();'
    width, height = ((size + OUTLINE_DISTANCE) / 2 for size in FIRE_SIZE)
    (outline, right, left, cover) = fire.keepouts()
    assert outline == Box(50 - width, 50 - height, 50 + width, 50 + height)
    assert (right.min_x, left.max_x) == (50 + GUARD_BLOCK_X_FIRE, 50 - GUARD_BLOCK_X_FIRE)
    assert right.min_x > outline.max_x  # the blocks stand outside the outline, as a Korry's
    assert right.max_y == 50 + GUARD_HINGE_FIRE + GUARD_BLOCK_BACK
    assert cover == Box(outline.min_x, outline.min_y - GUARD_TAB, outline.max_x, right.max_y)
    assert fire.guard_boxes() == [right, left, cover]
    assert FirePushButton('F', 0, 0, guard=None).hole() == 'translate([0, 0]) fire_hole();'


def test_a_guarded_pushbutton_stands_in_a_korrys_outline_under_a_korrys_guard() -> None:
    pushbutton = PushButton('P', 50, 50, text='MAN ON', text_right='AUTO', text_right_direction='ttb', guard='red')
    korry = KorrySwitch('K', 50, 50, text='MAN ON', text_right='AUTO', text_right_direction='ttb', guard='red')
    assert pushbutton.hole() == 'translate([50, 50]) pushbutton_hole(guard=true);'
    assert pushbutton.outline() == korry.outline().replace('korry_outline', 'pushbutton_outline')
    assert pushbutton.keepouts() == korry.keepouts()
    assert pushbutton.guard_boxes() == korry.guard_boxes()


def test_a_korrys_cover_clears_a_round_pushbuttons_cap() -> None:
    """A guarded round pushbutton takes a Korry's cover: its cap stands no higher than a Korry's button."""
    guard = scad_settings(GUARD_SCAD)
    cap = scad_settings(GUARD_SCAD.parents[1] / 'pushbutton' / 'pushbutton.scad')
    assert cap['cap_protrusion'] <= guard['korry_button_protrusion']


def test_the_korrys_button_clears_the_faceplate_and_its_guard_knows_its_size() -> None:
    """At least 0.5 mm each side in the faceplate's hole: 0.2 mm was too tight. guard.scad repeats its size."""
    korry = scad_settings(PANELS_SCAD, KORRY_SCAD)
    guard = scad_settings(GUARD_SCAD)
    assert korry['button_clearance'] >= 0.5
    button = korry['korry_width'] + korry['tolerance'] - 2 * korry['button_clearance']
    assert guard['korry_button'] == pytest.approx(button)
    assert guard['korry_button_protrusion'] == korry['button_protrusion']


def test_only_a_guarded_pushbutton_is_square() -> None:
    with pytest.raises(ValueError, match='P: a guarded pushbutton stands in a Korry-sized housing'):
        PushButton('P', 0, 0, small=True, guard='red')
    with pytest.raises(ValueError, match='P: only a guarded pushbutton, in its square housing, has a label on its'):
        PushButton('P', 0, 0, text_right='AUTO')


def test_a_pot_takes_a_known_knob() -> None:
    with pytest.raises(ValueError, match='LDG ELEV: a knob is temperature, ldg-elev or integ-lt, not round'):
        Potentiometer('LDG ELEV', 0, 0, knob='round')


def test_each_knob_is_a_part_of_knob_scad_with_its_pointer() -> None:
    """knob.scad prints each knob, the pots' and the rotary selectors', its pointer turned from its bore's flat or
    ridge, for the pot's turn."""
    source = KNOB_SCAD.read_text()
    found = re.search(r'^part = "assembly";  // \[assembly, (.*)\]$', source, re.MULTILINE)
    assert found and found.group(1).split(', ') == [*KNOBS, SELECTOR_KNOB]
    settings = scad_settings(KNOB_SCAD)
    assert all(f'{knob.replace("-", "_")}_pointer' in settings for knob in (*KNOBS, SELECTOR_KNOB))
    assert settings['pot_turn'] == POT_TURN


def test_a_guarded_toggle_takes_its_blocks_holes_at_its_side() -> None:
    """Its flat cover hinges on its left, or right: its blocks above and below it, the plate out past the lever."""
    toggle = FlipSwitch('T', 0, 0, positions=3, momentary=True, guard='red')
    assert toggle.hole() == 'translate([0, 0]) switch_hole(guard=true);'
    *blocks, cover = toggle.guard_boxes()
    back = -(GUARD_HINGE_SWITCH + GUARD_BLOCK_BACK)
    assert [block.min_x for block in blocks] == [back] * 2
    assert sorted(block.min_y for block in blocks) == [-GUARD_BLOCK_X - GUARD_BLOCK[0], GUARD_BLOCK_X]
    assert (cover.min_x, cover.max_x) == (back, GUARD_PLATE_FRONT)
    assert back < -SWITCH_RING / 2 - GUARD_BLOCK[1] / 2  # past the ring
    right = FlipSwitch('T', 0, 0, positions=3, momentary=True, guard='red', hinge='right')
    assert right.hole() == 'translate([0, 0]) switch_hole(guard=true, hinge="right");'
    *_, cover = right.guard_boxes()
    assert (cover.min_x, cover.max_x) == (-GUARD_PLATE_FRONT, -back)
    with pytest.raises(ValueError, match='T: a guard hinges on the left or the right, not top'):
        FlipSwitch('T', 0, 0, guard='red', hinge='top')


def test_an_unguarded_control_has_no_guard() -> None:
    assert KorrySwitch('K', 0, 0).guard_boxes() == FlipSwitch('T', 0, 0).guard_boxes() == []
    assert KorrySwitch('K', 0, 0).hole() == 'translate([0, 0]) korry_hole();'


def test_line_has_an_outline_but_no_hole() -> None:
    line = Line('L1', (5, 105), (5, 25))
    assert line.outline() == 'line([5, 105], [5, 25]);'
    assert line.hole() == ''


def test_korry_switch() -> None:
    korry = KorrySwitch('PROBE/WINDOW HEAT', 150, 100, text_right='AUTO', text_right_direction='ttb')
    assert korry.hole() == 'translate([150, 100]) korry_hole();'
    assert korry.outline() == 'translate([150, 100]) korry_outline(text_right="AUTO", text_right_direction="ttb");'


def test_korry_switch_without_text() -> None:
    assert KorrySwitch('EMER', 250, 20).outline() == 'translate([250, 20]) korry_outline();'


def test_pushbutton_draws_its_ring() -> None:
    button = PushButton('CALLS MECH', 30, 40, text='MECH')
    assert button.hole() == 'translate([30, 40]) pushbutton_hole();'
    assert button.outline() == 'translate([30, 40]) pushbutton_outline(text="MECH");'
    assert PushButton('TEST', 0, 0, small=True).outline() == 'translate([0, 0]) pushbutton_outline(ring=11);'
    assert PushButton('TEST', 0, 0, small=True).keepouts() == [Box(-5.5, -5.5, 5.5, 5.5)]


def test_flip_switch_passes_only_the_labels_it_has() -> None:
    switch = FlipSwitch('BEACON', 50, 60, text_top_1='BEACON', text_top_2='ON', text_bottom='OFF')
    assert switch.hole() == 'translate([50, 60]) switch_hole();'
    assert switch.outline() == (
        'translate([50, 60]) switch_outline(text_top_1="BEACON", text_top_2="ON", text_bottom="OFF");'
    )


def test_potentiometer() -> None:
    pot = Potentiometer('LDG ELEV', 250, 100, text_top_1='LDG ELEV', text_bottom_right='BRT')
    assert pot.hole() == 'translate([250, 100]) pot_hole();'
    assert pot.outline() == 'translate([250, 100]) pot_outline(text_top_1="LDG ELEV", text_bottom_right="BRT");'


def test_label_has_no_hole() -> None:
    label = Label('APU', 150, 80, text='APU', size=3)
    assert label.hole() == ''
    assert label.outline() == 'translate([150, 80]) label(text="APU", size=3);'


def test_main_panel_cuts_only_components_with_holes() -> None:
    components = [KorrySwitch('K', 20, 100), Label('L', 0, 0, text='x'), Line('S', (0, 0), (1, 1))]
    scad = main_panel(Box(-10, 0, 320, 130), components)
    assert 'translate([-10, 0])\nlinear_extrude(backplate_thickness)\nrounded_square(x=330, y=130, r=3' in scad
    assert scad.count('_hole()') == 1
    assert scad.rstrip().endswith('}')


def test_header_includes_panels_scad_relative_to_the_written_file(tmp_path: Path) -> None:
    scad_file = tmp_path / 'some' / 'where' / 'out.scad'
    first_line = header(scad_file).splitlines()[0]
    assert first_line.startswith('include <') and first_line.endswith('>')
    include = first_line.removeprefix('include <').removesuffix('>')
    assert (scad_file.parent / include).resolve() == PANELS_SCAD


def test_write_scad_accepts_a_string_and_creates_directories(tmp_path: Path) -> None:
    scad_file = tmp_path / 'nested' / 'dir' / 'out.scad'
    write_scad(str(scad_file), [KorrySwitch('K', 20, 100, text='K')], Box(0, 0, 50, 40))

    scad = scad_file.read_text()
    assert scad.startswith('include <')
    assert 'translate([20, 100]) korry_hole();' in scad
    assert 'translate([20, 100]) korry_outline(text="K");' in scad


def test_rotary_selector() -> None:
    selector = RotarySelector('X BLEED', 155, 22, ['SHUT', 'AUTO', 'OPEN'], text='X BLEED')
    assert selector.hole() == 'translate([155, 22]) selector_hole();'
    assert selector.outline() == (
        'translate([155, 22]) selector_outline(text_top_1="X BLEED", positions=["SHUT", "AUTO", "OPEN"]);'
    )


def test_synoptic_shapes() -> None:
    assert Polyline('P', [(0, 0), (1, 2.5)], closed=True).outline() == 'polyline([[0, 0], [1, 2.5]], closed=true);'
    assert Arrow('A', (0, 0), (0, 5)).outline() == 'arrow([0, 0], [0, 5]);'
    assert Arc('C', (3, 4), 5).outline() == 'arc_line([3, 4], r=5, start=0, angle=360);'
    assert (
        Label('V', 1, 2, text='AIR', direction='ttb').outline()
        == 'translate([1, 2]) label(text="AIR", direction="ttb");'
    )


def test_seven_segment_display() -> None:
    display = SevenSegmentDisplay('BAT 1', 101.5, 79, digits=3, text='BAT 1', unit='V')
    assert display.hole() == 'translate([101.5, 79]) display_hole(digits=3);'
    assert display.outline() == 'translate([101.5, 79]) display_outline(digits=3, text="BAT 1", unit="V");'


def test_keepouts_cover_holes_and_labels() -> None:
    korry = KorrySwitch('K', 100, 50, text='WING')
    hole, text = korry.keepouts()
    assert hole == Box(91, 41, 109, 59)  # the 15 mm hole and its 18 mm outline
    assert text.min_y == 60.5 and text.center[0] == 100
    assert Line('L', (0, 0), (10, 0)).keepouts() == []
    assert Line('L', (0, 0), (10, 0)).segments() == [((0, 0), (10, 0))]
    box = Polyline('B', [(0, 0), (10, 0), (10, 5), (0, 5)], closed=True)
    assert box.keepouts() == [Box(0, 0, 10, 5)] and len(box.segments()) == 4
    assert Polyline('P', [(0, 0), (10, 0), (10, 5)]).keepouts() == []


def test_faceplate_piece_is_the_plate_within_a_region(tmp_path: Path) -> None:
    components = [Line('L', (0, 0), (100, 0))]
    whole = scad(tmp_path / 'p.scad', components, Box(0, 0, 100, 50))
    piece = scad(tmp_path / 'p.scad', components, Box(0, 0, 100, 50), Box(-1, -1, 50, 51))
    assert piece.startswith(header(tmp_path / 'p.scad') + 'intersection() {\nunion() {\n')
    assert whole.removeprefix(header(tmp_path / 'p.scad')) in piece
    assert piece.endswith('translate([-1, -1, -1]) cube([51, 52, 20]);\n}\n')


def test_screw_hole() -> None:
    screw = ScrewHole('SCREW 1', 10, 20)
    assert screw.hole() == 'translate([10, 20]) screw_hole();'
    assert screw.outline() == ''
    assert screw.keepouts() == [Box(6.5, 16.5, 13.5, 23.5)]


def test_rail_hole_is_a_screw_hole_of_its_own_kind() -> None:
    rail = RailHole('RAIL 1', -2.5, 7.5)
    assert rail.hole() == 'translate([-2.5, 7.5]) rail_hole();'
    assert rail.keepouts() == ScrewHole('SCREW', -2.5, 7.5).keepouts()
    assert re.search(r'^module rail_hole\(\)', PANELS_SCAD.read_text(), re.MULTILINE)
