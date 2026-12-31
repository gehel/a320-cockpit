// A round pushbutton for the panels, as the A320's TEST, CALLS or RAIN RPLNT: a printed cap on a 6 x 6 mm
// tactile switch with a tall actuator, on the boards' `Button_Switch_THT:SW_PUSH_6mm_H13mm` footprint
// (KiCad's, for a 13 mm one: the same holes).
//
// The switch's actuator, 15 mm above the board, reaches up to the faceplate's back. For another height,
// set `tact_height`: the cap is made for one. The cap is pressed onto it, and slides in the
// faceplate's round hole, which guides it: it needs no guide on the board. Its base, wider than the hole, stops
// against the faceplate's back, so that the cap can't come out: at rest it stays `base_gap` short of it, for the
// actuator's and the standoffs' tolerances, less than the socket's depth, so that the cap stays on the actuator. Its
// socket's ceiling sits on the actuator's top, so the cap's face stands `cap_protrusion` above the faceplate,
// within the actuator's height tolerance. A groove down the socket lets the air out as it goes on.
//
// Print the cap standing on its base: it needs no supports, the socket's ceiling is a short bridge. The socket
// should take a firm push; if it is loose on the actuator, a drop of glue holds it.
//
// Assemble: solder the switch; press the cap onto its actuator, then fit the faceplate over the caps: they
// don't go in from its front.
//
// Open this file to see the pushbutton assembled on its board, behind a piece of faceplate. Pick a part to
// print in the Customizer, or on the command line (`make parts` renders them all):
//   openscad --hardwarnings --backend=manifold -D 'part="cap"' -o pushbutton-cap.stl pushbutton.scad
//
// Coordinates in mm: origin at the switch's center on the board's front, z up. The faceplate's dimensions
// (board_gap, pushbutton_dia, tolerance, backplate_thickness) come from panels.scad.

/* [Show] */
// The assembly, or a part as printed
part = "assembly";  // [assembly, cap]
// The assembly's cap, this far in (up to tact_travel)
pushed = 0;  // [0:0.05:0.25]
// Cut the assembly in half, to see inside
section = true;

/* [Board] */
pcb_thickness = 1.6;

/* [Tactile switch] */
// Same Sky TS02-66-150-BK-260-LCR-D, as its datasheet (TS02 series) draws it
tact_body = 6;  // square
tact_body_height = 3.45;  // the metal cover's top
tact_height = 15;  // the actuator's top, above the board, not above the switch's body (± 0.2): 150 in the part number
tact_actuator_dia = 3.5;
tact_travel = 0.25;  // (0.15 to 0.35)
tact_leg_x = 3.25;  // the pins: 6.5 mm apart across x, 4.5 mm along y, as the footprint's pads
tact_leg_y = 2.25;

/* [Cap] */
cap_clearance = 0.2;  // each side, in the faceplate's hole
cap_protrusion = 2.5;  // its face above the faceplate's front, at rest
socket_depth = 4;  // over the actuator's top
socket_fit = 0.05;  // added to the actuator's diameter: printed holes come out smaller
vent = 0.5;  // the groove down the socket's side, square
face_chamfer = 0.5;
base_dia = 10;  // wider than the faceplate's hole, which it can't pass
base_gap = 0.5;  // between the base and the faceplate's back, at rest

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

// Heights from the board's front, at rest
hole = pushbutton_dia + tolerance;
cap_dia = hole - 2 * cap_clearance;
cap_top = board_gap + backplate_thickness + cap_protrusion;
cap_bottom = tact_height - socket_depth;
cap_height = cap_top - cap_bottom;
socket_dia = tact_actuator_dia + socket_fit;
base_height = board_gap - base_gap - cap_bottom;  // a flat disc, up to base_gap from the faceplate's back

assert(cap_bottom <= board_gap - 1, "the cap's bottom is in the faceplate's hole: the faceplate doesn't guide it all along");
assert(cap_bottom - tact_travel >= tact_body_height + 1, "the cap reaches down to the switch's body");
assert(cap_top - tact_height >= 1.5, "the cap's head over the actuator is too thin: is the actuator too tall?");
assert(cap_dia - socket_dia >= 2, "the cap's wall around the actuator is too thin");
assert(base_dia >= hole + 2, "the cap's base is too narrow for the faceplate to hold it");
assert(base_height >= 1, "the cap's base is too thin");
assert(base_gap >= 0.3, "the cap's base may press on the faceplate: the actuator is up to 0.2 mm taller");
assert(base_gap + tact_travel <= socket_depth - 1, "the cap can come off the actuator before its base stops it");
assert(cap_protrusion > tact_travel, "pushed, the cap would go into the faceplate");

// The cap, its bottom at z = 0, socket down
module cap() {
    color("#333") difference() {
        rotate_extrude() polygon([
            [0, 0],
            [base_dia / 2, 0],
            [base_dia / 2, base_height],
            [cap_dia / 2, base_height],
            [cap_dia / 2, cap_height - face_chamfer],
            [cap_dia / 2 - face_chamfer, cap_height],
            [0, cap_height],
        ]);
        // The socket, its mouth chamfered to start it on the actuator, and the groove that vents it
        translate([0, 0, -0.01]) {
            cylinder(h=socket_depth + 0.01, d=socket_dia);
            cylinder(h=0.5, d1=socket_dia + 1, d2=socket_dia);
            translate([socket_dia / 2 - vent / 2, -vent / 2, 0]) cube([vent, vent, socket_depth + 0.01]);
        }
    }
}

// --- The rest of the assembly, to check the fit

module board(size=20) {
    color("green") translate([-size / 2, -size / 2, -pcb_thickness]) cube([size, size, pcb_thickness]);
}

// The switch, its actuator `pushed` mm in
module tactile_switch(pushed=0) {
    color("#222") translate([0, 0, tact_body_height / 2]) cube([tact_body, tact_body, tact_body_height], center=true);
    color("#111") translate([0, 0, tact_body_height - 0.01])
        cylinder(h=tact_height - tact_body_height - pushed + 0.01, d=tact_actuator_dia);
    color("silver") for (x = [-tact_leg_x, tact_leg_x], y = [-tact_leg_y, tact_leg_y])
        translate([x, y, -1]) cube([0.3, 0.7, 2], center=true);
}

module faceplate(size=20) {
    translate([0, 0, board_gap]) {
        color("grey", 0.6) difference() {
            translate([-size / 2, -size / 2, 0]) cube([size, size, backplate_thickness]);
            pushbutton_hole();
        }
        pushbutton_outline();
    }
}

// Everything at rest, the cap `pushed` mm in; `section` cuts it in half along y
module assembly(pushed=0, section=false) {
    intersection() {
        union() {
            board();
            tactile_switch(pushed);
            translate([0, 0, cap_bottom - pushed]) cap();
            faceplate();
        }
        if (section) translate([0, -50, -50]) cube(100);
    }
}

assert(part == "assembly" || part == "cap", str("no such part: ", part));
if (part == "cap")
    // On its base, as it stands
    cap();
else
    assembly(pushed=pushed, section=section);
