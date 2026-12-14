include <BOSL2/std.scad>


backplate_thickness=3;
// From the board's front to the faceplate's back, the standoffs' length (parts/standoff/standoff.scad prints them):
// set by the tallest part on the board's front, the rotary selector (an RS264, a Lorlin CK clone: its body and plate
// 14.3 mm by its drawing, 14.5 as measured), with some play, at a length standoffs are sold in. Every part on the
// board's front fits under it.
board_gap=15;
// The markings, raised on the plate's face. The faceplate is printed in clear PLA or PETG, painted grey, and its
// markings sanded back to the clear plastic, for the backlight to shine through: as wide, tall and bold as on a
// bought lights panel that came out readable that way. Lines are outline_width wide, outline_height tall. A control's
// labels are text_size high (capitals 2.8 mm, strokes about 0.55 mm), their baselines text_pitch apart when two are
// stacked; larger labels and names take their own size.
outline_height=.8;
outline_width=.8;
outline_distance=3;
font="Liberation Sans:style=Bold";
text_size=2.9;
text_pitch=4.4;

korry_heigth=15;
korry_width=15;

// The A320's FIRE pushbutton (ENG 1, APU, ENG 2): a wide button on two Korry switches side by side
// (parts/korry-switch/korry.scad, control="fire")
fire_width=40;
fire_height=20;

switch_dia=12;
switch_dia_big=20;

// Round pushbutton: a printed cap on a 6 x 6 mm tactile switch's tall actuator (parts/pushbutton/pushbutton.scad),
// through a round hole, in a ring as wide as a Korry's outline (the A320's bezel), or a smaller one
pushbutton_dia=7;
pushbutton_ring=18;
pushbutton_ring_small=11;

pot_dia=7;
pot_dia_big=12;

// 7-segment display window: digits side by side (Kingbright SC39-11, 0.39")
display_digit_pitch=10.5;
display_height=12;

// Rotary selector: a Lorlin CK series 1P12T switch (the board's footprint), M10 x 0.75 bushing.
// Its anti-rotation pin goes through a hole beside the bushing, in the gap between positions
// 1 and 12: to the right, as the board's footprint is placed. Positions spread over selector_span degrees.
selector_dia=10.3;
selector_dia_big=16;
selector_pin_dia=3.2;
selector_pin_distance=9.5;
selector_pin_angle=0;
selector_span=90;

// Guards: a flip-up cover over a guarded control (parts/guard/guard.scad), its hinge's pin through two blocks
// beside it, on the faceplate's front. Each block is held by an M3 countersunk screw from the faceplate's back,
// into a heat-set insert in the middle of its bottom. The blocks are guard_block_width across and
// guard_block_length along the control, their inner sides guard_block_x from its center, and reach
// guard_block_back behind the hinge's axis. The axis runs guard_hinge_korry above a Korry's center (or a guarded
// round pushbutton's, in a Korry's outline), inside its outline, so that the hinge stays under its label, or
// guard_hinge_switch beside a toggle's, past its ring, on its left or right: its flat cover hinges at its side.
// A FIRE pushbutton's blocks stand guard_block_x_fire either side, its axis guard_hinge_fire above it, as a Korry's
// stand around its outline. A Korry's label on its right moves out past the block.
guard_block_width=7;
guard_block_length=7.4;
guard_block_x=9.5;
guard_block_back=2.1;
guard_hinge_korry=8.3;
guard_hinge_switch=14.6;
guard_block_x_fire=22;
guard_hinge_fire=10.8;

tolerance=.1;

module rounded_square(x, y, r, center=true) {
    hull() {
        if (center == true) {
            translate([-(x/2)+r, -(y/2)+r])
                circle(r=r);
            translate([-(x/2)+r, (y/2)-r])
                circle(r=r);
            translate([(x/2)-r, -(y/2)+r])
                circle(r=r);
            translate([(x/2)-r, (y/2)-r])
                circle(r=r);
        } else {
            translate([r, r])
                circle(r=r);
            translate([x-r, r])
                circle(r=r);
            translate([x-r, y-r])
                circle(r=r);
            translate([r, y-r])
                circle(r=r);
        }
    }
}

module rounded_square_perimeter(x, y, r, w) {
    difference() {
        rounded_square(x=x, y=y, r=r);
        rounded_square(x=x-2*w, y=y-2*w, r=r-w);
    }
}


module korry_outline(text="", text_right="", text_right_direction="ltr", guard=false) {
    color("white")
    up(backplate_thickness)
    linear_extrude(outline_height)
    union() {
        translate([0, korry_width/2+outline_distance])
            text(text, size=text_size, font=font, halign="center");
        translate([(guard ? guard_block_x+guard_block_width : korry_width/2+outline_distance)+1, 0])
            text(text_right, size=text_size, font=font, halign="left", valign="center", direction=text_right_direction);
        rounded_square_perimeter(x=korry_width+outline_distance, y=korry_heigth+outline_distance, r=1, w=outline_width);
    }
}

