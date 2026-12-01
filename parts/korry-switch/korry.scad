// A Korry pushbutton for the panels: a printed button, housing and spacer on the boards'
// `a320:Korry Switch` footprint, a 5.8 x 5.8 mm self-locking push switch between two 3 mm LEDs.
//
// - The button is a solid block, on the switch's stem. Each LED reaches into its own hole in the
//   button's bottom, which widens into a window under its half of the legend: a transparent sheet,
//   glued in the recess on its face. A shoulder at its bottom stops against the faceplate's back,
//   which holds it down on the switch. Print it opaque, face up: it needs no supports (the stem's
//   socket and the LEDs' holes open on its bottom, the socket's roof is a short bridge).
// - The housing is a frame around the button, its tabs in the footprint's slots, held between the
//   board and the faceplate. Its walls guide the button's shoulder. Print it in black, top down:
//   the tabs come last, and it needs no supports.
// - The spacer sits on the board around the switch, inside the housing, and raises the LEDs into
//   the button: a pocket centers each LED's flange, its legs go through the spacer. The switch's
//   body and the LEDs' legs locate it. Print it standing as on the board: it needs no supports
//   (the reliefs over the pads' solder, under it, are short bridges).
//
// Assemble: put the spacer on the board, around the switch; put the LEDs in their pockets, their
// legs through the spacer and the board; solder the LEDs and the switch. Put the housing on, its
// tabs in the slots, and the button in it, on the stem; glue the legend on, and fit the faceplate.
//
// Open this file to see the Korry assembled on its board, behind a piece of faceplate. Pick a
// part to print in the Customizer, or on the command line (`make parts` renders them all):
//   openscad --hardwarnings --backend=manifold -D 'part="button"' -o korry-button.stl korry.scad
//
// Coordinates in mm: origin at the footprint's center on the board's front, z up, and y up as on
// the faceplate (the upper legend at +y), so the footprint's y is flipped. The faceplate's
// dimensions (board_gap, korry_width, korry_heigth, tolerance, backplate_thickness) come from
// panels.scad.

/* [Show] */
// The assembly, or a part as printed
part = "assembly";  // [assembly, button, housing, spacer]
// The assembly's button, this far down its stroke (up to push_travel - button_preload)
pushed = 0;  // [0:0.1:2.1]
// Cut the assembly in half, to see inside
section = true;

/* [Board] */
pcb_thickness = 1.6;

/* [Footprint] */
korry_led_y = [5, -5.08];  // upper LED (pads 1, 2), lower LED (pads 9, 10)
korry_led_pad_x = 1.27;  // each LED's two pads, each side of its center
korry_switch_pad_x = 3;  // the switch's two rows of pads
korry_switch_pad_y = 2.5;  // the pads' pitch along a row
korry_pad_dia = 1.8;
korry_slot_x = 9.5;  // the two slots, each side, which the housing's tabs go into
korry_slot_width = 1;
korry_slot_length = 10;  // between the centers of their rounded ends
korry_outline = [22, 20];  // the outline on its silkscreen, which the housing stays in

/* [Push switch] */
// 5.8 x 5.8 mm, self-locking, DPDT, as measured
push_body = 5.8;  // square
push_body_height = 8;
push_height = 13.3;  // the top of the stem, released
push_travel = 2.3;  // down to 11 mm, pressed
push_stem = [3.0, 2.0];  // the stem, x (across the pin rows) by y

/* [LEDs] */
// 3 mm, raised by the spacer
led_dia = 3;
led_flange_dia = 3.8;
led_flange_height = 1;
led_height = 5.6;  // the top of the dome, from the flange's bottom: 5.3 mm for most

/* [Button] */
korry_gap = 0.3;  // between a moving and a fixed part, at the end of the stroke
button_clearance = 0.2;  // each side, in the faceplate's hole and in the housing
button_protrusion = 2.5;  // the face above the faceplate's front, released
button_preload = 0.2;  // the faceplate holds the button this far down the stroke, so all the buttons line up
button_shoulder = 0.8;  // past the faceplate's hole, each side
button_wall = 0.8;  // around the windows, at the face
button_divider = 0.8;  // between the two halves of the legend
socket_clearance = 0.2;  // around the stem, each side: the socket only pushes it down
led_hole_clearance = 0.2;  // around each LED, each side
led_insertion = 1.5;  // how far each LED reaches into its hole at rest: the spacer raises them so
lead_in = 0.4;  // the chamfer around the holes in the button's bottom
legend_rim = 0.4;  // the face's rim around the legend's recess
legend_depth = 0.3;  // the recess: the transparent sheet and its glue

