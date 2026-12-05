include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=187, r=3, center=false  );

translate([120.0, 165]) korry_hole();
translate([75.0, 129]) korry_hole();
translate([30.0, 101]) korry_hole();
translate([75.0, 101]) korry_hole();
translate([120.0, 101]) korry_hole();
translate([30.0, 71]) selector_hole();
translate([75.0, 71]) selector_hole();
translate([120.0, 71]) selector_hole();
translate([30.0, 44]) korry_hole();
translate([75.0, 44]) korry_hole();
translate([120.0, 44]) korry_hole();
translate([46.0, 38.0]) screw_hole();
translate([104.0, 38.0]) screw_hole();
translate([16.0, 171.0]) screw_hole();
translate([134.0, 146.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 93.5]) rail_hole();
translate([-2.5, 179.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 93.5]) rail_hole();
translate([152.5, 179.5]) rail_hole();
}
translate([120.0, 165]) korry_outline(text="DOOR VIDEO");
translate([120.0, 181.3]) label(text="COCKPIT");
line([105.0, 183], [105.0, 156]);
line([5, 151], [145, 151]);
translate([75.0, 146]) label(text="ADIRS", size=4.3);
translate([75.0, 129]) korry_outline();
translate([30.0, 101]) korry_outline(text="IR1");
translate([75.0, 101]) korry_outline(text="IR3");
translate([120.0, 101]) korry_outline(text="IR2");
translate([30.0, 71]) selector_outline(positions=["OFF", "NAV", "ATT"]);
translate([75.0, 71]) selector_outline(positions=["OFF", "NAV", "ATT"]);
translate([120.0, 71]) selector_outline(positions=["OFF", "NAV", "ATT"]);
translate([30.0, 44]) korry_outline(text="ADR1");
translate([75.0, 44]) korry_outline(text="ADR3");
translate([120.0, 44]) korry_outline(text="ADR2");
line([5, 30], [145, 30]);