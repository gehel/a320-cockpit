// A Korry pushbutton for the panels, held by the board: a printed button and housing on the boards'
// `a320:Korry Switch` footprint, a 5.8 x 5.8 mm self-locking push switch between two 3 mm LEDs.
//
// - The button is hollow: the LEDs shine straight through it, onto a legend printed on a
//   transparent sheet and glued in the recess on its face. A divider splits it in two, so each
//   LED lights its own half of the legend; it sits on the switch's stem. Its walls reach down
//   around the LEDs, so their light stays in. Print it opaque, face up.
// - The housing clips into the footprint's two slots, from the board to just under the faceplate.
//   Its lip stops the button's tabs, so the button stays on the board without the faceplate.
//   Print it in black, top down.
//
// Assemble: solder the switch and the LEDs flush; put the button in the housing from below; clip
// the housing onto the board, the switch's stem in the button's socket; glue the legend on.
//
// Open this file to see the Korry assembled on its board, behind a piece of faceplate. Pick a
// part to print in the Customizer, or on the command line:
//   openscad --hardwarnings --backend=manifold -D 'part="button"' -o korry-button.stl korry.scad
//
// Coordinates in mm: origin at the footprint's center on the board's front, z up, and y up as on
// the faceplate (the upper legend at +y), so the footprint's y is flipped. The faceplate's
// dimensions (board_gap, korry_width, korry_heigth, tolerance, backplate_thickness) come from
// panels.scad.

/* [Show] */
// The assembly, or a part as printed
part = "assembly";  // [assembly, button, housing]
// The assembly's button, this far down its stroke (up to push_travel - button_preload)
pushed = 0;  // [0:0.1:2]
// Cut the assembly in half, to see inside
section = true;

/* [Board] */
pcb_thickness = 1.6;

/* [Footprint] */
korry_led_y = [5, -5.08];  // upper LED (pads 1, 2), lower LED (pads 9, 10)
korry_switch_pad_x = 3;  // the switch's two rows of pads
korry_pad_dia = 1.8;
korry_slot_x = 9.5;  // the two slots, each side
korry_slot_width = 1;
korry_slot_length = 10;  // between the centers of their rounded ends
korry_outline = [22, 20];  // the outline on its silkscreen, which the housing stays in

/* [Push switch] */
// 5.8 x 5.8 mm, self-locking, DPDT. These are the XKB5858's dimensions (datasheet: LCSC
// C2884726), a switch of the same kind: measure yours.
push_body = 5.8;  // square
push_body_height = 5.1;
push_stem_base = [3.0, 3.6];  // x (across the pin rows), y (along them)
push_post = [2.0, 3.0];  // the stem's narrower top, which the button fits on
push_post_height = 0.9;
push_height = 8.4;  // the top of the stem, released
push_travel = 2.0;  // the full stroke; a latching switch rests 1.5 mm in

/* [LEDs] */
// 3 mm, flush on the board
led_dia = 3;
led_flange_dia = 3.8;
led_flange_height = 1;
led_height = 5.6;  // the top of the dome: 5.3 mm for most

/* [Button] */
korry_gap = 0.3;  // between a moving and a fixed part, at the end of the stroke
button_clearance = 0.2;  // each side, in the faceplate's hole and in the housing
button_wall = 0.8;
button_protrusion = 2.5;  // the face above the faceplate's front, released
button_preload = 0.2;  // the housing holds the button this far down the stroke, so all the buttons line up
button_divider = 0.8;  // between the two halves of the legend
button_tab = 0.8;  // the tabs on the upper and lower sides, which the housing's lip stops
button_tab_height = 1.2;
button_socket_wall = 0.8;  // around the stem's socket
button_press_fit = 0;  // added to the stem's socket, each side: printed holes come out a little small
legend_rim = 0.4;  // the face's rim around the legend's recess
legend_depth = 0.3;  // the recess: the transparent sheet and its glue

/* [Housing] */
housing_wall = 1.45;  // on the upper and lower sides, under the lip
housing_lip = 1;
housing_clearance = 0.1;  // under the faceplate
clip_thickness = 0.5;  // a tab in each slot, flexing outward as its hook goes through
clip_hook = 0.4;  // under the board, inward
clip_hook_height = 1;
clip_root = 6;  // above the board: the tab flexes from here down
clip_play = 0.1;  // between the hook and the board's back

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