/* [Housing] */
housing_wall = 1.45;
housing_clearance = 0.1;  // under the faceplate
tab_clearance = 0.1;  // around each tab, in its slot
tab_depth = 1.2;  // into the board

/* [Spacer] */
spacer_wall = 1;  // around the LEDs' pockets and the switch's pads
spacer_clearance = 0.2;  // to the housing, each side at least
switch_clearance = 0.2;  // around the switch's body, each side
led_pocket = 0.5;  // the recess that centers each LED's flange
led_pocket_clearance = 0.15;  // around the flange, each side
led_leg_hole = 1;  // the slot both legs of an LED go through
pad_relief = 0.4;  // under the spacer, over the pads: room for the solder
pad_relief_clearance = 0.2;  // around the pads, each side

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

// The button: its size, through the faceplate's hole, and its heights from the board's front at rest
hole_size = [korry_width + tolerance, korry_heigth + tolerance];
button_size = hole_size - [2, 2] * button_clearance;
button_radius = 1 - button_clearance;  // the hole's corners are 1 mm in radius
shoulder_size = hole_size + [2, 2] * button_shoulder;
button_travel = push_travel - button_preload;  // from rest to the end of the stroke
button_bottom = push_body_height + korry_gap + button_travel;  // clears the switch's body
button_top = board_gap + backplate_thickness + button_protrusion;
button_height = button_top - button_bottom;
shoulder_height = board_gap - button_bottom;  // up to the faceplate's back
legend_size = button_size - [2, 2] * legend_rim;
legend_bottom = button_height - legend_depth;

// The LEDs' flanges, on the spacer
led_base = button_bottom + led_insertion - led_height;

// In the button, from its bottom: the stem's socket, up to the stem's top at rest; the LEDs' holes,
// up to their tops at the end of the stroke; the windows they widen into, under the legend
socket_size = push_stem + [2, 2] * socket_clearance;
socket_top = push_height - button_preload - button_bottom;
led_hole = led_dia + 2 * led_hole_clearance;
led_hole_top = led_insertion + button_travel + korry_gap;
window = [button_size.x - 2 * button_wall, button_size.y / 2 - button_wall - button_divider / 2];

// The housing, and its tabs in the slots: from the inner edge, as wide as the slot leaves them
housing_height = board_gap - housing_clearance;
housing_bore = shoulder_size + [2, 2] * button_clearance;
housing_size = housing_bore + [2, 2] * housing_wall;
tab_width = korry_slot_width - 2 * tab_clearance;

// The spacer: over the switch's pads, and around the LEDs' pockets
switch_hole = push_body + 2 * switch_clearance;
led_pocket_dia = led_flange_dia + 2 * led_pocket_clearance;
spacer_height = led_base + led_pocket;
spacer_size = [
    2 * (korry_switch_pad_x + korry_pad_dia / 2 + pad_relief_clearance + spacer_wall),
    2 * (max([for (y = korry_led_y) abs(y)]) + led_pocket_dia / 2 + spacer_wall),
];

assert(push_travel > button_preload, "the preload takes the whole stroke");
assert(shoulder_height >= 1, "the button's shoulder is too thin: the switch is too tall for board_gap");
assert(socket_top >= 1.5, "the button barely reaches the switch's stem");
assert(led_hole_top <= legend_bottom - 1, "the LEDs' holes reach the legend: no room to widen into its windows");
assert(max([for (y = korry_led_y) abs(y)]) + led_hole / 2 <= button_size.y / 2 - 0.5,
    "the LEDs' holes break through the button's sides");
assert(min([for (y = korry_led_y) abs(y)]) - led_hole / 2 - lead_in >= socket_size.y / 2 + 0.8,
    "the LEDs' holes break into the stem's socket");
