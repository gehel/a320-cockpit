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
translate([190, 100]) switch_hole();
translate([220, 100]) korry_hole();
translate([250, 100]) pot_hole();
translate([280, 100]) korry_hole();
translate([20, 60]) switch_hole();
translate([50, 60]) switch_hole();
translate([80, 60]) switch_hole();
translate([110, 60]) switch_hole();
translate([150, 60]) korry_hole();
translate([190, 60]) pot_hole();
translate([220, 60]) switch_hole();
translate([250, 60]) switch_hole();
translate([280, 60]) switch_hole();
translate([20, 20]) switch_hole();
translate([50, 20]) switch_hole();
translate([80, 20]) switch_hole();
translate([110, 20]) switch_hole();
translate([150, 20]) korry_hole();
translate([190, 20]) switch_hole();
translate([220, 20]) switch_hole();
translate([250, 20]) korry_hole();
translate([280, 20]) switch_hole();
translate([13.0, 43.0]) screw_hole();
translate([159.5, 35.0]) screw_hole();
translate([39.0, 106.0]) screw_hole();
translate([134.5, 106.0]) screw_hole();
translate([201.5, 36.0]) screw_hole();
translate([293.0, 36.0]) screw_hole();
translate([170.5, 88.0]) screw_hole();
translate([293.0, 79.0]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 122.5]) rail_hole();
translate([312.5, 7.5]) rail_hole();
translate([312.5, 122.5]) rail_hole();
}
line([5, 105], [5, 25]);
line([305, 105], [305, 25]);
line([35, 110], [35, 90]);
line([65, 110], [65, 90]);
line([125, 110], [125, 90]);
line([175, 110], [175, 90]);
line([10, 83], [300, 83]);
line([132, 80], [132, 5]);
line([168, 80], [168, 5]);
line([37, 37], [58, 37]);
line([37, 37], [37, 35]);
line([72, 37], [93, 37]);
line([93, 37], [93, 35]);
line([175, 43], [300, 43]);
line([237, 35], [237, 5]);
translate([65, 120]) label(text="ANTI ICE", size=3);
translate([20, 100]) korry_outline(text="WING");
translate([80, 100]) korry_outline(text="ENG 1");
translate([110, 100]) korry_outline(text="ENG 2");
translate([150, 120]) label(text="PROBE/WINDOW", size=3);
translate([150, 115]) label(text="HEAT", size=3);
translate([150, 100]) korry_outline(text_right="AUTO", text_right_direction="ttb");
translate([190, 100]) switch_outline(text_top_1="MAN V/S CTL", text_right_up="UP", text_right_down="DN");
translate([220, 120]) label(text="CABIN PRESS", size=3);
translate([220, 100]) korry_outline(text="MODE SEL", text_right="AUTO", text_right_direction="ttb");
translate([250, 100]) pot_outline();
translate([250, 120]) label(text="LDG ELEV");
translate([250.0, 113.5]) label(text="AUTO");
translate([257.4, 111.3]) label(text="-2");
translate([262.3, 105.5]) label(text="0");
translate([263.3, 97.9]) label(text="2");
translate([260.0, 91.0]) label(text="4");
translate([253.5, 87.0]) label(text="6");
translate([245.8, 87.2]) label(text="8");
translate([239.5, 91.5]) label(text="10");
translate([236.6, 98.6]) label(text="12");
translate([238.0, 106.1]) label(text="14");
translate([280, 100]) korry_outline(text="DITCHING");
translate([20, 60]) switch_outline(text_top_1="STROBE", text_top_2="ON", text_right="AUTO", text_bottom="OFF", text_right_direction="ttb");
translate([50, 60]) switch_outline(text_top_1="BEACON", text_top_2="ON", text_bottom="OFF");
translate([65, 80]) label(text="EXT LT", size=3);
translate([80, 60]) switch_outline(text_top_1="WING", text_top_2="ON", text_bottom="OFF");
translate([110, 60]) switch_outline(text_top_1="NAV & LOGO", text_top_2="2", text_right="1", text_bottom="OFF");
translate([150, 80]) label(text="APU", size=3);
translate([150, 60]) korry_outline(text="MASTER SW");
translate([190, 60]) pot_outline(text_top_1="OVHD INTEG LT", text_bottom_left="OFF", text_bottom_right="BRT");
translate([220, 60]) switch_outline(text_top_1="ICE IND &", text_top_2="STBY COMPASS", text_bottom="OFF");
translate([235, 80]) label(text="INT LT", size=3);
translate([250, 60]) switch_outline(text_top_2="DOME", text_right_up="BRT", text_right="DIM", text_right_down="OFF");
translate([280, 60]) switch_outline(text_top_2="ANN LT", text_right_up="TEST", text_right="BRT", text_right_down="DIM");
translate([20, 20]) switch_outline(text_top_1="RUNWAY TURN OFF", text_top_2="ON", text_bottom="OFF");
translate([50, 20]) switch_outline(text_top_2="L");
translate([65, 37]) label(text="LAND");
translate([80, 20]) switch_outline(text_top_2="R");
translate([65, 27]) label(text="ON");
translate([65, 20]) label(text="OFF");
translate([65, 10]) label(text="RETRACT");
translate([110, 20]) switch_outline(text_top_2="NOSE", text_right_up="T.O", text_right="TAXI", text_right_down="OFF");
translate([150, 20]) korry_outline(text="START");
translate([190, 20]) switch_outline(text_top_1="SEAT BELTS", text_top_2="ON", text_bottom="OFF");
translate([220, 20]) switch_outline(text_top_1="NO SMOKING", text_top_2="ON", text_right="AUTO", text_bottom="OFF", text_right_direction="ttb");
translate([242, 40]) label(text="SIGNS", size=3);
translate([250, 20]) korry_outline();
translate([265, 33]) label(text="EMER EXT LT");
translate([280, 20]) switch_outline(text_right_up="ON", text_right="ARM", text_right_down="OFF");
}
translate([164.5, -1, -1]) cube([156.5, 132, 20]);
}
