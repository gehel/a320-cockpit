include <../../../commons/panels.scad>

$fn=100;
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=170, y=160, r=3, center=false  );

translate([49.0, 136]) korry_hole();
translate([75.0, 136]) korry_hole();
translate([101.0, 136]) switch_hole();
translate([36.0, 92]) korry_hole();
translate([62.0, 92]) korry_hole();
translate([88.0, 92]) korry_hole();
translate([114.0, 92]) korry_hole();
translate([23.0, 54]) korry_hole();
translate([49.0, 54]) korry_hole();
translate([75.0, 54]) korry_hole();
translate([101.0, 54]) korry_hole();
translate([127.0, 54]) korry_hole();
translate([49.0, 16]) korry_hole();
translate([75.0, 16]) korry_hole();
translate([101.0, 16]) korry_hole();
translate([16.0, 10.0]) screw_hole();
translate([134.0, 10.0]) screw_hole();
translate([16.0, 152.0]) screw_hole();
translate([134.0, 152.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 80.0]) rail_hole();
translate([-2.5, 152.5]) rail_hole();
translate([152.5, 7.5]) rail_hole();
translate([152.5, 80.0]) rail_hole();
translate([152.5, 152.5]) rail_hole();
}
translate([75.0, 155]) label(text="EVAC", size=3);
translate([49.0, 136]) korry_outline(text="COMMAND");
translate([75.0, 136]) korry_outline(text="HORN SHUT OFF");
translate([101.0, 136]) switch_outline(text_top_2="CAPT & PURS", text_bottom="CAPT");
line([5, 114], [145, 114]);
translate([75.0, 109]) label(text="EMER ELEC PWR", size=3);
translate([36.0, 92]) korry_outline(text="EMER GEN TEST");
line([49, 84], [49, 102]);
translate([62.0, 92]) korry_outline(text="GEN 1 LINE");
translate([88.0, 92]) korry_outline(text="RAT & EMER GEN");
translate([114.0, 92]) korry_outline(text="MAN ON", text_right="AUTO", text_right_direction="ttb");
line([5, 76], [145, 76]);
translate([75.0, 71]) label(text="GPWS", size=3);
translate([23.0, 54]) korry_outline(text="TERR");
line([36, 46], [36, 64]);
translate([49.0, 54]) korry_outline(text="SYS");
translate([75.0, 54]) korry_outline(text="G/S MODE");
translate([101.0, 54]) korry_outline(text="FLAP MODE");
translate([127.0, 54]) korry_outline(text="LDG FLAP 3");
line([5, 38], [145, 38]);
translate([75.0, 33]) label(text="RCDR", size=3);
translate([49.0, 16]) korry_outline(text="GND CTL", text_right="AUTO", text_right_direction="ttb");
translate([75.0, 16]) korry_outline(text="CVR ERASE");
translate([101.0, 16]) korry_outline(text="CVR TEST");