// The button: its size, through the faceplate's hole, and its heights from the board's front at rest
button_size = [korry_width + tolerance - 2 * button_clearance, korry_heigth + tolerance - 2 * button_clearance];
button_radius = 1 - button_clearance;  // the hole's corners are 1 mm in radius
button_inside = button_size - [2, 2] * button_wall;
button_travel = push_travel - button_preload;  // from rest to the end of the stroke
button_bottom = led_flange_height + korry_gap + button_travel;  // clears the LEDs' flanges
button_top = board_gap + backplate_thickness + button_protrusion;
button_height = button_top - button_bottom;
legend_size = button_size - [2, 2] * legend_rim;

housing_height = board_gap - housing_clearance;
housing_opening = button_size + [2, 2] * button_clearance;  // through the lip
housing_bore = housing_opening + [0, 2 * (button_tab + button_clearance)];  // under the lip
housing_size = [2 * korry_slot_x + 1, housing_bore.y + 2 * housing_wall];

// In the button, from its bottom: the tabs, under the lip at rest; the socket, on the stem; and
// the notch in the divider over the switch and its pads
tab_top = housing_height - housing_lip - button_bottom;
socket_bottom = push_body_height + korry_gap + button_travel - button_bottom;  // clears the switch's body
socket_top = push_height - button_preload - button_bottom;
socket_size = push_post + [2, 2] * button_press_fit;
notch = korry_switch_pad_x + korry_pad_dia / 2 + korry_gap;  // half its width
// The notches in the walls over the LEDs, which come up beside them at the end of the stroke
led_notch_height = led_height + korry_gap - (button_bottom - button_travel);

// The clips: each a tab in its slot, against the slot's inner edge, its hook under the board
clip_inner = korry_slot_x - korry_slot_width / 2 + 0.05;
clip_outer = clip_inner + clip_thickness;
clip_length = korry_slot_length - 0.4;
clip_bottom = -(pcb_thickness + clip_play + clip_hook_height);

assert(button_top - button_bottom - legend_depth > tab_top, "the button is too short");
assert(tab_top - button_tab_height > 0, "the button's tabs reach under its bottom");
assert(socket_top - socket_bottom >= push_post_height / 2, "the button barely reaches the switch's stem");
assert(max([for (y = korry_led_y) abs(y)]) < button_inside.y / 2 - 1, "the LEDs aren't under the button");
assert(min([for (y = korry_led_y) abs(y)]) - led_flange_dia / 2 > push_body / 2, "the LEDs touch the switch");
assert(min([for (y = korry_led_y) abs(y)]) - led_dia / 2 > socket_size.y / 2 + button_socket_wall + korry_gap,
    "the button's socket hits the LEDs");
assert(button_bottom - button_travel >= led_height + korry_gap || notch < button_inside.x / 2,
    "the divider hits the switch");
assert(notch < button_inside.x / 2, "the divider's notch is wider than the button");
assert(clip_thickness + clip_hook <= korry_slot_width - 0.1, "the clips' hooks don't go through the slots");
assert(clip_inner - housing_opening.x / 2 >= 1, "the housing's wall is too thin inside the clips");
assert(housing_size.x <= korry_outline.x && housing_size.y <= korry_outline.y, "the housing is larger than the footprint's outline");

module korry_button_profile() {
    rounded_square(x=button_size.x, y=button_size.y, r=button_radius);
}