module korry_hole(guard=false) {
    color("grey")
    down(1)
    linear_extrude(backplate_thickness+2)
    rounded_square(x=korry_width+tolerance, y=korry_heigth+tolerance, r=1);
    if (guard)
        guard_holes(guard_hinge_korry);
}

// The FIRE pushbutton: a Korry's outline and hole, as wide as the button, under its guard
module fire_outline() {
    color("white")
    up(backplate_thickness)
    linear_extrude(outline_height)
    rounded_square_perimeter(x=fire_width+outline_distance, y=fire_height+outline_distance, r=1, w=outline_width);
}

module fire_hole(guard=false) {
    color("grey")
    down(1)
    linear_extrude(backplate_thickness+2)
    rounded_square(x=fire_width+tolerance, y=fire_height+tolerance, r=1);
    if (guard)
        guard_holes(guard_hinge_fire, guard_block_x_fire);
}

module switch_outline(text_top_1="", text_top_2="", text_right_up="", text_right="", text_right_down="", text_bottom="", text_right_direction="ltr") {
    color("white")
    up(backplate_thickness)
    linear_extrude(outline_height)
    union() {
        difference() {
            circle(d=switch_dia_big+outline_distance);
            circle(d=switch_dia_big+outline_distance-2*outline_width);
        }
        translate([0, switch_dia_big/2+outline_distance+text_pitch])
            text(text_top_1, size=text_size, font=font, halign="center");
        translate([0, switch_dia_big/2+outline_distance])
            text(text_top_2, size=text_size, font=font, halign="center");
        
        translate([switch_dia_big/2+outline_distance, switch_dia_big/2+outline_distance-5.5])
            text(text_right_up, size=text_size, font=font, halign="left", valign="center", direction=text_right_direction);
        translate([switch_dia_big/2+outline_distance, 0])
            text(text_right, size=text_size, font=font, halign="left", valign="center", direction=text_right_direction);
        translate([switch_dia_big/2+outline_distance, -(switch_dia_big/2+outline_distance-5.5)])
            text(text_right_down, size=text_size, font=font, halign="left", valign="center", direction=text_right_direction);
        
        translate([0, -switch_dia_big/2-outline_distance])
            text(text_bottom, size=text_size, font=font, halign="center", valign="top");
    }
}

// A guarded toggle's guard hinges on its left or right (`hinge`)
module switch_hole(guard=false, hinge="left") {
    assert(hinge == "left" || hinge == "right", str("a guard hinges on the left or the right, not ", hinge));
    color("grey") union() {
        down(1)
            cylinder(h=backplate_thickness+2, d=switch_dia+tolerance);
        up(1)
            cylinder(h=backplate_thickness, d=switch_dia_big);
    }
    if (guard)
        rotate(hinge == "left" ? 90 : -90) guard_holes(guard_hinge_switch);
}

// A guarded one stands in a square housing, as the A320's, under a Korry's guard: it takes a Korry's outline and
// labels, its right label past the guard's block
module pushbutton_outline(text="", ring=pushbutton_ring, text_right="", text_right_direction="ltr", guard=false) {
    if (guard)
        korry_outline(text=text, text_right=text_right, text_right_direction=text_right_direction, guard=true);
    else
        color("white")
        up(backplate_thickness)
        linear_extrude(outline_height)
        union() {
            translate([0, ring/2+2])
                text(text, size=text_size, font=font, halign="center");
            difference() {
                circle(d=ring);
                circle(d=ring-2*outline_width);
            }
        }
}

module pushbutton_hole(guard=false) {
    color("grey")
    down(1)
    cylinder(h=backplate_thickness+2, d=pushbutton_dia+tolerance);
    if (guard)
        guard_holes(guard_hinge_korry);
}

module pot_outline(text_top_1="", text_top_2="", text_bottom_left="", text_bottom_right="") {
    color("white")
    up(backplate_thickness)
    linear_extrude(outline_height)
    union() {
        translate([0, pot_dia_big/2+outline_distance+text_pitch])
            text(text_top_1, size=text_size, font=font, halign="center");
        translate([0, pot_dia_big/2+outline_distance])
            text(text_top_2, size=text_size, font=font, halign="center");

        translate([-pot_dia_big/2-outline_distance, -pot_dia_big/2-outline_distance])
            text(text_bottom_left, size=text_size, font=font, halign="center");
        translate([pot_dia_big/2+outline_distance, -pot_dia_big/2-outline_distance])
            text(text_bottom_right, size=text_size, font=font, halign="center");
        
        path = arc(r=pot_dia_big/2+outline_distance, angle=240, start=-30);
stroke(path, width=outline_width, endcap1="arrow2", endcap2="butt");

    }
}

