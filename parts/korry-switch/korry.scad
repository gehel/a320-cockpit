// A Korry pushbutton for the panels: a printed button, housing and spacer on the boards'
// `a320:Korry Switch` footprint, an 8 x 8 mm push switch, momentary or self-locking,
// between two 3 mm LEDs.
//
// - The button is a solid block, on the switch's stem. Each LED reaches into its own hole in the
//   button's bottom, counterbored for its flange at the end of the stroke, which widens into a
//   window under its half of the legend: a transparent sheet, glued in the recess on its face
//   (panel/overhead/legends.svg lays every Korry's out, to print on transparency film). A
//   shoulder at its bottom stops against the faceplate's back, which holds it down on the switch.
//   Print it opaque, face up: it needs no supports (the stem's socket and the LEDs' holes open on
//   its bottom, the socket's roof is a short bridge).
// - The housing is a frame around the button, its tabs in the footprint's slots, held between the
//   board and the faceplate. Its walls guide the button's shoulder. Print it in black, top down:
//   the tabs come last, and it needs no supports.
// - The LEDs overlap the switch's body, so they stand on it: each LED's flange rests on the
//   switch's top and on the spacer, a frame around the switch, as tall as it, inside the housing.
//   The LED's legs go through a slot in the spacer, open into the switch's hole. The switch's body
//   and the LEDs' legs locate it. Print it as it stands on the board: it is a straight extrusion.
//
// Assemble: put the spacer on the board, around the switch; stand the LEDs on the switch and the
// spacer, their legs through its slots and the board; solder the LEDs and the switch. Put the housing on, its
// tabs in the slots, and the button in it, on the stem; glue the legend on, and fit the faceplate.
//
// The A320's FIRE pushbutton (control="fire", on the `a320:Fire Switch` footprint) is the same,
// as wide as two Korrys: its button, housing and spacer go over two of the switches side by side,
// and their four LEDs. Lit, the whole button glows red, FIRE and PUSH dark on it
// (panel/overhead/screenshots/msfs-overhead-lights.png): the LEDs' holes widen into one window, under a thin
// skin of the button's face, which diffuses their light. Print its button in translucent red, and
// glue on it a clear legend with the letters black (legends.svg). Only its left switch is read.
//
// Open this file to see the Korry assembled on its board, behind a piece of faceplate. Pick a
// part to print in the Customizer, or on the command line (`make parts` renders them all):
//   openscad --hardwarnings --backend=manifold -D 'part="button"' -o korry-button.stl korry.scad
//   openscad --hardwarnings --backend=manifold -D 'part="button"' -D 'control="fire"' -o fire-button.stl korry.scad
//
// Coordinates in mm: origin at the footprint's center on the board's front, z up, and y up as on
// the faceplate (the upper legend at +y), so the footprint's y is flipped. The faceplate's
// dimensions (board_gap, korry_width, korry_heigth, fire_width, fire_height, tolerance,
// backplate_thickness) come from panels.scad.

/* [Show] */
// The assembly, or a part as printed
part = "assembly";  // [assembly, button, housing, spacer]
// A Korry, or a FIRE pushbutton
control = "korry";  // [korry, fire]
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
korry_slot_x = 9.5;  // the two slots, each side, which the housing's tabs go into
korry_slot_width = 1;
korry_slot_length = 10;  // between the centers of their rounded ends
korry_outline = [22, 20];  // the outline on its silkscreen, which the housing stays in
// The FIRE pushbutton's (`a320:Fire Switch`): a Korry's switch and LEDs either side of its center, and its slots
fire_switch_x = 10;
fire_slot_x = 22;
fire_outline = [48, 26];

/* [Push switch] */
// 8 x 8 mm, DPDT, as measured on a self-locking one; momentary ones work too
push_body = 8;  // square
push_body_height = 8;
push_height = 13.3;  // the top of the stem, released
push_travel = 2.3;  // down to 11 mm, pressed
push_stem = [3.0, 2.0];  // the stem, x (across the pin rows) by y

