// The pots' knobs, after the A320's: the zone and cargo temperature selectors' (COCKPIT, FWD CABIN, AFT CABIN, CARGO
// HEAT AFT), LDG ELEV's, and the integral lighting dimmer's (OVHD INTEG LT). Each is a round skirt under its grip,
// as on the A320's overhead (panel/overhead/screenshots/msfs-overhead.png):
//
// - temperature: a bar across the skirt, narrowing to its pointer, which reaches out past the skirt toward the
//   scale, its top sloping down to it;
// - ldg-elev: a straight bar from edge to edge of a wider skirt, square at its ends;
// - integ-lt: a round grip, fluted all around.
//
// A line marks the pointer: a groove along the grip's top, from the axis, and down to the skirt, to paint black.
//
// The knob pushes onto its pot's shaft, a Same Sky PT01-D130D-B103's, as its datasheet (PT01 series) draws it:
// 6 mm, its D flat 4.5 mm across along its last 12 mm, its end 30 mm off the board, 12 mm past the faceplate's
// front. The bore keys on the flat, and its ceiling stands on the shaft's end, which holds the knob `knob_gap` off
// the faceplate, over its markings.
//
// The bore also turns the knob the right way. Seen from the front, the PT01 turns 280° clockwise from its stop,
// where its flat faces 40° clockwise of the side away from its terminals: halfway, the flat faces its terminals.
// The boards have the terminals above the shaft, toward the top of the panel (tests/test_panels.py checks). So a
// pointer over the flat (`<knob>_pointer` = 0) stands straight up halfway, on the middle of the arc that
// pot_outline() draws, as the temperature and dimmer knobs' do. LDG ELEV's stands `ldg_elev_pointer` clockwise of
// the flat: on AUTO, straight up, at the pot's counterclockwise stop, where the MobiFlight configuration reads AUTO
// (panel/overhead/lights/fenix.py). The datasheet gives the stop's angle within 10°: a pointer may stand that far off.
//
// Print a knob as it stands, on its skirt, in light grey: it needs no supports. Paint its line black. It should
// take a firm push onto the shaft: if it is loose, raise `bore_fit` a little less. Don't glue it: it comes off for
// the faceplate to.
//
// Assemble: once the faceplate is on its board, push each knob onto its pot's shaft, its pointer as the flat lets
// it, until it stops on the shaft's end.
//
// Open this file to see a knob on its pot, behind a piece of faceplate, and turn it. Pick a part to print in the
// Customizer, or on the command line (`make parts` renders them all):
//   openscad --hardwarnings --backend=manifold -D 'part="temperature"' -o knob-temperature.stl knob.scad
//
// Coordinates in mm: origin at the shaft's axis on the board's front, z up, y toward the top of the panel, where
// the pot's terminals are. The faceplate's dimensions (board_gap, backplate_thickness, outline_height, and the
// scale's: pot_dia_big, outline_distance, outline_width) come from panels.scad.

/* [Show] */
// The assembly, or a knob as printed
part = "assembly";  // [assembly, temperature, ldg-elev, integ-lt]
// The assembly's knob
knob = "temperature";  // [temperature, ldg-elev, integ-lt]
// The assembly's pot, turned this far clockwise from the middle of its travel
turn = 0;  // [-140:5:140]
// Cut the assembly in half, to see inside
section = false;

/* [Board] */
pcb_thickness = 1.6;

/* [Pot] */
// Same Sky PT01-D130D-B103: vertical, without a bushing, its shaft D cut, 30 mm from the board
shaft_dia = 6;  // (+0, -0.1)
shaft_flat = 4.5;  // across its flat
shaft_length = 30;  // its end, above the board (± 0.5)
flat_length = 12;  // back from its end (± 0.3)
pot_turn = 280;  // (± 5)
pot_body = [10, 11, 6.8];  // its body, the shaft's sleeve on top
pot_terminals = 7;  // its terminals, above the shaft, 2.5 mm apart

/* [Knob] */
knob_gap = 1.5;  // its bottom, above the faceplate's front: over the markings, whatever the shaft's tolerance
bore_fit = 0.1;  // added to the shaft's diameter and across its flat: printed holes come out smaller
roof = 1.5;  // over the shaft's end
wall = 1.2;  // around the bore, at least: the grip takes a hub as thick
vent = 0.5;  // the groove down the bore's round side, square: it lets the air out
line_width = 0.8;  // the pointer's line, a groove to paint
line_depth = 0.5;
chamfer = 0.5;  // the top edges of the skirt and the grip

