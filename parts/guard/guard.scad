// A guard for the panels' guarded controls (panel/overhead/controls.md lists them, with their colours): a printed
// flip-up cover over a Korry, a FIRE pushbutton or a toggle, hinged on two blocks screwed to the faceplate's front. A
// guarded round pushbutton stands in a Korry's outline, under a Korry's cover.
//
// - The blocks stand on the faceplate either side of the cover's hinge. An M3 countersunk screw comes through the
//   faceplate from behind, its head flush with the faceplate's back, into a heat-set insert in the block's bottom:
//   nothing shows on the front, and nothing reaches toward the board. A pin, a piece of 1.75 mm filament, goes
//   through both blocks and the cover's barrel. Print a pair of blocks per guard, on their bottom: they need no
//   supports.
// - The Korry's cover sits on the Korry's outline, over its button; its tab, at the front, lifts it. The FIRE
//   pushbutton's is the same, as wide as its outline, its blocks further out.
// - The toggle's is a flat plate over the toggle, hinged at its side, as the A320's CARGO SMOKE discharge
//   switches' (panel/overhead/screenshots/msfs-cargo-smoke-guards.png): a notch in its free edge closes around the lever, its V
//   guiding the lever to the middle, and its sides keep the lever from moving, up or down. A wall carries the plate
//   up from the barrel, over the toggle's bushing; a lip under the wall, ahead of the hinge, rests on the faceplate
//   outside the toggle's ring. The faceplate turns the toggle's blocks to its left or right (switch_hole's `hinge`):
//   this file draws every guard with its hinge above the control, at +y.
// - A cheek at each end of the cover's barrel faces a block. A 3 x 2 mm magnet in the cheek and one in the block
//   hold the cover closed: the block's sits a little lower, so it pulls the cover down onto the outline. The
//   overhead faces down, so gravity opens the cover, and holds it open; on a bench, it lies back on the faceplate.
// - Print the Korry's and the FIRE pushbutton's covers face up, and the toggle's on its plate's top, in the colour
//   controls.md gives them (red, black or clear PETG): they need no supports.
//
// Assemble: press an insert into each block's bottom with a soldering iron, and glue a magnet into each block's
// and each cheek's pocket, a cheek's facing its block's (mind their poles). Screw the blocks on, put the cover
// between them, and push the pin through all three; cut it flush.
//
// Open this file to see a guard on its piece of faceplate. Pick a part to print in the Customizer, or on the command
// line (`make parts` renders them all):
//   openscad --hardwarnings --backend=manifold -D 'part="korry"' -o guard-korry.stl guard.scad
//
// Coordinates in mm: origin at the control's center on the faceplate's front, z up, y up as on the faceplate (the
// hinge at +y). The blocks' places (guard_block_*, guard_hinge_*) and the faceplate's dimensions come from
// panels.scad, which cuts the blocks' screw holes.

/* [Show] */
// The assembly, or a part as printed
part = "assembly";  // [assembly, korry, fire, switch, blocks]
// The assembly's control: a toggle's guard is hinged on its left
control = "korry";  // [korry, fire, switch]
// The assembly's cover, opened this far
open = 0;  // [0:5:180]
// Cut the assembly in half, to see inside
section = false;

/* [Hardware] */
pin_dia = 1.75;  // a piece of filament
pin_fit = 0.05;  // added to the pin, through the blocks: snug, as printed holes come out smaller
pin_clearance = 0.3;  // added to the pin, through the cover's barrel: it turns on the pin
// An M3 heat-set insert, short: its hole
insert_dia = 4;
insert_length = 3;
screw_length = 6;  // M3 countersunk (ISO 10642), head included: through the faceplate, into the insert
magnet_dia = 3;
magnet_height = 2;
magnet_fit = 0.15;  // added to each pocket's diameter and depth: the magnets are glued in