module pot_hole() {
    color("grey") union() {
        down(1)
            cylinder(h=backplate_thickness+2, d=pot_dia+tolerance);
        up(1)
            cylinder(h=backplate_thickness, d=pot_dia_big);
    }
}

module selector_outline(text_top_1="", positions=[], span=selector_span) {
    r = selector_dia_big/2+outline_distance;
    n = len(positions);
    color("white")
    up(backplate_thickness)
    linear_extrude(outline_height)
    union() {
        translate([0, r+8])
            text(text_top_1, size=text_size, font=font, halign="center");
        if (n > 0) for (i = [0:n-1]) {
            a = n == 1 ? 90 : 90 + span/2 - i*span/(n-1);
            rotate(a) translate([r-1, -outline_width/2])
                square([2, outline_width]);
            translate([(r+4)*cos(a), (r+4)*sin(a)])
                text(positions[i], size=text_size, font=font, halign="center", valign="center");
        }
    }
}

module selector_hole() {
    color("grey") union() {
        down(1)
            cylinder(h=backplate_thickness+2, d=selector_dia+tolerance);
        up(1)
            cylinder(h=backplate_thickness, d=selector_dia_big);
        rotate(selector_pin_angle) translate([selector_pin_distance, 0]) down(1)
            cylinder(h=backplate_thickness+2, d=selector_pin_dia+tolerance);
    }
}

module display_outline(digits=3, text="", unit="") {
    w = digits*display_digit_pitch+2;
    color("white")
    up(backplate_thickness)
    linear_extrude(outline_height)
    union() {
        rounded_square_perimeter(x=w+outline_distance, y=display_height+outline_distance, r=1, w=outline_width);
        translate([0, display_height/2+outline_distance])
            text(text, size=text_size, font=font, halign="center");
        translate([w/2+outline_distance/2+1, display_height/2-2])
            text(unit, size=text_size, font=font, halign="left");
    }
}

module display_hole(digits=3) {
    color("grey")
    down(1)
    linear_extrude(backplate_thickness+2)
    rounded_square(x=digits*display_digit_pitch+2+tolerance, y=display_height+tolerance, r=1);
}

// A countersunk M3 hole, for a flat head screw through the faceplate into the PCB's standoff
screw_dia=3.4;
screw_head_dia=6.6;

module screw_hole() {
    color("grey") union() {
        down(1)
            cylinder(h=backplate_thickness+2, d=screw_dia);
        translate([0, 0, backplate_thickness-(screw_head_dia-screw_dia)/2])
            cylinder(h=(screw_head_dia-screw_dia)/2+0.01, d1=screw_dia, d2=screw_head_dia);
    }
}

// The holes of a guard's two blocks, their inner sides `inner` either side of the control's center, its hinge's
// axis `hinge` above it: countersunk from the faceplate's back, the screws' heads flush with it
module guard_holes(hinge, inner=guard_block_x) {
    for (side=[-1, 1])
        translate([side*(inner+guard_block_width/2), hinge+guard_block_back-guard_block_length/2])
            color("grey") union() {
                down(1)
                    cylinder(h=backplate_thickness+2, d=screw_dia);
                down(0.01)
                    cylinder(h=(screw_head_dia-screw_dia)/2+0.01, d1=screw_head_dia, d2=screw_dia);
            }
}

// The same hole down a side of the faceplate, for a screw into a T-nut in the slot of the rail
// behind it: a 1515 aluminium profile (15 x 15 mm, M3 slots), which the panels are mounted on
module rail_hole() {
    screw_hole();
}

module line(from, to) {
    up(backplate_thickness)
    color("white")
    linear_extrude(outline_height)
    stroke([from, to], width=outline_width);
}

// A path through several points, open or closed (a box)
module polyline(points, closed=false) {
    up(backplate_thickness)
    color("white")
    linear_extrude(outline_height)
    stroke(points, width=outline_width, closed=closed);
}

// A line with an arrowhead at `to`, `head` times the line width wide and long
module arrow(from, to, head=4) {
    up(backplate_thickness)
    color("white")
    linear_extrude(outline_height)
    stroke([from, to], width=outline_width, endcap2="arrow2", endcap_width2=head, endcap_length2=head);
}

// An arc of circle, counterclockwise from `start` degrees; 360 draws a full circle
module arc_line(center, r, start=0, angle=360) {
    up(backplate_thickness)
    color("white")
    linear_extrude(outline_height)
    stroke(arc(r=r, cp=center, start=start, angle=angle), width=outline_width, closed=angle == 360);
}

module label(text, size=text_size, halign="center", valign="center", direction="ltr") {
        color("white")
        up(backplate_thickness)
        linear_extrude(outline_height)
        text(text, size=size, font=font, halign=halign, valign=valign, direction=direction);
}
