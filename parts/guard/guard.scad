// A guard for the panels' guarded controls (panel/overhead/controls.md lists them, with their colours): a printed
// flip-up cover over a Korry or a toggle, hinged on two blocks screwed to the faceplate's front. A guarded round
// pushbutton stands in a Korry's outline, under a Korry's cover.
//
// - The blocks stand on the faceplate either side of the cover's hinge. An M3 countersunk screw comes through the
//   faceplate from behind, its head flush with the faceplate's back, into a heat-set insert in the block's bottom:
//   nothing shows on the front, and nothing reaches toward the board. A pin, a piece of 1.75 mm filament, goes
//   through both blocks and the cover's barrel. Print a pair of blocks per guard, on their bottom: they need no
//   supports.
// - The Korry's cover sits on the Korry's outline, over its button; its tab, at the front, lifts it. The toggle's
//   is a cup on the toggle's ring, tall enough for the lever.
// - A cheek at each end of the cover's barrel faces a block. A 3 x 2 mm magnet in the cheek and one in the block
//   hold the cover closed: the block's sits a little lower, so it pulls the cover down onto the outline. The
//   overhead faces down, so gravity opens the cover, and holds it open; on a bench, it lies back on the faceplate.
// - Print the covers face up, in the colour controls.md gives them (red, black or clear PETG): they need no
//   supports.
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
part = "assembly";  // [assembly, korry, switch, blocks]
// The assembly's control
control = "korry";  // [korry, switch]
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
// The Korry's button, as korry.scad makes it: its face above the faceplate, at rest, and its size
korry_button_protrusion = 2.5;
korry_button = 14.7;
// The toggle's lever, at rest: its tip's height above the faceplate (an estimate, from photos: measure a mounted one),
// and its width there
lever_height = 25;
lever_tip = 4;
// The toggle's bushing (M12) and its nut, in the faceplate's counterbore
bushing_height = 8;

/* [Cover] */
clearance = 0.5;  // around the button or the lever
gap = 0.3;  // between the cover's ends and the blocks
cover_wall = 1.25;  // the Korry's cover, standing on the outline
cover_top = 1.2;
barrel_wall = 1;  // around the pin
cheek = 2.6;  // the cheeks' thickness, at the barrel's ends: the magnet and a skin
tab = 2;  // the Korry cover's tab, at its front
tab_width = 8;
cup_wall = 1.2;  // the toggle's cover
cup_roof = 3.5;  // the radius of its flat roof, over the lever's tip; 45° down to its side from there

/* [Block] */
block_wall = 0.6;  // between the block's holes, and over the magnet
block_edge = 0.6;  // the chamfer on its top edges
magnet_preload = 0.3;  // the cover's magnet stands this much higher than the block's, when closed

/* [Hidden] */
include <../../panel/commons/panels.scad>

$fa = 6;
$fs = 0.2;

// The hinge: its axis's height, over the Korry's button and the inserts' holes, and the barrel around the pin
barrel_r = (pin_dia + pin_clearance) / 2 + barrel_wall;
barrel_end = guard_block_x - gap;  // each end's x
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
insert_x = guard_block_x + guard_block_width / 2;
insert_y = guard_block_back - guard_block_length / 2;

// The Korry's cover: standing on the outline, over the button and its clearance
outline = korry_width + outline_distance;  // the outline's outer size
cover_inside = korry_button + 2 * clearance;
cover_height = korry_button_protrusion + clearance + cover_top;

// The toggle's cover: a cup on the ring, its roof over the lever's tip
ring = (switch_dia_big + outline_distance) / 2;  // the ring's outer radius
cup_inside = ring - cup_wall;
cup_top = lever_height + clearance;  // inside
cup_shoulder = cup_top - (cup_inside - cup_roof);  // where the roof starts, 45° up to the flat

assert(pocket_depth + 0.4 <= cheek, "the cheeks are too thin for the magnets");
assert(cover_magnet_z - pocket / 2 - block_wall >= korry_button_protrusion + clearance,
    "the Korry cover's cheeks come down onto its button");
assert(axis_z - barrel_r >= korry_button_protrusion + clearance, "the barrel is too low over the Korry's button");
assert(guard_hinge_korry + barrel_r <= korry_width / 2 + outline_distance - 0.1, "the barrel reaches the Korry's label");
assert(guard_block_back >= block_pin / 2 + 1, "the pin is too close to the block's back");
assert(block_front >= -magnet_y + pocket / 2 + block_wall, "the magnet is too close to the block's front");
assert(block_magnet_z - pocket / 2 >= insert_top + 0.4, "the magnet's pocket reaches the insert's hole");
assert(guard_block_width / 2 - insert_dia / 2 >= 1.4, "the insert's walls are too thin across");
assert(min(block_front + insert_y, guard_block_back - insert_y) - insert_dia / 2 >= 1.4,
    "the insert's walls are too thin along");
assert(cup_inside >= switch_dia_big / 2 + 0.2, "the toggle's cover doesn't clear its counterbore");
assert(cup_roof >= lever_tip / 2 + clearance, "the toggle's cover's roof doesn't clear its lever");
assert(cup_shoulder >= bushing_height + clearance, "the toggle's cover's roof comes down onto its bushing");
assert(guard_hinge_switch - barrel_r >= ring, "the toggle's barrel stands over its ring");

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
        translate([0, axis, axis_z]) along_x(guard_block_x - 1, guard_block_x + guard_block_width + 1) circle(d=block_pin);
        translate([guard_block_x - 0.01, axis + magnet_y, block_magnet_z])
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