/* [Controls] */
// The Korry's button, as korry.scad makes it: its face above the faceplate, at rest, and its size. The FIRE
// pushbutton's stands as far out, as much smaller than its hole.
korry_button_protrusion = 2.5;
korry_button = 14.7;
// The toggle's lever, at rest: its tip's height above the faceplate (an estimate from photos, with a 15 mm board_gap:
// measure a mounted one), and its width there and at its bushing. The toggle stands on the board: a larger board_gap
// lowers its heights above the faceplate.
lever_height = 22;
lever_tip = 4;
lever_base = 5;
// The toggle's bushing (M12) and its nut, in the faceplate's counterbore
bushing_height = 5;

/* [Cover] */
clearance = 0.5;  // around the button or the lever
gap = 0.3;  // between the cover's ends and the blocks
cover_wall = 1.25;  // the Korry's cover, standing on the outline
cover_top = 1.2;
barrel_wall = 1;  // around the pin
cheek = 2.6;  // the cheeks' thickness, at the barrel's ends: the magnet and a skin
tab = 2;  // the Korry cover's tab, at its front
tab_width = 8;
// The toggle's cover: its plate, its notch, round around the lever then opening into a V out to the plate's free
// edge, and the lip under its wall
plate = 2;  // thick
plate_rise = 4;  // its underside, above the bushing
plate_front = 8;  // its free edge, past the lever's axis
notch = 5.6;  // across, around the lever
notch_straight = 3;  // from the lever's axis, before the V
notch_mouth = 11;  // the V, at the free edge
lip = 1.2;  // tall, over the ring's outline

/* [Block] */
block_wall = 0.6;  // between the block's holes, and over the magnet
block_edge = 0.6;  // the chamfer on its top edges
magnet_preload = 0.3;  // the cover's magnet stands this much higher than the block's, when closed

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

assert(part == "assembly" || part == "korry" || part == "fire" || part == "switch" || part == "blocks",
    str("no such part: ", part));
assert(control == "korry" || control == "fire" || control == "switch", str("no such control: ", control));
// The guard drawn: the cover's, or the assembly's control's; its blocks' inner sides, either side of the control
kind = part == "assembly" || part == "blocks" ? control : part;
inner = kind == "fire" ? guard_block_x_fire : guard_block_x;

// The hinge: its axis's height, over the Korry's button and the inserts' holes, and the barrel around the pin
barrel_r = (pin_dia + pin_clearance) / 2 + barrel_wall;
barrel_end = inner - gap;  // each end's x
block_pin = pin_dia + pin_fit;
screw_reach = screw_length - backplate_thickness;  // past the faceplate's front, into the block
insert_top = max(insert_length, screw_reach) + 0.3;  // the insert's hole, and the screw's tip past it
axis_z = max(korry_button_protrusion + clearance + barrel_r, insert_top + block_wall + block_pin / 2);

// The magnets: their pockets, behind the blocks' inner faces and the cheeks' outer faces, ahead of the axis
pocket = magnet_dia + magnet_fit;
pocket_depth = magnet_height + magnet_fit;
magnet_y = -(block_pin / 2 + block_wall + pocket / 2);  // from the axis
block_magnet_z = insert_top + 0.5 + pocket / 2;
cover_magnet_z = block_magnet_z + magnet_preload;
block_height = block_magnet_z + pocket / 2 + block_wall;

// The blocks, from the axis; the insert in each one's middle, as panels.scad's guard_holes() puts the screw
block_front = guard_block_length - guard_block_back;
insert_x = inner + guard_block_width / 2;
insert_y = guard_block_back - guard_block_length / 2;

// The Korry's or the FIRE pushbutton's cover, a lid: standing on the outline, over the button and its clearance
lid_face = kind == "fire" ? [fire_width, fire_height] : [korry_width, korry_heigth];  // the faceplate's hole
lid_axis = kind == "fire" ? guard_hinge_fire : guard_hinge_korry;
lid_outline = lid_face + [1, 1] * outline_distance;  // the outline's outer size
lid_button = lid_face - [1, 1] * (korry_width - korry_button);
lid_inside = lid_button + [2, 2] * clearance;
cover_height = korry_button_protrusion + clearance + cover_top;

