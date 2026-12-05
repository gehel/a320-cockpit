include <../../../commons/panels.scad>

$fn=100;
intersection() {
union() {
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=330, y=130, r=3, center=false  );

translate([20, 100]) korry_hole();
translate([80, 100]) korry_hole();
translate([110, 100]) korry_hole();
translate([150, 100]) korry_hole();
translate([189, 100]) switch_hole();
translate([218, 100]) korry_hole();
translate([252, 100]) pot_hole();
translate([285, 100]) korry_hole(guard=true);
translate([20, 55]) switch_hole();
translate([50, 55]) switch_hole();
translate([80, 55]) switch_hole();
translate([110, 55]) switch_hole();
translate([150, 55]) korry_hole();
translate([187, 59.5]) pot_hole();
translate([220, 59.5]) switch_hole();
translate([246.5, 59.5]) switch_hole();
translate([280, 59.5]) switch_hole();
translate([20, 18]) switch_hole();
translate([47, 18]) switch_hole();
translate([83, 18]) switch_hole();
translate([108, 18]) switch_hole();
translate([150, 18]) korry_hole();
translate([190, 18]) switch_hole();
translate([220, 18]) switch_hole();
translate([250, 18]) korry_hole();
translate([280, 18]) switch_hole();
translate([66.5, 12.0]) screw_hole();
translate([40.0, 106.0]) screw_hole();
translate([90.5, 77.0]) screw_hole();
translate([118.5, 34.0]) screw_hole();
translate([173.75, 12.0]) screw_hole();
translate([293.0, 34.0]) screw_hole();
translate([129.5, 106.0]) screw_hole();
translate([170.75, 106.0]) screw_hole();
translate([293.0, 77.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 122.5]) rail_hole();
translate([312.5, 7.5]) rail_hole();
translate([312.5, 122.5]) rail_hole();
}
line([5, 105], [5, 40]);
line([305, 105], [305, 25]);
line([35, 110], [35, 90]);
line([65, 110], [65, 90]);
line([125, 110], [125, 90]);
line([175, 110], [175, 90]);
line([10, 81.5], [300, 81.5]);
line([132, 78.5], [132, 5]);
line([168, 78.5], [168, 5]);
line([37, 35.5], [58, 35.5]);
line([37, 35.5], [37, 33.5]);
line([72, 35.5], [93, 35.5]);
line([93, 35.5], [93, 33.5]);
line([175, 41], [300, 41]);
line([237.5, 34.5], [237.5, 5]);
translate([65, 120]) label(text="ANTI ICE", size=4.3);
translate([20, 100]) korry_outline(text="WING");
translate([80, 100]) korry_outline(text="ENG 1");
translate([110, 100]) korry_outline(text="ENG 2");
translate([150, 120]) label(text="PROBE/WINDOW", size=4.3);
translate([150, 114]) label(text="HEAT", size=4.3);
translate([150, 100]) korry_outline(text_right="AUTO", text_right_direction="ttb");
translate([189, 100]) switch_outline(text_top_2="MAN V/S CTL", text_right_up="UP", text_right_down="DN");
translate([217, 120]) label(text="CABIN PRESS", size=4.3);
translate([218, 100]) korry_outline(text="MODE SEL", text_right="AUTO", text_right_direction="ttb");
translate([252, 100]) pot_outline();
translate([252, 120]) label(text="LDG ELEV");
translate([252.0, 116.0]) label(text="AUTO");
translate([260.7, 113.4]) label(text="-2");
translate([266.6, 106.5]) label(text="0");
translate([267.8, 97.5]) label(text="2");
translate([263.9, 89.3]) label(text="4");
translate([256.1, 84.5]) label(text="6");
translate([247.1, 84.8]) label(text="8");
translate([239.6, 89.9]) label(text="10");
translate([236.1, 98.3]) label(text="12");
translate([237.7, 107.3]) label(text="14");
translate([285, 100]) korry_outline(text="DITCHING", guard=true);
translate([20, 55]) switch_outline(text_top_1="STROBE", text_top_2="ON", text_right="AUTO", text_bottom="OFF", text_right_direction="ttb");
translate([50, 55]) switch_outline(text_top_1="BEACON", text_top_2="ON", text_bottom="OFF");
translate([65, 78.2]) label(text="EXT LT", size=4.3);
translate([80, 55]) switch_outline(text_top_1="WING", text_top_2="ON", text_bottom="OFF");
translate([110, 55]) switch_outline(text_top_1="NAV & LOGO", text_top_2="2", text_right="1", text_bottom="OFF");
translate([150, 78.2]) label(text="APU", size=4.3);
translate([150, 55]) korry_outline(text="MASTER SW");
translate([187, 59.5]) pot_outline(text_top_1="OVHD INTEG LT", text_bottom_left="OFF", text_bottom_right="BRT");
translate([220, 59.5]) switch_outline(text_top_1="ICE IND &", text_top_2="STBY COMPASS", text_bottom="OFF");
translate([240, 78.2]) label(text="INT LT", size=4.3);
translate([246.5, 59.5]) switch_outline(text_top_2="DOME", text_right_up="BRT", text_right="DIM", text_right_down="OFF");
translate([280, 59.5]) switch_outline(text_top_2="ANN LT", text_right_up="TEST", text_right="BRT", text_right_down="DIM");
translate([20, 18]) switch_outline(text_top_1="RWY TURN OFF", text_top_2="ON", text_bottom="OFF");
translate([47, 18]) switch_outline(text_top_2="L");
translate([65, 35.5]) label(text="LAND");
translate([83, 18]) switch_outline(text_top_2="R");
translate([65, 30]) label(text="ON");
translate([65, 18]) label(text="OFF");
translate([65, 5]) label(text="RETRACT");
translate([108, 18]) switch_outline(text_top_2="NOSE", text_right_up="TO", text_right="TAXI", text_right_down="OFF");
translate([150, 18]) korry_outline(text="START");
translate([190, 18]) switch_outline(text_top_1="SEAT BELTS", text_top_2="ON", text_bottom="OFF");
translate([220, 18]) switch_outline(text_top_1="NO SMOKING", text_top_2="ON", text_right="AUTO", text_bottom="OFF", text_right_direction="ttb");
translate([244, 37.7]) label(text="SIGNS", size=4.3);
translate([250, 18]) korry_outline();
translate([265, 33]) label(text="EMER EXIT LT");
translate([280, 18]) switch_outline(text_right_up="ON", text_right="ARM", text_right_down="OFF");
}
translate([-11.0, -1, -1]) cube([106.5, 132, 20]);
}