/* [LEDs] */
// 3 mm, standing on the switch's body and the spacer
led_dia = 3;
led_flange_dia = 3.8;
led_flange_height = 1;
led_height = 5.6;  // the top of the dome, from the flange's bottom: 5.3 mm for most

/* [Button] */
korry_gap = 0.3;  // between a moving and a fixed part, at the end of the stroke
// Each side, in the faceplate's hole: the button stands on the board's switch, and must not rub on a faceplate printed
// and screwed on a little out of place. The housing guides it, closer, by its shoulder.
button_clearance = 0.5;
shoulder_clearance = 0.2;  // each side, in the housing
button_protrusion = 2.5;  // the face above the faceplate's front, released
button_preload = 0.2;  // the faceplate holds the button this far down the stroke, so all the buttons line up
button_shoulder = 0.8;  // past the faceplate's hole, each side
button_wall = 0.8;  // around the windows, at the face
button_divider = 0.8;  // between the two halves of the legend
socket_clearance = 0.2;  // around the stem, each side: the socket only pushes it down
led_hole_clearance = 0.5;  // around each LED's body, each side: 4 mm holes, with room for LEDs a little out of place
led_hole_wall = 0.5;  // left at least between the LEDs' holes, or their windows, and the button's sides
// Around each LED's flange, each side, and above it at the end of the stroke: the flanges vary, and their legs leave
// them some play on the board
led_flange_clearance = 0.4;
lead_in = 0.4;  // the chamfer around the holes in the button's bottom
legend_rim = 0.4;  // the face's rim around the legend's recess
legend_depth = 0.3;  // the recess: the transparent sheet and its glue
legend_fit = 0.1;  // the sheet's play in its recess, across: legends.svg cuts it this much smaller
fire_skin = 0.6;  // the FIRE button's face under its legend, over its window: it diffuses the LEDs' light

/* [Housing] */
housing_wall = 1.45;
housing_clearance = 0.1;  // under the faceplate
tab_clearance = 0.1;  // around each tab, in its slot
tab_depth = 1.2;  // into the board

/* [Spacer] */
spacer_wall = 1.2;  // around the switch's hole, and past the LEDs' flanges
spacer_clearance = 0.2;  // to the housing, each side at least
switch_clearance = 0.2;  // around the switch's body, each side
led_leg_hole = 1;  // the slot both legs of an LED go through, open into the switch's hole

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

assert(control == "korry" || control == "fire", str("no such control: ", control));
fire = control == "fire";

// The control's switches, their LEDs, its housing's slots and its footprint's outline
switches_x = fire ? [-fire_switch_x, fire_switch_x] : [0];
leds = [for (x = switches_x, y = korry_led_y) [x, y]];
slot_x = fire ? fire_slot_x : korry_slot_x;
outline = fire ? fire_outline : korry_outline;

// The button: its size, through the faceplate's hole, and its heights from the board's front at rest
hole_size = fire ? [fire_width + tolerance, fire_height + tolerance] : [korry_width + tolerance, korry_heigth + tolerance];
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

// The LEDs' flanges, on the switch's body and the spacer
led_base = push_body_height;

// In the button, from its bottom: the stem's socket, up to the stem's top at rest; the LEDs'
// counterbores, up to their flanges' tops at the end of the stroke, and their holes, up to where
// their domes start; the windows the holes widen into, under the legend
pressed_bottom = button_bottom - button_travel;  // the button's bottom at the end of the stroke
socket_size = push_stem + [2, 2] * socket_clearance;
socket_top = push_height - button_preload - button_bottom;
led_hole = led_dia + 2 * led_hole_clearance;
led_counterbore = led_flange_dia + 2 * led_flange_clearance;
led_counterbore_top = led_base + led_flange_height + led_flange_clearance - pressed_bottom;
led_hole_top = led_base + led_height - led_dia / 2 + korry_gap - pressed_bottom;
// An LED's dome at the shoulder's top, at the end of the stroke: its radius there
led_dome_rise = max(0, shoulder_height - (led_base + led_height - led_dia / 2 - pressed_bottom));
led_dome_radius = sqrt(max(0, pow(led_dia / 2, 2) - pow(led_dome_rise, 2)));
// A Korry's: a window under each half of the legend, either side of the divider; a FIRE button's, one under all of
// it, below the skin
window = fire
    ? [button_size.x - 2 * button_wall, button_size.y - 2 * button_wall]
    : [button_size.x - 2 * button_wall, button_size.y / 2 - button_wall - button_divider / 2];
