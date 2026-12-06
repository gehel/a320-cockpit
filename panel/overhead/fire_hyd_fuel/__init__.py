"""FIRE, HYD and FUEL: the top of the overhead panel's center column, stacked into one 310 mm wide panel.

Each section is laid out like its reference picture on aviationhunt.com
(a320-fire-control-panel, a320-hydraulic-control-panel, a320-fuel-control-panel),
scaled to the panel's width: positions are picture pixels, converted by the
section's `at` function. The green synoptics are drawn with raised lines. The
FIRE pushbuttons are FirePushButtons, wide Korrys under red guards, the FIRE
TESTs small round PushButtons, and RAT MAN ON a guarded one, in a square
housing (msfs-fire-elec-covers-up.png).
"""

from collections.abc import Callable

from panel.commons import (
    WHITE,
    Arc,
    Arrow,
    Component,
    FirePushButton,
    KorrySwitch,
    Label,
    Line,
    Polyline,
    PushButton,
)
from panel.commons.electronics import Backlight
from panel.commons.panel import Panel
from panel.overhead.center import side_names

Point = tuple[float, float]

# Section heights, from the pictures' sizes (840 x 190, 840 x 178 and 875 x 190 px)
FUEL_HEIGHT = 190 * 310 / 875
HYD_HEIGHT = 178 * 310 / 840
FIRE_HEIGHT = 190 * 310 / 840

panel_x = 310
panel_y = round(FUEL_HEIGHT + HYD_HEIGHT + FIRE_HEIGHT)


def section(width: float, height: float, base: float) -> Callable[[float, float], Point]:
    """Converts a section picture's pixels to panel millimetres."""
    scale = 310 / width

    def at(px: float, py: float) -> Point:
        return round(px * scale, 1), round(base + (height - py) * scale, 1)

    return at


fire = section(840, 190, FUEL_HEIGHT + HYD_HEIGHT)
hyd = section(840, 178, FUEL_HEIGHT)
fuel = section(875, 190, 0)

FAULT_OFF = ('FAULT', 'OFF')
AGENT = ('SQUIB', 'DISCH')


def korry(
    at: Callable[[float, float], Point],
    id: str,
    px: float,
    py: float,
    legends,
    label: str | None,
    ly: float,
    momentary: bool = False,
    guard: str | None = None,
):
    """A Korry switch, and its label at `ly` in the picture."""
    parts: list[Component] = [KorrySwitch(id, *at(px, py), legends=legends, momentary=momentary, guard=guard)]
    if label:
        parts.append(Label(f'{id} LABEL', *at(px, ly), text=label))
    return parts


def test(id: str, px: float, py: float, ly: float) -> list[Component]:
    """A FIRE TEST pushbutton, small and round, and its label at `ly` in the picture."""
    return [PushButton(id, *fire(px, py), small=True), Label(f'{id} LABEL', *fire(px, ly), text='TEST')]


def box(at: Callable[[float, float], Point], id: str, px: float, py: float, width: float, height: float = 20):
    left, right, top, bottom = px - width / 2, px + width / 2, py - height / 2, py + height / 2
    return [
        Polyline(f'{id} BOX', [at(left, bottom), at(right, bottom), at(right, top), at(left, top)], closed=True),
        Label(f'{id} BOX LABEL', *at(px, py), text=id),
    ]


def bracket(at: Callable[[float, float], Point], id: str, left: float, right: float, py: float, depth: float = 6):
    """A bracket over a label, its ends turned down."""
    return Polyline(id, [at(left, py + depth), at(left, py), at(right, py), at(right, py + depth)])


def feed(at: Callable[[float, float], Point], id: str, px: float, start: float, box_bottom: float) -> list[Component]:
    """An arrow up into a box."""
    return [
        Arrow(f'{id} ARROW', at(px, start), at(px, box_bottom + 4)),
        Line(f'{id} END', at(px, box_bottom + 4), at(px, box_bottom)),
    ]