assert(min([for (y = korry_led_y) abs(y)]) - led_flange_dia / 2 > push_body / 2, "the LEDs touch the switch");
assert(led_base + led_flange_height + korry_gap <= button_bottom - button_travel, "the button hits the LEDs' flanges");
assert(spacer_height + korry_gap <= button_bottom - button_travel, "the button hits the spacer");
assert(min([for (y = korry_led_y) abs(y)]) - led_leg_hole / 2 >= switch_hole / 2 + 0.8,
    "the LEDs' leg slots break into the switch's hole");
assert(spacer_size.x <= housing_bore.x - 2 * spacer_clearance && spacer_size.y <= housing_bore.y - 2 * spacer_clearance,
    "the spacer doesn't fit in the housing");
assert(korry_slot_x - tab_width / 2 >= housing_bore.x / 2 && korry_slot_x + tab_width / 2 <= housing_size.x / 2,
    "the tabs aren't under the housing's walls");
assert(tab_depth < pcb_thickness, "the tabs stick out of the board's back");
assert(housing_size.x <= korry_outline.x && housing_size.y <= korry_outline.y, "the housing is larger than the footprint's outline");

module korry_button_profile() {
    rounded_square(x=button_size.x, y=button_size.y, r=button_radius);
}

// A hole up from the button's bottom, `size` wide and `height` high, with a lead-in
module korry_lead_in(size, height) {
    hull() {
        translate([0, 0, -0.01]) linear_extrude(0.01) square(size + [2, 2] * lead_in, center=true);
        linear_extrude(lead_in) square(size, center=true);
    }
    translate([0, 0, -0.01]) linear_extrude(height + 0.01) square(size, center=true);
}

// The button, its bottom at z = 0: as printed, face up. It sits at button_bottom at rest.
module korry_button() {
    color("#444") difference() {
        union() {
            linear_extrude(shoulder_height) rounded_square(x=shoulder_size.x, y=shoulder_size.y, r=1);
            linear_extrude(button_height) korry_button_profile();
        }
        korry_lead_in(socket_size, socket_top);
        for (y = korry_led_y) {
            // The LED's hole, with a lead-in
            translate([0, y, -0.01]) cylinder(h=lead_in + 0.01, d1=led_hole + 2 * lead_in + 0.02, d2=led_hole);
            translate([0, y, -0.01]) cylinder(h=led_hole_top + 0.02, d=led_hole);
            // Its window, under its half of the legend
            hull() {
                translate([0, y, led_hole_top]) cylinder(h=0.01, d=led_hole);
                translate([-window.x / 2, y > 0 ? button_divider / 2 : -button_divider / 2 - window.y, legend_bottom])
                    cube([window.x, window.y, 0.01]);
            }
        }
        // The legend's recess
        translate([0, 0, legend_bottom]) linear_extrude(legend_depth + 0.01) square(legend_size, center=true);
    }
}

// The legend, a transparent sheet, in its recess
module korry_legend() {
    color("#ffe", 0.5) translate([0, 0, legend_bottom])
        linear_extrude(0.2) square(legend_size - [0.1, 0.1], center=true);
}

// The housing, on the board
module korry_housing() {
    color("#222") {
        linear_extrude(housing_height) difference() {
            rounded_square(x=housing_size.x, y=housing_size.y, r=1);
            rounded_square(x=housing_bore.x, y=housing_bore.y, r=1 + button_clearance);
        }
        // A tab in each slot
        for (x = [korry_slot_x, -korry_slot_x])
            translate([0, 0, -tab_depth]) linear_extrude(tab_depth + 0.01)
                hull() for (y = [korry_slot_length / 2, -korry_slot_length / 2]) translate([x, y]) circle(d=tab_width);
    }
}

// The housing as printed: top down
module korry_housing_print() {
    translate([0, 0, housing_height]) rotate([180, 0, 0])
        korry_housing();
}

