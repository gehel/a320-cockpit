include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=120, r=3, center=false  );

translate([24.0, 98]) korry_hole();
translate([58.0, 98]) korry_hole();
translate([126.0, 98]) korry_hole();
translate([24.0, 60]) korry_hole(guard=true);
translate([58.0, 60]) korry_hole(guard=true);
translate([45, 18]) selector_hole();
translate([92.0, 18]) pushbutton_hole();
translate([16.0, 8.405]) screw_hole();
translate([134.0, 8.405]) screw_hole();
translate([40.0, 104.0]) screw_hole();
translate([134.0, 77.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 112.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 112.5]) rail_hole();
}
translate([75.0, 115]) label(text="VENTILATION", size=4.3);
translate([24.0, 98]) korry_outline(text="BLOWER");
translate([58.0, 98]) korry_outline(text="EXTRACT");
line([110, 90], [110, 108]);
translate([126.0, 98]) korry_outline(text="CAB FANS");
line([5, 82], [145, 82]);
translate([76.0, 77]) label(text="ENG", size=4.3);
line([76.0, 73], [76.0, 49]);
translate([24.0, 60]) korry_outline(text="1", guard=true);
translate([58.0, 60]) korry_outline(text="2", guard=true);
translate([41.0, 74.7]) label(text="MAN START");
polyline([[15.0, 72.2], [15.0, 74.7], [28.0, 74.7]]);
polyline([[54.0, 74.7], [67.0, 74.7], [67.0, 72.2]]);
line([5, 44], [145, 44]);
translate([45, 39]) label(text="WIPER", size=4.3);
translate([45, 18]) selector_outline(positions=["OFF", "SLOW", "FAST"]);
translate([92.0, 39]) label(text="RAIN RPLNT", size=4.3);
translate([92.0, 18]) pushbutton_outline();