window_top = fire ? legend_bottom - fire_skin : legend_bottom;

// The housing, and its tabs in the slots: from the inner edge, as wide as the slot leaves them
housing_height = board_gap - housing_clearance;
housing_bore = shoulder_size + [2, 2] * shoulder_clearance;
housing_size = housing_bore + [2, 2] * housing_wall;
tab_width = korry_slot_width - 2 * tab_clearance;

// The spacer: around the switches' bodies, and under the LEDs' flanges
switch_hole = push_body + 2 * switch_clearance;
spacer_height = led_base;
spacer_size = [
    2 * max(switches_x) + switch_hole + 2 * spacer_wall,
    2 * (max([for (y = korry_led_y) abs(y)]) + led_flange_dia / 2 + spacer_wall),
];

assert(push_travel > button_preload, "the preload takes the whole stroke");
assert(shoulder_height >= 1, "the button's shoulder is too thin: the switch is too tall for board_gap");
assert(socket_top >= 1.5, "the button barely reaches the switch's stem");
assert(led_hole_top <= window_top - 1, "the LEDs' holes reach the legend: no room to widen into its windows");
// In the shoulder, which is wider than the button above it: there, the windows are cut to the button's sides
assert(led_hole_top <= shoulder_height, "the LEDs' holes reach above the button's shoulder");
assert(max([for (y = korry_led_y) abs(y)]) + led_dome_radius <= button_size.y / 2 - led_hole_wall - 0.15,
    "the LEDs' domes touch the button's sides, above its shoulder, at the end of the stroke");
assert(max([for (y = korry_led_y) abs(y)]) + led_hole / 2 <= shoulder_size.y / 2 - led_hole_wall
    && max(switches_x) + led_hole / 2 <= shoulder_size.x / 2 - led_hole_wall,
    "the LEDs' holes break through the button's sides");
assert(min([for (y = korry_led_y) abs(y)]) - led_counterbore / 2 - lead_in >= socket_size.y / 2 + lead_in + 0.6,
    "the LEDs' counterbores break into the stem's socket");
assert(led_counterbore_top + (led_counterbore - led_hole) / 2 <= shoulder_height,
    "the LEDs' counterbores reach above the button's shoulder");
assert(max([for (y = korry_led_y) abs(y)]) + led_counterbore / 2 + lead_in <= shoulder_size.y / 2 - 0.5,
    "the LEDs' counterbores break through the button's shoulder");
assert(min([for (y = korry_led_y) abs(y)]) - led_leg_hole / 2 >= push_body / 2, "the LEDs' legs touch the switch's body");
assert(led_flange_dia / 2 - led_leg_hole / 2 >= 0.5, "the spacer doesn't hold the LEDs' flanges");
assert(spacer_size.x <= housing_bore.x - 2 * spacer_clearance && spacer_size.y <= housing_bore.y - 2 * spacer_clearance,
    "the spacer doesn't fit in the housing");
assert(slot_x - tab_width / 2 >= housing_bore.x / 2 && slot_x + tab_width / 2 <= housing_size.x / 2,
    "the tabs aren't under the housing's walls");
