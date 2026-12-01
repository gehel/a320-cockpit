include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=116, r=3, center=false  );

translate([49.0, 94]) korry_hole();
translate([75.0, 94]) korry_hole();
translate([101.0, 94]) korry_hole();
translate([36.0, 58]) korry_hole();
translate([62.0, 58]) korry_hole();
translate([88.0, 58]) korry_hole();
translate([114.0, 58]) korry_hole();
translate([45, 18]) korry_hole();
translate([105, 18]) selector_hole();
translate([16.0, 8.405]) screw_hole();
translate([134.0, 8.405]) screw_hole();
translate([16.0, 105.0]) screw_hole();
translate([134.0, 105.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 108.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 108.5]) rail_hole();
}
translate([75.0, 111]) label(text="OXYGEN", size=3);
translate([49.0, 94]) korry_outline(text="MASK MAN ON", text_right="AUTO", text_right_direction="ttb");
translate([75.0, 94]) korry_outline(text="PASSENGER");
line([88, 86], [88, 104]);
translate([101.0, 94]) korry_outline(text="CREW SUPPLY");
line([5, 80], [145, 80]);
translate([75.0, 75]) label(text="CALLS", size=3);
translate([36.0, 58]) korry_outline(text="MECH");
translate([62.0, 58]) korry_outline(text="FWD");
translate([88.0, 58]) korry_outline(text="AFT");
translate([114.0, 58]) korry_outline(text="EMER");
line([5, 44], [145, 44]);
translate([45, 39]) label(text="RAIN RPLNT", size=3);
translate([45, 18]) korry_outline();
translate([105, 39]) label(text="WIPER", size=3);
translate([105, 18]) selector_outline(positions=["OFF", "SLOW", "FAST"]);