components: list[Component] = [
    # Section separators
    Line('FIRE SEPARATOR', (5, round(FUEL_HEIGHT + HYD_HEIGHT, 1)), (305, round(FUEL_HEIGHT + HYD_HEIGHT, 1))),
    Line('HYD SEPARATOR', (5, round(FUEL_HEIGHT, 1)), (305, round(FUEL_HEIGHT, 1))),
    # FIRE
    *side_names('FIRE', fire(20, 95), fire(815, 95)),
    Line('ENG 1 SEPARATOR', fire(334, 15), fire(334, 170)),
    Line('ENG 2 SEPARATOR', fire(507, 15), fire(507, 170)),
    Label('ENG 1', *fire(177, 42), text='ENG 1', size=5.8),
    *korry(fire, 'ENG 1 AGENT 1', 62, 78, AGENT, 'AGENT 1', 37, momentary=True),
    FirePushButton('ENG 1 FIRE', *fire(177, 115)),
    *korry(fire, 'ENG 1 AGENT 2', 293, 78, AGENT, 'AGENT 2', 37, momentary=True),
    *test('ENG 1 TEST', 62, 143, 112),
    Label('APU', *fire(422, 18), text='APU', size=5.8),
    FirePushButton('APU FIRE', *fire(422, 75)),
    *korry(fire, 'APU AGENT', 370, 154, AGENT, None, 0, momentary=True),
    Label('APU AGENT LABEL', *fire(428, 168), text='AGENT'),
    *test('APU TEST', 483, 154, 123),
    Label('ENG 2', *fire(663, 42), text='ENG 2', size=5.8),
    *korry(fire, 'ENG 2 AGENT 1', 542, 78, AGENT, 'AGENT 1', 37, momentary=True),
    FirePushButton('ENG 2 FIRE', *fire(663, 115)),
    *korry(fire, 'ENG 2 AGENT 2', 775, 78, AGENT, 'AGENT 2', 37, momentary=True),
    *test('ENG 2 TEST', 775, 143, 112),
    # HYD
    *side_names('HYD', hyd(22, 115), hyd(814, 115)),
    *box(hyd, 'GREEN', 173, 21, 58, 19),
    *box(hyd, 'BLUE', 422, 21, 58, 19),
    *box(hyd, 'YELLOW', 665, 21, 58, 19),
    *korry(hyd, 'ENG 1 PUMP', 172, 135, FAULT_OFF, 'ENG 1 PUMP', 97),
    bracket(hyd, 'ENG 1 PUMP BRACKET', 133, 211, 90),
    *feed(hyd, 'GREEN', 173, 90, 31),
    PushButton('RAT MAN ON', *hyd(293, 145), guard='red'),
    Label('RAT MAN ON LABEL', *hyd(293, 67), text='RAT MAN ON'),
    Polyline('RAT MAN ON BRACKET', [hyd(338, 57), hyd(343, 57), hyd(343, 75), hyd(338, 75)]),
    Arrow('RAT MAN ON ARROW', hyd(343, 66), hyd(382, 66)),
    Line('RAT MAN ON LINE', hyd(382, 66), hyd(422, 66)),
    *korry(hyd, 'BLUE ELEC PUMP', 425, 135, FAULT_OFF, 'ELEC PUMP', 86, guard='clear'),
    bracket(hyd, 'BLUE ELEC PUMP BRACKET', 389, 461, 80),
    Label('BLUE ELEC PUMP AUTO', *hyd(475, 130), text='AUTO', direction='ttb'),  # past its guard's block
    *feed(hyd, 'BLUE', 422, 80, 31),
    *korry(hyd, 'PTU', 545, 100, FAULT_OFF, None, 0),
    Label('PTU AUTO', *hyd(584, 100), text='AUTO', direction='ttb'),
    Label('PTU LABEL', *hyd(542, 49), text='PTU'),
    Polyline('PTU BRACKET LEFT', [hyd(531, 40), hyd(527, 40), hyd(527, 58), hyd(531, 58)]),
    Polyline('PTU BRACKET RIGHT', [hyd(553, 40), hyd(557, 40), hyd(557, 58), hyd(553, 58)]),
    Arrow('PTU TO BLUE', hyd(527, 49), hyd(480, 49)),
    Line('PTU TO BLUE LINE', hyd(480, 49), hyd(435, 49)),
    Arc('PTU HOP', hyd(422, 49), round(13 * 310 / 840, 1), start=180, angle=180),
    Arrow('BLUE TO GREEN', hyd(409, 49), hyd(240, 49)),
    Line('BLUE TO GREEN LINE', hyd(240, 49), hyd(173, 49)),
    Arrow('PTU TO YELLOW', hyd(557, 49), hyd(612, 49)),
    Line('PTU TO YELLOW LINE', hyd(612, 49), hyd(665, 49)),
    *korry(hyd, 'ENG 2 PUMP', 667, 140, FAULT_OFF, 'ENG 2 PUMP', 97),
    bracket(hyd, 'ENG 2 PUMP BRACKET', 628, 706, 90),
    *feed(hyd, 'YELLOW', 665, 90, 31),
    # Its ON light is white in msfs-overhead-lights.png
    *korry(hyd, 'YELLOW ELEC PUMP', 755, 120, ('FAULT', ('ON', WHITE)), 'ELEC PUMP', 88),
    bracket(hyd, 'YELLOW ELEC PUMP BRACKET', 719, 791, 81),
    Line('YELLOW ELEC PUMP LINE', hyd(750, 81), hyd(750, 59)),
    Arrow('YELLOW ELEC PUMP ARROW', hyd(750, 59), hyd(703, 59)),
    Line('YELLOW ELEC PUMP END', hyd(703, 59), hyd(665, 59)),
    # FUEL
    *side_names('FUEL', fuel(20, 65), fuel(850, 65)),
    *box(fuel, 'ENG 1', 178, 23, 53),
    *box(fuel, 'APU', 350, 23, 50),
    *box(fuel, 'ENG 2', 694, 23, 53),
    *korry(fuel, 'X FEED', 441, 50, ('OPEN', ('ON', WHITE)), 'X FEED', 9),
    Line('X FEED LEFT', fuel(178, 52), fuel(441 - 18.3, 52)),
    Line('X FEED RIGHT', fuel(441 + 18.3, 52), fuel(694, 52)),
    *feed(fuel, 'ENG 1', 178, 82, 33),
    *feed(fuel, 'APU', 350, 52, 33),
    *feed(fuel, 'ENG 2', 694, 82, 33),
    bracket(fuel, 'L TK PUMPS BRACKET', 102, 252, 82, 25),
    Label('L TK PUMPS', *fuel(176, 91), text='L TK PUMPS'),
    *korry(fuel, 'L TK PUMP 1', 136, 145, FAULT_OFF, '1', 104),
    *korry(fuel, 'L TK PUMP 2', 216, 145, FAULT_OFF, '2', 104),
    Polyline('CTR TK BRACKET LEFT', [fuel(303, 117), fuel(303, 87), fuel(332, 87)]),
    Line('CTR TK BRACKET', fuel(383, 87), fuel(500, 87)),
    Polyline('CTR TK BRACKET RIGHT', [fuel(563, 87), fuel(572, 87), fuel(572, 117)]),
    Label('CTR TK L', *fuel(357, 87), text='CTR TK'),
    Label('CTR TK R', *fuel(531, 87), text='CTR TK'),
    Arrow('CTR TK TO L TK', fuel(303, 99), fuel(270, 99)),
    Line('CTR TK TO L TK LINE', fuel(270, 99), fuel(252, 99)),
    Arrow('CTR TK TO R TK', fuel(572, 99), fuel(600, 99)),
    Line('CTR TK TO R TK LINE', fuel(600, 99), fuel(618, 99)),
    *korry(fuel, 'CTR TK L XFR', 357, 145, FAULT_OFF, 'L XFR', 104),
    *korry(fuel, 'MODE SEL', 441, 145, ('FAULT', 'MAN'), 'MODE SEL', 104),
    *korry(fuel, 'CTR TK R XFR', 526, 145, FAULT_OFF, 'R XFR', 104),
    bracket(fuel, 'R TK PUMPS BRACKET', 618, 768, 82, 25),
    Label('R TK PUMPS', *fuel(696, 91), text='R TK PUMPS'),
    *korry(fuel, 'R TK PUMP 1', 654, 145, FAULT_OFF, '1', 104),
    *korry(fuel, 'R TK PUMP 2', 734, 145, FAULT_OFF, '2', 104),
]

PANEL = Panel(
    project='a320-overhead-fire-hyd-fuel',
    title='A320 overhead FIRE, HYD and FUEL panel',
    module=__name__,
    width=panel_x,
    height=panel_y,
    components=components,
    backlight=Backlight(),
)
