include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=202, r=3, center=false  );

translate([30.0, 180]) korry_hole();
translate([60.0, 180]) korry_hole();
translate([90.0, 180]) korry_hole();
translate([120.0, 180]) korry_hole();
translate([92.0, 142]) korry_hole();
translate([126.0, 142]) korry_hole();
translate([109.0, 108]) pot_hole();
translate([30, 70]) korry_hole();
translate([75.0, 70]) pushbutton_hole();
translate([120, 70]) korry_hole();
translate([75.0, 45]) korry_hole();
translate([75.0, 20]) korry_hole();
translate([30, 20]) switch_hole(guard=true);
translate([120, 20]) switch_hole(guard=true, hinge="right");
translate([26.0, 36.0]) screw_hole();
translate([125.0, 36.0]) screw_hole();
translate([16.0, 100.0]) screw_hole();
translate([134.0, 100.0]) screw_hole();
translate([16.0, 159.0]) screw_hole();
translate([105.0, 159.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 101.0]) rail_hole();
translate([-2.5, 194.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 101.0]) rail_hole();
translate([152.5, 194.5]) rail_hole();
}
translate([75.0, 197]) label(text="FLT CTL", size=4.3);
translate([30.0, 180]) korry_outline(text="ELAC 2");
translate([60.0, 180]) korry_outline(text="SEC 2");
translate([90.0, 180]) korry_outline(text="SEC 3");
translate([120.0, 180]) korry_outline(text="FAC 2");
line([5, 164], [145, 164]);
translate([75.0, 159]) label(text="CARGO HEAT", size=4.3);
line([75.0, 155], [75.0, 96]);
translate([92.0, 142]) korry_outline(text="HOT AIR");
translate([126.0, 142]) korry_outline(text="AFT ISOL VALVE");
polyline([[103.0, 121], [115.0, 121], [115.0, 127], [103.0, 127]], closed=true);
translate([109.0, 124]) label(text="AFT");
line([109.0, 121], [109.0, 117]);
translate([109.0, 108]) pot_outline(text_bottom_left="COLD", text_bottom_right="HOT");
line([5, 92], [145, 92]);
translate([75.0, 87]) label(text="CARGO SMOKE", size=4.3);
translate([30, 70]) korry_outline(text="FWD");
translate([75.0, 70]) pushbutton_outline(text="TEST");
translate([120, 70]) korry_outline(text="AFT");
translate([75.0, 45]) korry_outline();
translate([75.0, 20]) korry_outline();
translate([30, 20]) switch_outline(text_right_up="AGENT1", text_right_down="AGENT2");
translate([120, 20]) switch_outline();
translate([98.8, 27.5]) label(text="AGENT1");
translate([98.8, 12.5]) label(text="AGENT2");