// The toggle's cover: its plate over the bushing, and the lever there; its wall, from the plate down to the lip, as
// far ahead as the cheeks reach, and the lip outside the ring
ring = (switch_dia_big + outline_distance) / 2;  // the ring's outer radius
plate_z = bushing_height + plate_rise;
plate_top = plate_z + plate;
lever_at_plate = lever_base - (lever_base - lever_tip) * plate_z / lever_height;
wall_front = guard_hinge_switch + magnet_y - pocket / 2 - block_wall;
lip_front = ring + clearance;

assert(pocket_depth + 0.4 <= cheek, "the cheeks are too thin for the magnets");
assert(cover_magnet_z - pocket / 2 - block_wall >= korry_button_protrusion + clearance,
    "the Korry cover's cheeks come down onto its button");
assert(axis_z - barrel_r >= korry_button_protrusion + clearance, "the barrel is too low over the Korry's button");
assert(lid_axis + barrel_r <= lid_face.y / 2 + outline_distance - 0.1, "the barrel reaches the Korry's label");
assert(guard_block_back >= block_pin / 2 + 1, "the pin is too close to the block's back");
assert(block_front >= -magnet_y + pocket / 2 + block_wall, "the magnet is too close to the block's front");
assert(block_magnet_z - pocket / 2 >= insert_top + 0.4, "the magnet's pocket reaches the insert's hole");
assert(guard_block_width / 2 - insert_dia / 2 >= 1.4, "the insert's walls are too thin across");
assert(min(block_front + insert_y, guard_block_back - insert_y) - insert_dia / 2 >= 1.4,
    "the insert's walls are too thin along");
assert(guard_hinge_switch - barrel_r >= ring, "the toggle's barrel stands over its ring");
assert(notch >= lever_at_plate + 2 * clearance, "the toggle's notch doesn't clear its lever");
assert(notch_straight >= notch / 2 && notch_straight < plate_front, "the notch's V starts past the plate's edge");
assert(notch_mouth > notch && barrel_end - notch_mouth / 2 >= 2, "the plate's sides, either side of the V, are too thin");
assert(lever_height >= plate_top + 2, "the lever doesn't stand out of the toggle's plate");
assert(lip >= outline_height + 0.3, "the toggle's wall comes down onto its ring");
assert(lip_front <= guard_hinge_switch - 0.5, "the lip has no room ahead of the hinge");
assert(wall_front >= switch_dia / 2 + clearance, "the toggle's wall reaches its bushing");
// Opening, the wall's foot swings toward the toggle, at most as near as its distance to the axis
assert(guard_hinge_switch - norm([guard_hinge_switch - wall_front, axis_z - lip]) >= switch_dia / 2 + clearance,
    "the toggle's wall swings into its bushing as the cover opens");

// --- The hinge

// A profile in the y-z plane, its x along the barrel: `x0` to `x1`
module along_x(x0, x1) {
    translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(x1 - x0) children();
}

// The barrel, around the axis, and a cheek at each end with its magnet: at `axis` (y)
module barrel(axis) {
    translate([0, axis, axis_z]) {
        along_x(-barrel_end, barrel_end) circle(r=barrel_r);
        for (side = [-1, 1])
            along_x(side > 0 ? barrel_end - cheek : -barrel_end, side > 0 ? barrel_end : -barrel_end + cheek) hull() {
                circle(r=barrel_r);
                translate([magnet_y, cover_magnet_z - axis_z]) circle(d=pocket + 2 * block_wall);
            }
    }
}

// What the barrel takes out of a cover: the pin's hole, and the magnets' pockets in the cheeks
module barrel_holes(axis) {
    translate([0, axis, axis_z]) {
        along_x(-barrel_end - 1, barrel_end + 1) circle(d=pin_dia + pin_clearance);
        for (side = [-1, 1])
            translate([side * barrel_end, magnet_y, cover_magnet_z - axis_z])
                rotate([0, side * -90, 0]) translate([0, 0, -0.01]) cylinder(h=pocket_depth + 0.01, d=pocket);
    }
}

