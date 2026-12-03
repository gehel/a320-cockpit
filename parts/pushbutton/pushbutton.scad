// A round pushbutton for the panels, as the A320's TEST, CALLS or RAIN RPLNT: a printed plunger and
// guide on the boards' `a320:PushButton_6mm_Plunger` footprint, a 6 x 6 mm tactile switch.
//
// - The plunger goes through the faceplate's round hole. Its shoulder, under the faceplate, keeps it
//   in; its stem reaches down to the switch's actuator, `plunger_gap` above it at rest, so it never
//   holds the switch down. Mounted overhead, its weight keeps it out against the faceplate. Print it
//   standing on its stem: the shoulder's underside is a 45° cone, and it needs no supports.
// - The guide is a tube around the switch, standing on the board, up to just under the faceplate.
//   The plunger's shoulder slides in its bore. Its bottom fits over the switch's body, notched over
//   its legs, which locate it; the faceplate keeps it on the board. Print it as it stands: it needs
//   no supports.
//
// Assemble: solder the switch; put the guide over it, the plunger in the guide, and fit the faceplate.
//
// Open this file to see the pushbutton assembled on its board, behind a piece of faceplate. Pick a
// part to print in the Customizer, or on the command line (`make parts` renders them all):
//   openscad --hardwarnings --backend=manifold -D 'part="plunger"' -o pushbutton-plunger.stl pushbutton.scad
//
// Coordinates in mm: origin at the footprint's center on the board's front, z up. The faceplate's
// dimensions (board_gap, pushbutton_dia, tolerance, backplate_thickness) come from panels.scad.

/* [Show] */
// The assembly, or a part as printed
part = "assembly";  // [assembly, plunger, guide]
// The assembly's plunger, this far in (up to plunger_gap + tact_travel)
pushed = 0;  // [0:0.05:0.55]
// Cut the assembly in half, to see inside
section = true;

/* [Board] */
pcb_thickness = 1.6;

/* [Tactile switch] */
// Omron B3F-1000, as its datasheet draws it
tact_body = 6;  // square
tact_body_height = 3.5;
tact_height = 4.3;  // the actuator's top, released (± 0.2)
tact_actuator_dia = 3.5;
tact_travel = 0.25;
tact_leg_x = 3.25;  // the legs: 6.5 mm apart across x, 4.5 mm along y, as the footprint's pads
tact_leg_y = 2.25;
tact_legs_span = 7.7;  // across the legs where they bend, at the board (± 0.5)

/* [Plunger] */
plunger_clearance = 0.2;  // each side, in the faceplate's hole and in the guide
plunger_protrusion = 2.5;  // its face above the faceplate's front, at rest
plunger_gap = 0.3;  // its bottom above the actuator, at rest: the switch's tolerance, and some play
plunger_stem = 4;  // down to the actuator
shoulder = 1.5;  // past the faceplate's hole, each side
shoulder_height = 1.2;
face_chamfer = 0.5;

/* [Guide] */
guide_wall = 1.2;
guide_clearance = 0.1;  // under the faceplate
body_clearance = 0.2;  // around the switch's body, each side
leg_notch = 1.4;  // over each pair of legs, along y
footprint_outline = 13.2;  // the guide's outline on the footprint's silkscreen

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

// The plunger: its face through the faceplate's hole, its shoulder against the faceplate's back at
// rest, and its stem down to the actuator. Heights from the board's front, at rest.
hole = pushbutton_dia + tolerance;
cap = hole - 2 * plunger_clearance;
cap_top = board_gap + backplate_thickness + plunger_protrusion;
shoulder_dia = hole + 2 * shoulder;
shoulder_top = board_gap;
shoulder_bottom = board_gap - shoulder_height;
cone_bottom = shoulder_bottom - (shoulder_dia - plunger_stem) / 2;  // the shoulder's 45° underside
plunger_bottom = tact_height + plunger_gap;
plunger_height = cap_top - plunger_bottom;

// The guide: a tube around the plunger's shoulder, its bottom over the switch's body and legs
guide_height = board_gap - guide_clearance;
guide_bore = shoulder_dia + 2 * plunger_clearance;
guide_dia = guide_bore + 2 * guide_wall;
pocket = tact_body + 2 * body_clearance;
pocket_height = tact_body_height + body_clearance;
notch_length = tact_legs_span + 0.5 + 2 * body_clearance;

assert(cone_bottom - plunger_bottom >= 1, "the stem is too short: the switch is too tall for board_gap");
assert(cone_bottom - plunger_gap - tact_travel >= pocket_height, "the shoulder reaches down to the switch's body");
assert(plunger_stem >= tact_actuator_dia, "the stem is narrower than the actuator");
assert(plunger_stem < guide_bore - 1, "the stem fills the guide");
assert(cap >= 3, "the plunger's face is too small");
assert(shoulder_bottom < guide_height, "the shoulder is above the guide: nothing guides the plunger");
assert(notch_length / 2 <= guide_bore / 2, "the notches over the legs break through the guide");
assert(norm([pocket / 2, pocket / 2]) <= guide_bore / 2, "the switch's body doesn't fit in the guide's bore");
assert(guide_dia <= footprint_outline, "the guide is larger than the footprint's outline");

// The plunger, its bottom at z = 0: as printed, on its stem
module plunger() {
    color("#333") rotate_extrude() polygon([
        [0, 0],
        [plunger_stem / 2, 0],
        [plunger_stem / 2, cone_bottom - plunger_bottom],
        [shoulder_dia / 2, shoulder_bottom - plunger_bottom],
        [shoulder_dia / 2, shoulder_top - plunger_bottom],
        [cap / 2, shoulder_top - plunger_bottom],
        [cap / 2, plunger_height - face_chamfer],
        [cap / 2 - face_chamfer, plunger_height],
        [0, plunger_height],
    ]);
}

// The guide, on the board: as printed
module guide() {
    color("#222") difference() {
        cylinder(h=guide_height, d=guide_dia);
        translate([0, 0, pocket_height]) cylinder(h=guide_height, d=guide_bore);
        // Over the switch's body, and notched over its legs
        translate([0, 0, -0.01]) linear_extrude(pocket_height + 0.02) {
            square(pocket, center=true);
            for (y = [-tact_leg_y, tact_leg_y]) translate([0, y]) square([notch_length, leg_notch], center=true);
        }
    }
}

// --- The rest of the assembly, to check the fit

module board(size=20) {
    color("green") translate([-size / 2, -size / 2, -pcb_thickness]) cube([size, size, pcb_thickness]);
}

// The switch, its actuator `pushed` mm in
module tactile_switch(pushed=0) {
    color("#ddd") translate([0, 0, tact_body_height / 2]) cube([tact_body, tact_body, tact_body_height], center=true);
    color("#36c") translate([0, 0, tact_body_height - 0.01])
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

// Everything at rest, the plunger `pushed` mm in; `section` cuts it in half along y
module assembly(pushed=0, section=false) {
    intersection() {
        union() {
            board();
            tactile_switch(max(0, pushed - plunger_gap));
            guide();
            translate([0, 0, plunger_bottom - pushed]) plunger();
            faceplate();
        }
        if (section) translate([0, -50, -50]) cube(100);
    }
}

assert(part == "assembly" || part == "plunger" || part == "guide", str("no such part: ", part));
if (part == "plunger")
    plunger();
else if (part == "guide")
    guide();
else
    assembly(pushed=pushed, section=section);