// The Korry's: a lid on the outline, its tab at the front, its barrel over the outline's top
module korry_cover() {
    axis = guard_hinge_korry;
    color("#c62828", 0.8) difference() {
        union() {
            translate([0, 0, outline_height])
                linear_extrude(cover_height - outline_height) rounded_square(x=outline, y=outline, r=1);
            // The tab, chamfered underneath
            translate([0, -outline / 2, 0]) hull() {
                translate([-tab_width / 2, -tab, cover_height - cover_top]) cube([tab_width, tab, cover_top]);
                translate([-tab_width / 2, 0, cover_height - cover_top - tab]) cube([tab_width, 0.01, tab + cover_top]);
            }
            barrel(axis);
        }
        // Inside, over the button
        translate([0, 0, -0.01])
            linear_extrude(cover_height - cover_top + 0.01) rounded_square(x=cover_inside, y=cover_inside, r=1);
        // The back's lower edge, behind the axis, which dips as the cover opens
        translate([0, outline / 2, outline_height]) rotate([45, 0, 0]) cube([outline + 1, 1, 1], center=true);
        barrel_holes(axis);
    }
}

// The cup's inside, as a profile to turn around z
module cup_inside_profile() {
    polygon([[0, -1], [cup_inside, -1], [cup_inside, cup_shoulder], [cup_roof, cup_top], [0, cup_top]]);
}

// The toggle's: a cup on the ring, over the lever, and an arm out to its barrel past the ring
module switch_cover() {
    axis = guard_hinge_switch;
    color("#c62828", 0.8) difference() {
        union() {
            rotate_extrude() intersection() {
                offset(delta=cup_wall) cup_inside_profile();
                translate([0, outline_height]) square([ring, cup_top + cup_wall]);
            }
            barrel(axis);
            difference() {
                hull() {
                    translate([0, axis, axis_z]) along_x(-barrel_end, barrel_end) circle(r=barrel_r);
                    translate([-barrel_end, cup_inside - 3, axis_z - barrel_r]) cube([2 * barrel_end, 1, 2 * barrel_r]);
                }
                translate([0, 0, -1]) cylinder(h=cup_top + 2, r=cup_inside);
            }
        }
        rotate_extrude() cup_inside_profile();
        barrel_holes(axis);
    }
}

// --- The assembly, to check the fit

module faceplate_piece(size=44) {
    translate([0, 0, -backplate_thickness]) {
        color("grey", 0.6) difference() {
            translate([-size / 2, -size / 4, 0]) cube([size, size, backplate_thickness]);
            if (control == "korry") korry_hole(guard=true); else switch_hole(guard=true);
        }
        if (control == "korry") korry_outline(text="MAN ON", text_right="AUTO", text_right_direction="ttb", guard=true);
        else switch_outline(text_right_up="AGENT1", text_right_down="AGENT2");
    }
}

module control_stand_in() {
    if (control == "korry")
        color("#444") linear_extrude(korry_button_protrusion) rounded_square(x=korry_button, y=korry_button, r=0.8);
    else color("silver") {
        translate([0, 0, -2]) cylinder(h=bushing_height + 2, d=12);
        translate([0, 0, -2]) cylinder(h=2, d=18, $fn=6);
        cylinder(h=lever_height, d1=5, d2=lever_tip);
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
        color("#888") translate([side * (guard_block_x + magnet_height / 2), axis + magnet_y, block_magnet_z])
            rotate([0, 90, 0]) cylinder(h=magnet_height, d=magnet_dia, center=true);
    }
    color("white") translate([0, axis, axis_z])
        along_x(-guard_block_x - guard_block_width, guard_block_x + guard_block_width) circle(d=pin_dia);
}

module assembly() {
    axis = control == "korry" ? guard_hinge_korry : guard_hinge_switch;
    intersection() {
        union() {
            faceplate_piece();
            control_stand_in();
            blocks(axis);
            hardware(axis);
            opened(axis, open) {
                if (control == "korry") korry_cover(); else switch_cover();
                for (side = [-1, 1]) color("#888")
                    translate([side * (barrel_end - magnet_height / 2), axis + magnet_y, cover_magnet_z])
                        rotate([0, 90, 0]) cylinder(h=magnet_height, d=magnet_dia, center=true);
            }
        }
        if (section) translate([-100, -50, -50]) cube(100);
    }
}

// --- As printed: the covers face up, standing on their rims; the blocks on their bottoms, side by side

assert(part == "assembly" || part == "korry" || part == "switch" || part == "blocks", str("no such part: ", part));
if (part == "korry")
    translate([0, 0, -outline_height]) korry_cover();
else if (part == "switch")
    translate([0, 0, -outline_height]) switch_cover();
else if (part == "blocks")
    translate([0, -guard_hinge_korry, 0]) {
        translate([-guard_block_x + 1, 0, 0]) block(guard_hinge_korry);
        translate([guard_block_x - 1, 0, 0]) mirror([1, 0, 0]) block(guard_hinge_korry);
    }
else
    assembly();