// The button, its bottom at z = 0: as printed, face up. It sits at button_bottom at rest.
module korry_button() {
    color("#444") difference() {
        union() {
            // The walls
            linear_extrude(button_height) difference() {
                korry_button_profile();
                square(button_inside, center=true);
            }
            // The tabs, on the upper and lower sides
            for (side = [1, -1])
                translate([-button_size.x / 2 + button_radius, side > 0 ? button_size.y / 2 - 0.01 : -button_size.y / 2 - button_tab, tab_top - button_tab_height])
                    cube([button_size.x - 2 * button_radius, button_tab + 0.01, button_tab_height]);
            // The divider, notched over the switch, and the socket under it
            difference() {
                translate([-button_inside.x / 2 - 0.01, -button_divider / 2, 0])
                    cube([button_inside.x + 0.02, button_divider, button_height]);
                translate([-notch, -button_divider, -0.01])
                    cube([2 * notch, 2 * button_divider, socket_bottom + 0.01]);
            }
            translate([0, 0, socket_bottom + (socket_top - socket_bottom + button_socket_wall) / 2])
                cube([socket_size.x + 2 * button_socket_wall, socket_size.y + 2 * button_socket_wall, socket_top - socket_bottom + button_socket_wall], center=true);
        }
        // The stem's socket
        translate([0, 0, socket_bottom - 0.01])
            linear_extrude(socket_top - socket_bottom + 0.01)
                square(socket_size, center=true);
        // The notches over the LEDs
        for (y = korry_led_y)
            translate([-(led_dia / 2 + korry_gap), y > 0 ? button_inside.y / 2 - 0.01 : -button_size.y / 2 - 0.01, -0.01])
                cube([led_dia + 2 * korry_gap, (button_size.y - button_inside.y) / 2 + 0.02, led_notch_height + 0.01]);
        // The legend's recess
        translate([0, 0, button_height - legend_depth])
            linear_extrude(legend_depth + 0.01)
                square(legend_size, center=true);
    }
}

// The legend, a transparent sheet, in its recess
module korry_legend() {
    color("#ffe", 0.5) translate([0, 0, button_height - legend_depth])
        linear_extrude(0.2) square(legend_size - [0.1, 0.1], center=true);
}

// One clip, on the +x side: a tab that flexes outward, with a hook that catches under the board
module korry_clip() {
    translate([clip_inner, -clip_length / 2, clip_bottom])
        cube([clip_thickness, clip_length, clip_root - clip_bottom + 0.01]);
    rotate([90, 0, 0]) linear_extrude(clip_length, center=true)
        polygon([
            [clip_inner + 0.01, -(pcb_thickness + clip_play)],
            [clip_inner - clip_hook, -(pcb_thickness + clip_play)],
            [clip_inner - clip_hook, -(pcb_thickness + clip_play) - 0.2],
            [clip_inner + 0.01, clip_bottom],
        ]);
}

// The housing, on the board
module korry_housing() {
    color("#222") {
        difference() {
            linear_extrude(housing_height)
                rounded_square(x=housing_size.x, y=housing_size.y, r=1);
            // The bore under the lip, and the opening through it
            translate([0, 0, -0.01]) linear_extrude(housing_height - housing_lip + 0.01)
                square(housing_bore, center=true);
            linear_extrude(housing_height + 0.01)
                rounded_square(x=housing_opening.x, y=housing_opening.y, r=1);
            // Room for each clip to flex: open outward, with slits beside it
            for (side = [1, -1]) mirror([side < 0 ? 1 : 0, 0, 0])
                translate([clip_inner - 0.3, -(clip_length / 2 + 0.4), -0.01])
                    cube([housing_size.x / 2 - clip_inner + 0.31, clip_length + 0.8, clip_root + 0.01]);
        }
        for (side = [1, -1]) mirror([side < 0 ? 1 : 0, 0, 0])
            korry_clip();
    }
}

// The housing as printed: top down
module korry_housing_print() {
    translate([0, 0, housing_height]) rotate([180, 0, 0])
        korry_housing();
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
    color("#36c") translate([0, 0, -pushed]) {
        translate([0, 0, push_body_height - 1])
            linear_extrude(push_height - push_post_height - push_body_height + 1)
                square(push_stem_base, center=true);
        translate([0, 0, push_height - push_post_height])
            linear_extrude(push_post_height)
                square(push_post, center=true);
    }
    color("silver") for (x = [-korry_switch_pad_x, korry_switch_pad_x], y = [-2.5, 0, 2.5])
        translate([x, y, -1.8]) cube([0.6, 0.3, 3.6], center=true);
}

module korry_led() {
    color("#ffd", 0.8) {
        cylinder(h=led_flange_height, d=led_flange_dia);
        cylinder(h=led_height - led_dia / 2, d=led_dia);
        translate([0, 0, led_height - led_dia / 2]) sphere(d=led_dia);
    }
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
            for (y = korry_led_y) translate([0, y, 0]) korry_led();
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

assert(part == "assembly" || part == "button" || part == "housing", str("no such part: ", part));
if (part == "button")
    korry_button();
else if (part == "housing")
    korry_housing_print();
else
    korry_assembly(pushed=pushed, section=section);