// The spacer, on the board: as printed
module korry_spacer() {
    color("#222") difference() {
        linear_extrude(spacer_height) rounded_square(x=spacer_size.x, y=spacer_size.y, r=1);
        // The switch's hole
        translate([0, 0, -0.01]) linear_extrude(spacer_height + 0.02) square(switch_hole, center=true);
        for (y = korry_led_y) {
            // The pocket that centers the LED's flange, open toward the switch's hole
            translate([0, 0, led_base]) linear_extrude(led_pocket + 0.01) hull() {
                translate([0, y]) circle(d=led_pocket_dia);
                translate([-led_pocket_dia / 2, 0]) square([led_pocket_dia, 0.01]);
            }
            // The slot its legs go through, and room for the solder on its pads
            translate([0, 0, -0.01]) linear_extrude(spacer_height + 0.02)
                hull() for (x = [-korry_led_pad_x, korry_led_pad_x]) translate([x, y]) circle(d=led_leg_hole);
            translate([0, 0, -0.01]) linear_extrude(pad_relief + 0.01)
                hull() for (x = [-korry_led_pad_x, korry_led_pad_x])
                    translate([x, y]) circle(d=korry_pad_dia + 2 * pad_relief_clearance);
        }
        // Room for the solder on the switch's pads
        for (x = [-korry_switch_pad_x, korry_switch_pad_x])
            translate([0, 0, -0.01]) linear_extrude(pad_relief + 0.01)
                hull() for (y = [-korry_switch_pad_y, korry_switch_pad_y])
                    translate([x, y]) circle(d=korry_pad_dia + 2 * pad_relief_clearance);
    }
}

// --- The rest of the assembly, to check the fit

module korry_board(size=30) {
    color("green") translate([0, 0, -pcb_thickness]) linear_extrude(pcb_thickness) difference() {
        square(size, center=true);
        for (x = [korry_slot_x, -korry_slot_x])
            hull() for (y = [korry_slot_length / 2, -korry_slot_length / 2])
                translate([x, y]) circle(d=korry_slot_width);
    }
}

// The switch, its stem `pushed` mm in
module korry_push_switch(pushed=0) {
    color("#ddd") translate([0, 0, push_body_height / 2])
        cube([push_body, push_body, push_body_height], center=true);
    color("#36c") translate([0, 0, push_body_height - 1 - pushed])
        linear_extrude(push_height - push_body_height + 1) square(push_stem, center=true);
    color("silver") for (x = [-korry_switch_pad_x, korry_switch_pad_x], y = [-korry_switch_pad_y, 0, korry_switch_pad_y])
        translate([x, y, -1.8]) cube([0.6, 0.3, 3.6], center=true);
}

// An LED, its legs down to the board's back
module korry_led() {
    color("#ffd", 0.8) {
        cylinder(h=led_flange_height, d=led_flange_dia);
        cylinder(h=led_height - led_dia / 2, d=led_dia);
        translate([0, 0, led_height - led_dia / 2]) sphere(d=led_dia);
    }
    color("silver") for (x = [-korry_led_pad_x, korry_led_pad_x])
        translate([x, 0, -(led_base + pcb_thickness + 1) / 2]) cube([0.5, 0.5, led_base + pcb_thickness + 1], center=true);
}

module korry_faceplate(size=30) {
    translate([0, 0, board_gap]) {
        color("grey", 0.6) difference() {
            translate([-size / 2, -size / 2, 0]) cube([size, size, backplate_thickness]);
            korry_hole();
        }
        korry_outline();
    }
}

// Everything at rest, the button `pushed` mm further in; `section` cuts it in half along y
module korry_assembly(pushed=0, section=false) {
    intersection() {
        union() {
            korry_board();
            korry_push_switch(button_preload + pushed);
            for (y = korry_led_y) translate([0, y, led_base]) korry_led();
            korry_spacer();
            korry_housing();
            translate([0, 0, button_bottom - pushed]) {
                korry_button();
                korry_legend();
            }
            korry_faceplate();
        }
        if (section) translate([0, -50, -50]) cube(100);
    }
}

assert(part == "assembly" || part == "button" || part == "housing" || part == "spacer", str("no such part: ", part));
if (part == "button")
    korry_button();
else if (part == "housing")
    korry_housing_print();
else if (part == "spacer")
    korry_spacer();
else
    korry_assembly(pushed=pushed, section=section);
