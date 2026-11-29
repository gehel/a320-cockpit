from pathlib import Path

from panel.commons import (
    PANELS_SCAD,
    Arc,
    Arrow,
    FlipSwitch,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    Potentiometer,
    RotarySelector,
    SevenSegmentDisplay,
    header,
    main_panel,
    write_scad,
)


def test_shared_files_exist() -> None:
    assert PANELS_SCAD.is_file()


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
    scad = main_panel(310, 130, [KorrySwitch('K', 20, 100), Label('L', 0, 0, text='x'), Line('S', (0, 0), (1, 1))])
    assert 'rounded_square(x=310, y=130, r=3, center=false  );' in scad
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
    write_scad(str(scad_file), [KorrySwitch('K', 20, 100, text='K')], 50, 40)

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
