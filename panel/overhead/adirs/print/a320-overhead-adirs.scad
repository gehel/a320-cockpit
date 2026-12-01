include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=187, r=3, center=false  );

translate([75.0, 165]) korry_hole();
translate([30.0, 137]) korry_hole();
translate([75.0, 137]) korry_hole();
translate([120.0, 137]) korry_hole();
translate([30.0, 107]) selector_hole();
translate([75.0, 107]) selector_hole();
translate([120.0, 107]) selector_hole();
translate([30.0, 80]) korry_hole();
translate([75.0, 80]) korry_hole();
translate([120.0, 80]) korry_hole();
translate([49.0, 14]) korry_hole();
translate([75.0, 14]) korry_hole();
translate([101.0, 14]) korry_hole();
translate([16.0, 8.0]) screw_hole();
translate([134.0, 8.0]) screw_hole();
translate([16.0, 61.5]) screw_hole();
translate([134.0, 61.5]) screw_hole();
translate([16.0, 171.0]) screw_hole();
translate([134.0, 171.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 93.5]) rail_hole();
translate([-2.5, 179.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 93.5]) rail_hole();
translate([152.5, 179.5]) rail_hole();
}
translate([75.0, 182]) label(text="ADIRS", size=3);
translate([75.0, 165]) korry_outline();
translate([30.0, 137]) korry_outline(text="IR1");
translate([75.0, 137]) korry_outline(text="IR3");
translate([120.0, 137]) korry_outline(text="IR2");
translate([30.0, 107]) selector_outline(positions=["OFF", "NAV", "ATT"]);
translate([75.0, 107]) selector_outline(positions=["OFF", "NAV", "ATT"]);
translate([120.0, 107]) selector_outline(positions=["OFF", "NAV", "ATT"]);
translate([30.0, 80]) korry_outline(text="ADR1");
translate([75.0, 80]) korry_outline(text="ADR3");
translate([120.0, 80]) korry_outline(text="ADR2");
line([5, 66], [145, 66]);
line([5, 36], [145, 36]);
translate([75.0, 31]) label(text="FLT CTL", size=3);
translate([49.0, 14]) korry_outline(text="ELAC 1");
translate([75.0, 14]) korry_outline(text="SEC 1");
translate([101.0, 14]) korry_outline(text="FAC 1");