assert(tab_depth < pcb_thickness, "the tabs stick out of the board's back");
assert(housing_size.x <= outline.x && housing_size.y <= outline.y, "the housing is larger than the footprint's outline");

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
        for (x = switches_x) translate([x, 0]) korry_lead_in(socket_size, socket_top);
        for (led = leds) translate(led) {
            y = led.y;
            // The counterbore for the LED's flange, with a lead-in, and its hole above, past a 45° step
            translate([0, 0, -0.01]) cylinder(h=lead_in + 0.01, d1=led_counterbore + 2 * lead_in + 0.02, d2=led_counterbore);
            translate([0, 0, -0.01]) cylinder(h=led_counterbore_top + 0.01, d=led_counterbore);
            translate([0, 0, led_counterbore_top - 0.01])
                cylinder(h=(led_counterbore - led_hole) / 2 + 0.01, d1=led_counterbore + 0.02, d2=led_hole);
            translate([0, 0, -0.01]) cylinder(h=led_hole_top + 0.02, d=led_hole);
            // Its window, under its half of the legend, or a FIRE button's whole legend: the hole is wider than the
            // window on the button's side, so it is cut there, above the shoulder, to leave the button its wall. The
            // cut comes in at 45° under the shoulder's top: the wall prints on it, not over the hole
            intersection() {
                hull() {
                    translate([0, 0, led_hole_top]) cylinder(h=0.01, d=led_hole);
                    if (fire)
                        translate([-window.x / 2 - led.x, -window.y / 2 - led.y, window_top])
                            cube([window.x, window.y, 0.01]);
                    else
                        translate([-window.x / 2, (y > 0 ? button_divider / 2 : -button_divider / 2 - window.y) - y, window_top])
                            cube([window.x, window.y, 0.01]);
                }
                translate(-led) {
                    hull() {
                        linear_extrude(led_hole_top)
                            square(button_size - [2, 2] * (led_hole_wall - shoulder_height + led_hole_top), center=true);
                        linear_extrude(shoulder_height) square(button_size - [2, 2] * led_hole_wall, center=true);
                    }
                    linear_extrude(button_height) square(button_size - [2, 2] * led_hole_wall, center=true);
                }
            }
        }
        // The legend's recess
        translate([0, 0, legend_bottom]) linear_extrude(legend_depth + 0.01) square(legend_size, center=true);
    }
}

// The legend, a transparent sheet, in its recess
module korry_legend() {
    color("#ffe", 0.5) translate([0, 0, legend_bottom])
        linear_extrude(0.2) square(legend_size - [1, 1] * legend_fit, center=true);
}

// The housing, on the board
module korry_housing() {
    color("#222") {
        linear_extrude(housing_height) difference() {
            rounded_square(x=housing_size.x, y=housing_size.y, r=1);
            rounded_square(x=housing_bore.x, y=housing_bore.y, r=1 + shoulder_clearance);
        }
        // A tab in each slot
        for (x = [slot_x, -slot_x])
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
    color("#222") linear_extrude(spacer_height) difference() {
        rounded_square(x=spacer_size.x, y=spacer_size.y, r=1);
        for (x = switches_x) translate([x, 0]) square(switch_hole, center=true);
        // The slot each LED's legs go through, open into its switch's hole
        for (led = leds) translate([led.x, 0])
            hull() for (x = [-korry_led_pad_x, korry_led_pad_x], end = [0, led.y]) translate([x, end]) circle(d=led_leg_hole);
    }
}

// --- The rest of the assembly, to check the fit

module korry_board(size=outline + [8, 10]) {
    color("green") translate([0, 0, -pcb_thickness]) linear_extrude(pcb_thickness) difference() {
        square(size, center=true);
        for (x = [slot_x, -slot_x])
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

module korry_faceplate(size=outline + [8, 10]) {
    translate([0, 0, board_gap]) {
        color("grey", 0.6) difference() {
            translate([-size.x / 2, -size.y / 2, 0]) cube([size.x, size.y, backplate_thickness]);
            if (fire) fire_hole(); else korry_hole();
        }
        if (fire) fire_outline(); else korry_outline();
    }
}

// Everything at rest, the button `pushed` mm further in; `section` cuts it in half along y, through the right switch
module korry_assembly(pushed=0, section=false) {
    intersection() {
        union() {
            korry_board();
            for (x = switches_x) translate([x, 0]) korry_push_switch(button_preload + pushed);
            for (led = leds) translate([led.x, led.y, led_base]) korry_led();
            korry_spacer();
            korry_housing();
            translate([0, 0, button_bottom - pushed]) {
                korry_button();
                korry_legend();
            }
            korry_faceplate();
        }
        if (section) translate([max(switches_x), -50, -50]) cube(100);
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
