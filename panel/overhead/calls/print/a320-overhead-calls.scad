include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=164, r=3, center=false  );

translate([58.0, 142]) korry_hole();
translate([92.0, 142]) pushbutton_hole();
translate([126.0, 142]) pushbutton_hole();
translate([24.0, 102]) korry_hole(guard=true);
translate([58.0, 102]) pushbutton_hole(guard=true);
translate([92.0, 102]) korry_hole();
translate([126.0, 102]) korry_hole();
translate([23.0, 62]) pushbutton_hole();
translate([49.0, 62]) pushbutton_hole();
translate([75.0, 62]) pushbutton_hole();
translate([101.0, 62]) pushbutton_hole();
translate([127.0, 62]) korry_hole(guard=true);
translate([58.0, 18]) pushbutton_hole();
translate([105, 18]) selector_hole();
translate([16.0, 8.405]) screw_hole();
translate([134.0, 8.405]) screw_hole();
translate([16.0, 148.0]) screw_hole();
translate([112.0, 148.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 82.0]) rail_hole();
translate([-2.5, 156.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 82.0]) rail_hole();
translate([152.5, 156.5]) rail_hole();
}
translate([92.0, 159]) label(text="RCDR", size=4.3);
translate([58.0, 142]) korry_outline(text="GND CTL");
translate([92.0, 142]) pushbutton_outline(text="CVR ERASE");
translate([126.0, 142]) pushbutton_outline(text="CVR TEST");
line([5, 124], [145, 124]);
translate([92.0, 119]) label(text="OXYGEN", size=4.3);
translate([24.0, 102]) korry_outline(text="LANDING", guard=true);
translate([24.0, 118.3]) label(text="HIGH ALT");
translate([58.0, 102]) pushbutton_outline(text="MASK MAN ON", text_right="AUTO", text_right_direction="ttb", guard=true);
translate([92.0, 102]) korry_outline(text="PASSENGER");
line([109, 94], [109, 112]);
translate([126.0, 102]) korry_outline(text="CREW SUPPLY");
line([5, 84], [145, 84]);
translate([75.0, 79]) label(text="CALLS", size=4.3);
translate([23.0, 62]) pushbutton_outline(text="MECH");
translate([49.0, 62]) pushbutton_outline(text="ALL");
translate([75.0, 62]) pushbutton_outline(text="FWD");
translate([101.0, 62]) pushbutton_outline(text="AFT");
translate([127.0, 62]) korry_outline(text="EMER", guard=true);
line([5, 44], [145, 44]);
translate([58.0, 39]) label(text="RAIN RPLNT", size=4.3);
translate([58.0, 18]) pushbutton_outline();
translate([105, 39]) label(text="WIPER", size=4.3);
translate([105, 18]) selector_outline(positions=["OFF", "SLOW", "FAST"]);