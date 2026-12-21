"""The overhead's control list: each control as its description gives it, and the committed list up to date."""

import pytest

from panel.commons import (
    Component,
    FirePushButton,
    FlipSwitch,
    KorryLight,
    KorrySwitch,
    Label,
    Potentiometer,
    PushButton,
    RotarySelector,
)
from panel.commons.controls import Control, control, markdown
from panel.overhead.lanes import CONTROLS, OVERHEAD


def test_control_list_is_up_to_date() -> None:
    """The committed controls.md matches the panels: run `make generate` after changing one."""
    assert markdown(OVERHEAD.stacks) == CONTROLS.read_text()


@pytest.mark.parametrize(
    ('component', 'expected'),
    [
        (
            KorrySwitch('PACK 1', 0, 0),
            Control(
                'PACK 1', 'Korry pushbutton', 'in, out', '', 'FAULT amber / OFF white', 'Korry pushbutton, latching'
            ),
        ),
        (
            KorrySwitch('IDG 1', 0, 0, legends=('FAULT', None), momentary=True, guard='red'),
            Control(
                'IDG 1', 'Korry pushbutton', 'springs back', 'red', 'FAULT amber / —', 'Korry pushbutton, momentary'
            ),
        ),
        (
            KorryLight('ON BAT', 0, 0, legends=('ON BAT', None)),
            Control('ON BAT', 'Korry light', '', '', 'ON BAT amber / —', 'Korry light'),
        ),
        (
            FirePushButton('ENG 1 FIRE', 0, 0),
            Control('ENG 1 FIRE', 'FIRE pushbutton', 'springs back', 'red', 'FIRE / PUSH red', 'FIRE pushbutton'),
        ),
        (
            PushButton('CALLS MECH', 0, 0),
            Control('CALLS MECH', 'round pushbutton', 'springs back', '', '', 'round pushbutton'),
        ),
        (
            PushButton('RAT MAN ON', 0, 0, guard='red'),
            Control('RAT MAN ON', 'round pushbutton', 'springs back', 'red', '', 'round pushbutton'),
        ),
        (
            FlipSwitch('BEACON', 0, 0),
            Control('BEACON', 'toggle switch', '2', '', '', 'toggle switch, 2 positions'),
        ),
        (
            FlipSwitch('MAN V/S CTL', 0, 0, positions=3, momentary=True),
            Control(
                'MAN V/S CTL',
                'toggle switch',
                '3, springs back to the middle',
                '',
                '',
                'toggle switch, 3 positions, springs back to the middle',
            ),
        ),
        (
            RotarySelector('WIPER', 0, 0, positions=['OFF', 'SLOW', 'FAST']),
            Control('WIPER', 'rotary selector', '3: OFF, SLOW, FAST', '', '', 'rotary selector, 3 positions'),
        ),
        (
            Potentiometer('COCKPIT', 0, 0),
            Control('COCKPIT', 'knob, temperature', 'continuous', '', '', 'knob, temperature'),
        ),
        (
            Potentiometer('LDG ELEV', 0, 0, knob='ldg-elev'),
            Control('LDG ELEV', 'knob, ldg-elev', 'continuous', '', '', 'knob, ldg-elev'),
        ),
        (Label('PACK 1 LABEL', 0, 0, text='PACK 1'), None),
    ],
)
def test_controls_say_how_they_move(component: Component, expected: Control | None) -> None:
    assert control(component) == expected


def test_a_guard_has_a_known_colour() -> None:
    with pytest.raises(ValueError, match='IDG 1: a guard is red, black or clear, not pink'):
        KorrySwitch('IDG 1', 0, 0, guard='pink')