/* [Pointers] */
// Each knob's pointer, degrees clockwise from its bore's flat
temperature_pointer = 0;
ldg_elev_pointer = 140;  // half the pot's turn
integ_lt_pointer = 0;

/* [Temperature knob] */
temperature_skirt = 14.5;  // diameter
temperature_skirt_height = 2.5;
temperature_tail = 9.6;  // the bar's width at its tail, round, just inside the skirt
temperature_tip = 4.4;  // and at its pointer
temperature_reach = 8.2;  // the pointer's end, from the axis
temperature_tip_height = 6;  // the pointer's top at its end, above the knob's bottom
temperature_slope = 3;  // where the bar's top starts sloping down to its end, from the axis

/* [LDG ELEV knob] */
ldg_elev_skirt = 16;
ldg_elev_skirt_height = 2.5;
ldg_elev_bar = 8.6;  // wide, about half the skirt
ldg_elev_bar_length = 14;  // its ends' rounded corners on the skirt's edge
ldg_elev_bar_corner = 0.6;

/* [INTEG LT knob] */
integ_lt_skirt = 15;
integ_lt_skirt_height = 2;
integ_lt_grip = 11;  // diameter
integ_lt_flutes = 12;
integ_lt_flute = 1.6;  // each flute's diameter: its axis integ_lt_flute_out past the grip's side
integ_lt_flute_out = 0.2;

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

KNOBS = ["temperature", "ldg-elev", "integ-lt"];

// Heights from the board's front
front = board_gap + backplate_thickness;  // the faceplate's
bottom = front + knob_gap;  // the knob's, its bore's ceiling on the shaft's end
height = shaft_length + roof - bottom;  // the knob's top, above its bottom
bore_depth = shaft_length - bottom;
bore_dia = shaft_dia + bore_fit;
flat_y = shaft_flat - shaft_dia / 2 + bore_fit / 2;  // the bore's flat, from the axis, facing +y
scale_r = pot_dia_big / 2 + outline_distance - outline_width / 2;  // inside pot_outline()'s arc
hub = bore_dia + 2 * wall;

assert(shaft_length - flat_length <= bottom - 0.8, "the shaft's flat starts too high: the bore would sit on its round part");
assert(knob_gap - 0.5 >= outline_height + 0.2, "the knob may rub on the faceplate's markings");
assert(temperature_reach <= scale_r - 0.3, "the temperature knob's pointer reaches the scale");
assert(max(temperature_skirt, ldg_elev_skirt, integ_lt_skirt) / 2 <= scale_r - 0.5, "a skirt covers the scale");
assert(temperature_tip_height >= temperature_skirt_height + 2, "the temperature knob's pointer is too thin at its end");
assert(ldg_elev_bar >= hub, "the LDG ELEV knob's bar is too narrow for its bore");
assert(integ_lt_grip - 2 * (integ_lt_flute / 2 - integ_lt_flute_out) >= hub, "the INTEG LT knob's flutes reach its bore");
assert(norm([ldg_elev_bar, ldg_elev_bar_length] / 2 - [1, 1] * ldg_elev_bar_corner) + ldg_elev_bar_corner <= ldg_elev_skirt / 2,
    "the LDG ELEV knob's bar overhangs its skirt");

function pointer(type) = type == "temperature" ? temperature_pointer : type == "ldg-elev" ? ldg_elev_pointer : integ_lt_pointer;
function skirt_dia(type) = type == "temperature" ? temperature_skirt : type == "ldg-elev" ? ldg_elev_skirt : integ_lt_skirt;
function skirt_height(type) =
    type == "temperature" ? temperature_skirt_height : type == "ldg-elev" ? ldg_elev_skirt_height : integ_lt_skirt_height;

// A 2D shape in the y-z plane, extruded across x, `width` wide
module across(width) {
    rotate([90, 0, 90]) linear_extrude(width, center=true) children();
}

// A 2D shape in the x-z plane, extruded along y, `length` long
module along(length) {
    rotate([90, 0, 0]) linear_extrude(length, center=true) children();
}

