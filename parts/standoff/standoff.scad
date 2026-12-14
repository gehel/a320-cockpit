// A standoff between a board and its faceplate, one at each of the board's screws: a printed hexagon, as long as
// panels.scad's board_gap, in place of a bought M3 standoff as long, female at both ends.
//
// - A short M3 heat-set insert in each end takes a screw: a countersunk one through the faceplate, its head flush
//   with its face, and one through the board, from its back. A bore between the inserts takes the screws' tips.
// - It is as wide as the room the boards keep around each screw: the mounting hole's courtyard and the board's
//   clearance, under the faceplate's screw head and its clearance (panel/commons/layout.py), 8.6 mm across. A
//   test keeps its corners inside on every board, so it has no foot: a wider base would stand on the parts beside
//   it.
// - Print it lying on a flat side, as this file exports it: a hexagon lies flat, so it needs no brim and no
//   supports, its ends come out square, without an elephant's foot, and its layers run along it, from one screw to
//   the other.
//
// Assemble: press an insert into each end with a soldering iron. Screw the standoffs on the board's front, an M3 x 6
// pan head screw through the board from its back into each; then the faceplate on them, an M3 x 6 countersunk
// screw (ISO 10642) through its face into each.
//
// Open this file to see a standoff between a piece of board and a piece of faceplate. Pick the part to print in the
// Customizer, or on the command line (`make parts` renders it):
//   openscad --hardwarnings --backend=manifold -D 'part="standoff"' -o standoff.stl standoff.scad
//
// Coordinates in mm: origin at the screw's center on the board's front, z up. Its length (board_gap), the
// faceplate's thickness and its screw hole come from panels.scad.

/* [Show] */
// The assembly, or the part as printed
part = "assembly";  // [assembly, standoff]
// Cut the assembly in half, to see inside
section = true;

/* [Board] */
pcb_thickness = 1.6;

/* [Hardware] */
// An M3 heat-set insert in each end, short, as the guards' blocks take: its hole
insert_dia = 4;
insert_length = 3;
insert_extra = 0.5;  // the hole's depth past the insert, for the plastic it pushes ahead
lead_in = 0.4;  // the chamfer round each hole's mouth, to start the insert straight
// The screws, heads included: an M3 countersunk (ISO 10642) through the faceplate, an M3 pan head through the board
faceplate_screw = 6;
board_screw = 6;
pan_head = [5.6, 1.8];  // across, and tall

/* [Standoff] */
across_flats = 7;

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

length = board_gap;
across_corners = across_flats / cos(30);
insert_hole = insert_length + insert_extra;
faceplate_reach = faceplate_screw - backplate_thickness;  // into the standoff
board_reach = board_screw - pcb_thickness;

assert(part == "assembly" || part == "standoff", str("no such part: ", part));
assert((across_flats - insert_dia) / 2 >= 1.5, "the wall round the inserts is too thin");
assert(length - 2 * insert_hole >= 2, "the standoff is too short for two inserts");
assert(faceplate_reach >= insert_length, "the faceplate's screw doesn't reach through its insert");
assert(board_reach >= insert_length, "the board's screw doesn't reach through its insert");
assert(max(faceplate_reach, board_reach) <= length / 2, "the screws' tips meet in the bore");

// Standing on the board, along z
module standoff() {
    color("#555") difference() {
        linear_extrude(length) hexagon(id=across_flats);
        // The bore, for the screws' tips, then each end's insert, its mouth chamfered
        down(0.01) cylinder(h=length + 0.02, d=screw_dia);
        for (z = [0, length]) translate([0, 0, z]) mirror([0, 0, z]) down(0.01) {
            cylinder(h=insert_hole + 0.01, d=insert_dia);
            cylinder(h=lead_in + 0.01, d1=insert_dia + 2 * lead_in, d2=insert_dia);
        }
    }
}

// --- The rest of the assembly, to check the fit

module board_piece(size=16) {
    color("green") translate([-size / 2, -size / 2, -pcb_thickness]) cube([size, size, pcb_thickness]);
}

module faceplate_piece(size=16) {
    color("grey", 0.6) translate([0, 0, length]) difference() {
        translate([-size / 2, -size / 2, 0]) cube([size, size, backplate_thickness]);
        screw_hole();
    }
}

// The inserts, a knurled sleeve round its thread at each end
module inserts() {
    color("#c90") for (z = [0, length - insert_length]) translate([0, 0, z]) difference() {
        cylinder(h=insert_length, d=insert_dia);
        down(0.01) cylinder(h=insert_length + 0.02, d=3);
    }
}

module screws() {
    color("silver") {
        // Countersunk, its head flush with the faceplate's face
        face = length + backplate_thickness;
        head = (screw_head_dia - 3) / 2;
        translate([0, 0, face - head]) cylinder(h=head, d1=3, d2=screw_head_dia);
        translate([0, 0, face - faceplate_screw]) cylinder(h=faceplate_screw - head, d=3);
        // A pan head under the board
        translate([0, 0, -pcb_thickness - pan_head[1]]) cylinder(h=pan_head[1], d=pan_head[0]);
        translate([0, 0, -pcb_thickness]) cylinder(h=board_reach, d=3);
    }
}

// Everything screwed together; `section` cuts it in half along y
module assembly(section=false) {
    intersection() {
        union() {
            board_piece();
            standoff();
            inserts();
            screws();
            faceplate_piece();
        }
        if (section) translate([0, -50, -50]) cube(100);
    }
}

// --- As printed: lying on a flat side, its middle at the origin

if (part == "standoff")
    translate([0, 0, across_flats / 2]) rotate([90, 0, 0]) down(length / 2) standoff();
else
    assembly(section);
