include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=196, r=3, center=false  );

translate([30.0, 174]) korry_hole();
translate([60.0, 174]) korry_hole();
translate([90.0, 174]) korry_hole();
translate([120.0, 174]) korry_hole();
translate([92.0, 136]) korry_hole();
translate([126.0, 136]) korry_hole();
translate([109.0, 102]) pot_hole();
translate([30, 64]) korry_hole();
translate([75.0, 64]) pushbutton_hole();
translate([120, 64]) korry_hole();
translate([75.0, 39]) korry_hole();
translate([75.0, 14]) korry_hole();
translate([30, 14]) switch_hole(guard=true);
translate([120, 14]) switch_hole(guard=true);
translate([16.0, 35.0]) screw_hole();
translate([134.0, 35.0]) screw_hole();
translate([16.0, 94.0]) screw_hole();
translate([134.0, 94.0]) screw_hole();
translate([16.0, 153.0]) screw_hole();
translate([105.0, 153.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 98.0]) rail_hole();
translate([-2.5, 188.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 98.0]) rail_hole();
translate([152.5, 188.5]) rail_hole();
}
translate([75.0, 191]) label(text="FLT CTL", size=4.3);
translate([30.0, 174]) korry_outline(text="ELAC 2");
translate([60.0, 174]) korry_outline(text="SEC 2");
translate([90.0, 174]) korry_outline(text="SEC 3");
translate([120.0, 174]) korry_outline(text="FAC 2");
line([5, 158], [145, 158]);
translate([75.0, 153]) label(text="CARGO HEAT", size=4.3);
line([75.0, 149], [75.0, 90]);
translate([92.0, 136]) korry_outline(text="HOT AIR");
translate([126.0, 136]) korry_outline(text="AFT ISOL VALVE");
polyline([[103.0, 115], [115.0, 115], [115.0, 121], [103.0, 121]], closed=true);
translate([109.0, 118]) label(text="AFT");
line([109.0, 115], [109.0, 111]);
translate([109.0, 102]) pot_outline(text_bottom_left="COLD", text_bottom_right="HOT");
line([5, 86], [145, 86]);
translate([75.0, 81]) label(text="CARGO SMOKE", size=4.3);
translate([30, 64]) korry_outline(text="FWD");
translate([75.0, 64]) pushbutton_outline(text="TEST");
translate([120, 64]) korry_outline(text="AFT");
translate([75.0, 39]) korry_outline();
translate([75.0, 14]) korry_outline();
translate([30, 14]) switch_outline(text_right_up="AGENT1", text_right_down="AGENT2");
translate([120, 14]) switch_outline();
translate([98.8, 21.5]) label(text="AGENT1");
translate([98.8, 6.5]) label(text="AGENT2");