// A disc, its top edge chamfered
module skirt(d, h) {
    rotate_extrude() polygon([[0, 0], [d / 2, 0], [d / 2, h - chamfer], [d / 2 - chamfer, h], [0, h]]);
}

// --- The temperature knob: the bar's side, its pointer at +y overhanging the skirt at 45° underneath
function temperature_profile() = let(r = temperature_skirt / 2) [
    [-r, 0], [r, 0],
    [temperature_reach, temperature_reach - r],
    [temperature_reach, temperature_tip_height],
    [temperature_slope, height],
    [-r, height],
];

module temperature_grip() {
    r = temperature_skirt / 2;
    corner = 0.4;
    intersection() {
        // From above: a round tail, narrowing to the pointer's square end, around the hub
        linear_extrude(height + 1) hull() {
            translate([0, -(r - corner - temperature_tail / 2)]) circle(d=temperature_tail);
            circle(d=hub);
            for (side = [-1, 1])
                translate([side * (temperature_tip / 2 - corner), temperature_reach - corner]) circle(r=corner);
        }
        across(temperature_skirt + 2) polygon(temperature_profile());
    }
}

// The line: the profile's skin along the axis, from the axis to the pointer's end, above the skirt. The skin stands
// out of the profile a little, so that it cuts clean through its surface
module temperature_line() {
    intersection() {
        across(line_width) difference() {
            offset(delta=0.1) polygon(temperature_profile());
            offset(delta=-line_depth) polygon(temperature_profile());
        }
        translate([-line_width, 0, temperature_skirt_height]) cube([2 * line_width, temperature_reach + 1, height]);
    }
}

// --- The LDG ELEV knob: a bar across the skirt, its top edges chamfered
function ldg_elev_profile() = let(l = ldg_elev_bar_length / 2) [
    [-l, 0], [l, 0], [l, height - chamfer], [l - chamfer, height], [-l + chamfer, height], [-l, height - chamfer],
];

module ldg_elev_grip() {
    w = ldg_elev_bar / 2;
    intersection() {
        linear_extrude(height + 1) offset(r=ldg_elev_bar_corner) offset(delta=-ldg_elev_bar_corner)
            square([ldg_elev_bar, ldg_elev_bar_length], center=true);
        across(ldg_elev_bar + 2) polygon(ldg_elev_profile());
        along(ldg_elev_bar_length + 2)
            polygon([[-w, 0], [w, 0], [w, height - chamfer], [w - chamfer, height], [-w + chamfer, height], [-w, height - chamfer]]);
    }
}

// The line: along the bar's top from the axis, down its end, and over the skirt's top to its edge
module ldg_elev_line() {
    l = ldg_elev_bar_length / 2;
    translate([-line_width / 2, 0, height - line_depth]) cube([line_width, l + 1, 1]);
    translate([-line_width / 2, l - line_depth, ldg_elev_skirt_height - line_depth]) cube([line_width, ldg_elev_skirt, height]);
}

// --- The INTEG LT knob: a round grip, a flute between each two lands, one land facing the pointer
module integ_lt_grip() {
    r = integ_lt_grip / 2;
    difference() {
        rotate_extrude() polygon([[0, 0], [r, 0], [r, height - chamfer], [r - chamfer, height], [0, height]]);
        for (i = [0:integ_lt_flutes - 1]) rotate((i + 0.5) * 360 / integ_lt_flutes)
            translate([0, r + integ_lt_flute_out, integ_lt_skirt_height]) cylinder(h=height, d=integ_lt_flute);
    }
}

// The line: across the top from the axis, down the land, and over the skirt's top to its edge
module integ_lt_line() {
    r = integ_lt_grip / 2;
    translate([-line_width / 2, 0, height - line_depth]) cube([line_width, r + 1, 1]);
    translate([-line_width / 2, r - line_depth, integ_lt_skirt_height - line_depth]) cube([line_width, integ_lt_skirt, height]);
}

// --- Any knob

module grip(type) {
    if (type == "temperature") temperature_grip();
    else if (type == "ldg-elev") ldg_elev_grip();
    else integ_lt_grip();
}

module line(type) {
    if (type == "temperature") temperature_line();
    else if (type == "ldg-elev") ldg_elev_line();
    else integ_lt_line();
}