// A block, on the right of the control, its hinge's axis at `axis`: as it stands on the faceplate, and as printed
module block(axis) {
    color("#333") difference() {
        // Its top edges chamfered
        translate([insert_x, axis + insert_y, 0]) hull() {
            linear_extrude(block_height - block_edge) rounded_square(x=guard_block_width, y=guard_block_length, r=1);
            linear_extrude(block_height) rounded_square(
                x=guard_block_width - 2 * block_edge, y=guard_block_length - 2 * block_edge, r=1 - block_edge / 2);
        }
        // The insert's hole, with a lead-in, and the screw's tip past it
        translate([insert_x, axis + insert_y, 0]) {
            translate([0, 0, -0.01]) cylinder(h=insert_top + 0.01, d=screw_dia);
            translate([0, 0, -0.01]) cylinder(h=insert_length + 0.01, d=insert_dia);
            translate([0, 0, -0.01]) cylinder(h=0.4, d1=insert_dia + 0.8, d2=insert_dia);
        }
        // The pin's hole, and the magnet's pocket in the inner face
        translate([0, axis, axis_z]) along_x(inner - 1, inner + guard_block_width + 1) circle(d=block_pin);
        translate([inner - 0.01, axis + magnet_y, block_magnet_z])
            rotate([0, 90, 0]) cylinder(h=pocket_depth + 0.01, d=pocket);
    }
}

// Both blocks, around the control
module blocks(axis) {
    block(axis);
    mirror([1, 0, 0]) block(axis);
}

// A cover, opened `angle` degrees about the axis
module opened(axis, angle) {
    translate([0, axis, axis_z]) rotate([-angle, 0, 0]) translate([0, -axis, -axis_z]) children();
}

// --- The covers, closed

// The Korry's or the FIRE pushbutton's: a lid on the outline, its tab at the front, its barrel over the outline's top
module lid_cover() {
    axis = lid_axis;
    color("#c62828", 0.8) difference() {
        union() {
            translate([0, 0, outline_height])
                linear_extrude(cover_height - outline_height) rounded_square(x=lid_outline.x, y=lid_outline.y, r=1);
            // The tab, chamfered underneath
            translate([0, -lid_outline.y / 2, 0]) hull() {
                translate([-tab_width / 2, -tab, cover_height - cover_top]) cube([tab_width, tab, cover_top]);
                translate([-tab_width / 2, 0, cover_height - cover_top - tab]) cube([tab_width, 0.01, tab + cover_top]);
            }
            barrel(axis);
        }
        // Inside, over the button
        translate([0, 0, -0.01])
            linear_extrude(cover_height - cover_top + 0.01) rounded_square(x=lid_inside.x, y=lid_inside.y, r=1);
        // The back's lower edge, behind the axis, which dips as the cover opens
        translate([0, lid_outline.y / 2, outline_height]) rotate([45, 0, 0]) cube([lid_outline.x + 1, 1, 1], center=true);
        barrel_holes(axis);
    }
}

// The toggle's notch, from the lever's axis out through the plate's free edge
module notch() {
    circle(d=notch);
    polygon([
        [notch / 2, 0],
        [notch / 2, -notch_straight],
        [notch_mouth / 2, -plate_front - 1],
        [-notch_mouth / 2, -plate_front - 1],
        [-notch / 2, -notch_straight],
        [-notch / 2, 0],
    ]);
}

// The toggle's: its wall up from the barrel, the lip at its foot, and the plate over the toggle. Nothing but the
// barrel stands behind the axis below it, where the cover dips as it opens; ahead of it, the cover rises
module switch_cover() {
    axis = guard_hinge_switch;
    color("#c62828", 0.8) difference() {
        union() {
            barrel(axis);
            along_x(-barrel_end, barrel_end) {
                translate([lip_front, 0]) square([axis - lip_front, lip + 0.01]);
                translate([wall_front, lip]) square([axis - wall_front, plate_top - lip]);
                translate([axis - 0.01, axis_z]) square([barrel_r + 0.01, plate_top - axis_z]);
            }
            translate([0, 0, plate_z]) linear_extrude(plate) difference() {
                translate([-barrel_end, -plate_front]) square([2 * barrel_end, axis + barrel_r + plate_front]);
                notch();
            }
        }
        barrel_holes(axis);
    }
}

