include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=196, r=3, center=false  );

translate([36.0, 174]) korry_hole();
translate([62.0, 174]) korry_hole();
translate([88.0, 174]) korry_hole();
translate([114.0, 174]) korry_hole();
translate([23.0, 136]) korry_hole();
translate([49.0, 136]) korry_hole();
translate([75.0, 136]) korry_hole();
translate([101.0, 136]) korry_hole();
translate([127.0, 136]) korry_hole();
translate([34, 98]) korry_hole();
translate([66, 98]) korry_hole();
translate([114, 98]) korry_hole();
translate([62.0, 60]) korry_hole();
translate([88.0, 60]) korry_hole();
translate([45, 18]) selector_hole();
translate([105, 18]) korry_hole();
translate([16.0, 8.405]) screw_hole();
translate([134.0, 8.405]) screw_hole();
translate([16.0, 94.2025]) screw_hole();
translate([134.0, 94.2025]) screw_hole();
translate([16.0, 180.0]) screw_hole();
translate([134.0, 180.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 98.0]) rail_hole();
translate([-2.5, 188.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 98.0]) rail_hole();
translate([152.5, 188.5]) rail_hole();
}
translate([75.0, 191]) label(text="FLT CTL", size=3);
translate([36.0, 174]) korry_outline(text="ELAC 2");
translate([62.0, 174]) korry_outline(text="SEC 2");
translate([88.0, 174]) korry_outline(text="SEC 3");
translate([114.0, 174]) korry_outline(text="FAC 2");
line([5, 158], [145, 158]);
translate([75.0, 153]) label(text="CARGO SMOKE", size=3);
translate([23.0, 136]) korry_outline(text="DISCH");
translate([49.0, 136]) korry_outline(text="FWD");
translate([75.0, 136]) korry_outline(text="TEST");
translate([101.0, 136]) korry_outline(text="AFT");
translate([127.0, 136]) korry_outline(text="DISCH");
line([5, 120], [145, 120]);
translate([75.0, 115]) label(text="VENTILATION", size=3);
translate([34, 98]) korry_outline(text="BLOWER", text_right="AUTO", text_right_direction="ttb");
translate([66, 98]) korry_outline(text="EXTRACT", text_right="AUTO", text_right_direction="ttb");
line([92, 90], [92, 108]);
translate([114, 98]) korry_outline(text="CAB FANS");
line([5, 82], [145, 82]);
translate([75.0, 77]) label(text="ENG", size=3);
translate([62.0, 60]) korry_outline(text="1");
translate([88.0, 60]) korry_outline(text="2");
translate([75.0, 71.5]) label(text="MAN START");
polyline([[50.0, 69.0], [50.0, 71.5], [59.0, 71.5]]);
polyline([[91.0, 71.5], [100.0, 71.5], [100.0, 69.0]]);
line([5, 44], [145, 44]);
translate([45, 39]) label(text="WIPER", size=3);
translate([45, 18]) selector_outline(positions=["OFF", "SLOW", "FAST"]);
translate([105, 39]) label(text="RAIN RPLNT", size=3);
translate([105, 18]) korry_outline();