// The knob's solid, before its line and bore: its pointer turned to its place from +y
module solid(type) {
    rotate(-pointer(type)) {
        skirt(skirt_dia(type), skirt_height(type));
        grip(type);
    }
}

// The shaft's D, its flat facing +y, a little larger: the bore's and the shaft's section
module d_shape(dia, flat) {
    intersection() {
        circle(d=dia);
        translate([-dia, -dia]) square([2 * dia, dia + flat]);
    }
}

// The bore, from the knob's bottom: its mouth chamfered, a vent down its round side
module bore() {
    translate([0, 0, -0.01]) {
        linear_extrude(bore_depth + 0.01) d_shape(bore_dia, flat_y);
        cylinder(h=0.5, d1=bore_dia + 1, d2=bore_dia);
        translate([-vent / 2, -bore_dia / 2 - vent / 2, 0]) cube([vent, vent, bore_depth + 0.01]);
    }
}

// A knob, its bottom at z = 0, its bore's flat facing +y
module knob(type) {
    color("#ddd") difference() {
        solid(type);
        rotate(-pointer(type)) line(type);
        bore();
    }
}

// Its line, painted
module paint(type) {
    color("#222") intersection() {
        solid(type);
        rotate(-pointer(type)) line(type);
    }
}

// --- The rest of the assembly, to check the fit

module board(size=40) {
    color("green") translate([-size / 2, -size / 2, -pcb_thickness]) cube([size, size, pcb_thickness]);
}

// The pot, turned `turn` degrees clockwise from the middle of its travel: its flat then faces its terminals, at +y
module pot(turn=0) {
    color("#222") translate([-pot_body[0] / 2, -pot_body[1] / 2, 0]) cube(pot_body);
    color("silver") for (x = [-2.5, 0, 2.5]) translate([x - 0.4, pot_terminals - 0.15, -3]) cube([0.8, 0.3, 4]);
    color("#333") rotate(-turn) {
        cylinder(h=shaft_length - flat_length, d=shaft_dia);
        translate([0, 0, shaft_length - flat_length]) linear_extrude(flat_length) d_shape(shaft_dia, shaft_flat - shaft_dia / 2);
    }
}

// The LDG ELEV dial, as the lights panel draws it (LDG_ELEV_SCALE): its title, AUTO straight up, then -2 to 14
// clockwise
module ldg_elev_dial(radius=16) {
    color("white") translate([0, 0, backplate_thickness]) linear_extrude(outline_height) {
        translate([0, radius + 4]) text("LDG ELEV", size=text_size, font=font, halign="center", valign="center");
        translate([0, radius]) text("AUTO", size=text_size, font=font, halign="center", valign="center");
        for (i = [0:8]) let(a = 57 - 33 * i) translate([radius * cos(a), radius * sin(a)])
            text(str(2 * i - 2), size=text_size, font=font, halign="center", valign="center");
    }
}

module faceplate(type, size=44) {
    translate([0, 0, board_gap]) {
        color("grey", 0.8) difference() {
            translate([-size / 2, -size / 2, 0]) cube([size, size, backplate_thickness]);
            pot_hole();
        }
        if (type == "ldg-elev") {
            pot_outline();
            ldg_elev_dial();
        } else if (type == "integ-lt") {
            pot_outline(text_top_1="OVHD INTEG LT", text_bottom_left="OFF", text_bottom_right="BRT");
        } else {
            pot_outline(text_bottom_left="COLD", text_bottom_right="HOT");
        }
    }
}

// Everything, the pot turned `turn` degrees clockwise from the middle of its travel; `section` cuts it in half
// along its axis, across x
module assembly(type, turn=0, section=false) {
    intersection() {
        union() {
            board();
            pot(turn);
            faceplate(type);
            translate([0, 0, bottom]) rotate(-turn) {
                knob(type);
                paint(type);
            }
        }
        if (section) translate([-100, -50, -50]) cube(100);
    }
}

function is_knob(type) = len([for (k = KNOBS) if (k == type) k]) == 1;

if (part == "assembly") {
    assert(is_knob(knob), str("no such knob: ", knob));
    assembly(knob, turn=turn, section=section);
} else {
    assert(is_knob(part), str("no such part: ", part));
    knob(part);
}