// --- The assembly, to check the fit

module faceplate_piece(size=kind == "fire" ? [70, 44] : [44, 44]) {
    translate([0, 0, -backplate_thickness]) {
        color("grey", 0.6) difference() {
            translate([-size.x / 2, kind == "switch" ? -size.y / 2 : -size.y / 4, 0]) cube([size.x, size.y, backplate_thickness]);
            if (kind == "korry") korry_hole(guard=true);
            else if (kind == "fire") fire_hole(guard=true);
            else switch_hole(guard=true);
        }
        if (kind == "korry") korry_outline(text="MAN ON", text_right="AUTO", text_right_direction="ttb", guard=true);
        else if (kind == "fire") fire_outline();
        else switch_outline(text_right_up="AGENT1", text_right_down="AGENT2");
    }
}

module control_stand_in() {
    if (kind != "switch")
        color("#444") linear_extrude(korry_button_protrusion) rounded_square(x=lid_button.x, y=lid_button.y, r=0.8);
    else color("silver") {
        translate([0, 0, -2]) cylinder(h=bushing_height + 2, d=12);
        translate([0, 0, -2]) cylinder(h=2, d=18, $fn=6);
        cylinder(h=lever_height, d1=lever_base, d2=lever_tip);
    }
}

// The screws, the inserts, the magnets and the pin
module hardware(axis) {
    for (side = [-1, 1]) {
        color("silver") translate([side * insert_x, axis + insert_y, -backplate_thickness]) {
            cylinder(h=(screw_head_dia - screw_dia) / 2, d1=6, d2=3);
            cylinder(h=screw_length, d=3);
        }
        color("goldenrod") translate([side * insert_x, axis + insert_y, 0]) cylinder(h=insert_length, d=insert_dia);
        color("#888") translate([side * (inner + magnet_height / 2), axis + magnet_y, block_magnet_z])
            rotate([0, 90, 0]) cylinder(h=magnet_height, d=magnet_dia, center=true);
    }
    color("white") translate([0, axis, axis_z])
        along_x(-inner - guard_block_width, inner + guard_block_width) circle(d=pin_dia);
}

// The guard, its hinge above the control, or for a toggle on its left, as the faceplate turns its blocks
module assembly() {
    axis = kind == "switch" ? guard_hinge_switch : lid_axis;
    intersection() {
        union() {
            faceplate_piece();
            control_stand_in();
            rotate(kind == "switch" ? 90 : 0) {
                blocks(axis);
                hardware(axis);
                opened(axis, open) {
                    if (kind == "switch") switch_cover(); else lid_cover();
                    for (side = [-1, 1]) color("#888")
                        translate([side * (barrel_end - magnet_height / 2), axis + magnet_y, cover_magnet_z])
                            rotate([0, 90, 0]) cylinder(h=magnet_height, d=magnet_dia, center=true);
                }
            }
        }
        if (section) translate([-100, -50, -50]) cube(100);
    }
}

// --- As printed: the Korry's and the FIRE pushbutton's covers face up, standing on their rims; the toggle's on its
// plate's top; the blocks on their bottoms, side by side

if (part == "korry" || part == "fire")
    translate([0, 0, -outline_height]) lid_cover();
else if (part == "switch")
    translate([0, 0, plate_top]) rotate([180, 0, 0]) switch_cover();
else if (part == "blocks")
    translate([0, -guard_hinge_korry, 0]) {
        translate([-inner + 1, 0, 0]) block(guard_hinge_korry);
        translate([inner - 1, 0, 0]) mirror([1, 0, 0]) block(guard_hinge_korry);
    }
else
    assembly();
