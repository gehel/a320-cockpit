// A spacer under a display's 7-segment digits (0.39", Kingbright SC39-11 or the same package), which raises them off
// the board, closer to the faceplate's window: one block for the display's digits, which also lines them up.
//
// - It is as tall as the digits' leads allow: their length, less the board's thickness and what must stick out of
//   its back to solder (lead_protrusion). For another board or other leads, set `pcb_thickness` and `lead_length`.
// - Each digit's two rows of leads go through a slot each, rather than a hole each, which would print too small.
// - Print it as it stands on the board: it needs no supports.
//
// Assemble: stand the spacer on the board's front, either way round, put the digits' leads through it and the
// board, press the digits down flat, and solder them from the back.
//
// Open this file to see the digits on their board, behind a piece of faceplate. Pick the part to print in the
// Customizer, or on the command line (`make parts` renders it):
//   openscad --hardwarnings --backend=manifold -D 'part="spacer"' -o digit-spacer.stl digit-spacer.scad
//
// Coordinates in mm: origin at the display's center on the board's front, z up. The digits' pitch
// (display_digit_pitch), board_gap and the faceplate's window come from panels.scad.

/* [Show] */
// The assembly, or the part as printed
part = "assembly";  // [assembly, spacer]
// Cut the assembly in half, to see inside
section = true;

/* [Board] */
pcb_thickness = 1;

/* [Digits] */
digits = 3;
lead_length = 6;  // below the digit's body
lead_protrusion = 1;  // out of the board's back, to solder
lead_row_x = 3.81;  // the two rows of leads, either side of the digit's center
lead_row_length = 10.16;  // from a row's first lead to its last
digit_width = 10;
digit_length = 13;
digit_height = 7;

/* [Spacer] */
slot = 1.1;  // across: the leads are about 0.5 mm wide
side_gap = 0.1;  // short of the digits' pitch, to stay inside their outline on the board

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

spacer_height = lead_length - pcb_thickness - lead_protrusion;
spacer_width = digits * display_digit_pitch - side_gap;

assert(part == "assembly" || part == "spacer", str("no such part: ", part));
assert(spacer_height >= 1, "the leads are too short for a spacer");
assert(spacer_height + digit_height <= board_gap - 0.5, "the digits touch the faceplate");
assert(spacer_width / 2 - (digits - 1) / 2 * display_digit_pitch - lead_row_x - slot / 2 >= 0.8,
    "the wall beside the leads is too thin");
assert((digit_length - lead_row_length - slot) / 2 >= 0.8, "the wall at the slots' ends is too thin");

// Each digit's center along x
function digit_x() = [for (i = [0:digits - 1]) (i - (digits - 1) / 2) * display_digit_pitch];

module spacer() {
    color("#333") linear_extrude(spacer_height) difference() {
        square([spacer_width, digit_length], center=true);
        for (x = digit_x(), row = [-lead_row_x, lead_row_x]) translate([x + row, 0])
            square([slot, lead_row_length + slot], center=true);
    }
}

// --- The rest of the assembly, to check the fit

module board() {
    color("green") translate([0, 0, -pcb_thickness / 2]) difference() {
        cube([spacer_width + 10, digit_length + 10, pcb_thickness], center=true);
        leads(d=1);
    }
}

module leads(d) {
    for (x = digit_x(), row = [-lead_row_x, lead_row_x], i = [-2:2])
        translate([x + row, i * lead_row_length / 4, 0]) cylinder(h=20, d=d, center=true);
}

module display() {
    for (x = digit_x()) translate([x, 0, spacer_height + digit_height / 2])
        color("white") cube([digit_width, digit_length, digit_height], center=true);
    color("silver") intersection() {
        leads(d=0.5);
        translate([-100, -100, spacer_height - lead_length]) cube([200, 200, lead_length]);
    }
}

module faceplate() {
    color("grey", 0.6) translate([0, 0, board_gap]) difference() {
        translate([-spacer_width / 2 - 5, -digit_length / 2 - 5, 0])
            cube([spacer_width + 10, digit_length + 10, backplate_thickness]);
        display_hole(digits);
    }
}

// Everything soldered; `section` cuts it in half along x
module assembly(section=false) {
    intersection() {
        union() {
            board();
            spacer();
            display();
            faceplate();
        }
        if (section) translate([-100, 0, -50]) cube([200, 100, 100]);
        else cube(200, center=true);
    }
}

if (part == "spacer")
    spacer();
else
    assembly(section);
