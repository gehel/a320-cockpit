include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=172, r=3, center=false  );

translate([60.0, 150]) korry_hole();
translate([90.0, 150]) korry_hole();
translate([120.0, 150]) korry_hole();
translate([58.0, 107]) korry_hole();
translate([92.0, 107]) pushbutton_hole();
translate([126.0, 107]) switch_hole();
translate([24.0, 60]) korry_hole();
translate([58.0, 60]) korry_hole();
translate([92.0, 60]) korry_hole();
translate([126.0, 60]) korry_hole();
translate([23.0, 19]) korry_hole();
translate([49.0, 19]) korry_hole();
translate([75.0, 19]) korry_hole();
translate([101.0, 19]) korry_hole();
translate([127.0, 19]) korry_hole();
translate([16.0, 36.0]) screw_hole();
translate([134.0, 36.0]) screw_hole();
translate([16.0, 161.0]) screw_hole();
translate([134.0, 135.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 86.0]) rail_hole();
translate([-2.5, 164.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 86.0]) rail_hole();
translate([152.5, 164.5]) rail_hole();
}
translate([75.0, 167]) label(text="FLT CTL", size=3);
translate([60.0, 150]) korry_outline(text="ELAC 1");
translate([90.0, 150]) korry_outline(text="SEC 1");
translate([120.0, 150]) korry_outline(text="FAC 1");
line([5, 131], [145, 131]);
translate([92.0, 126]) label(text="EVAC", size=3);
translate([58.0, 107]) korry_outline(text="COMMAND");
translate([92.0, 107]) pushbutton_outline(text="HORN SHUT OFF");
translate([126.0, 107]) switch_outline(text_top_2="CAPT & PURS", text_bottom="CAPT");
line([5, 82], [145, 82]);
translate([75.0, 77]) label(text="EMER ELEC PWR", size=3);
translate([24.0, 60]) korry_outline(text="EMER GEN TEST");
line([41, 52], [41, 70]);
translate([58.0, 60]) korry_outline(text="GEN 1 LINE");
translate([92.0, 60]) korry_outline(text="RAT & EMER GEN");
translate([126.0, 60]) korry_outline(text="MAN ON", text_right="AUTO", text_right_direction="ttb");
line([5, 41], [145, 41]);
translate([75.0, 36]) label(text="GPWS", size=3);
translate([23.0, 19]) korry_outline(text="TERR");
line([36, 11], [36, 29]);
translate([49.0, 19]) korry_outline(text="SYS");
translate([75.0, 19]) korry_outline(text="G/S MODE");
translate([101.0, 19]) korry_outline(text="FLAP MODE");
translate([127.0, 19]) korry_outline(text="LDG FLAP 3");