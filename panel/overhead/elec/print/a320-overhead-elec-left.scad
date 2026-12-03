include <../../../commons/panels.scad>

$fn=100;
intersection() {
union() {
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=330, y=99, r=3, center=false  );

translate([33.2, 80.1]) korry_hole();
translate([33.2, 50.6]) korry_hole();
translate([33.2, 19.9]) korry_hole();
translate([101.5, 79.0]) display_hole(digits=3);
translate([133.6, 79.0]) korry_hole();
translate([155.7, 79.0]) korry_hole();
translate([186.4, 79.0]) display_hole(digits=3);
translate([217.7, 66.1]) korry_hole();
translate([155.0, 35.8]) korry_hole();
translate([62.0, 21.0]) korry_hole();
translate([117.0, 21.0]) korry_hole();
translate([193.4, 20.7]) korry_hole();
translate([244.7, 21.0]) korry_hole();
translate([276.4, 19.9]) korry_hole();
translate([13.0, 13.899999999999999]) screw_hole();
translate([77.0, 46.9]) screw_hole();
translate([13.0, 86.1]) screw_hole();
translate([56.0, 83.1]) screw_hole();
translate([100.0, 13.899999999999999]) screw_hole();
translate([177.0, 13.899999999999999]) screw_hole();
translate([293.0, 13.899999999999999]) screw_hole();
translate([112.0, 67.1]) screw_hole();
translate([190.0, 67.1]) screw_hole();
translate([293.0, 86.1]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 91.5]) rail_hole();
translate([312.5, 7.5]) rail_hole();
translate([312.5, 91.5]) rail_hole();
}
translate([8.5, 51.3]) label(text="ELEC", size=4, direction="ttb");
line([3, 38.1], [3, 64.5]);
translate([300.4, 51.3]) label(text="ELEC", size=4, direction="ttb");
line([307, 38.1], [307, 64.5]);
translate([33.2, 80.1]) korry_outline();
translate([33.2, 94.1]) label(text="COMMERCIAL", size=2.5);
translate([33.2, 50.6]) korry_outline();
translate([33.2, 64.6]) label(text="GALY & CAB", size=2.5);
translate([47.2, 51.3]) label(text="AUTO", size=2, direction="ttb");
translate([33.2, 19.9]) korry_outline();
translate([33.2, 34.0]) label(text="IDG 1", size=2.5);
translate([101.5, 79.0]) display_outline(digits=3, text="BAT 1", unit="V");
translate([133.6, 79.0]) korry_outline();
translate([133.6, 93.0]) label(text="1", size=2.5);
translate([144.7, 93.0]) label(text="BAT", size=2.5);
translate([155.7, 79.0]) korry_outline();
translate([155.7, 93.0]) label(text="2", size=2.5);
translate([186.4, 79.0]) display_outline(digits=3, text="BAT 2", unit="V");
translate([217.7, 66.1]) korry_outline();
translate([217.7, 80.1]) label(text="AC ESS FEED", size=2.5);
polyline([[50.4, 87.5], [75.1, 87.5], [75.1, 94.8], [50.4, 94.8]], closed=true);
translate([62.7, 91.2]) label(text="DC BUS 1", size=2.5);
arrow([62.7, 65.7], [62.7, 78.2]);
line([62.7, 78.2], [62.7, 87.5]);
line([59.4, 80.8], [66.1, 80.8]);
line([62.7, 58.3], [62.7, 38.0]);
polyline([[51.3, 35.8], [51.3, 38.0], [74.2, 38.0], [74.2, 35.8]]);
polyline([[232.3, 87.5], [257.0, 87.5], [257.0, 94.8], [232.3, 94.8]], closed=true);
translate([244.7, 91.2]) label(text="DC BUS 2", size=2.5);
arrow([244.7, 65.7], [244.7, 78.2]);
line([244.7, 78.2], [244.7, 87.5]);
line([241.4, 80.8], [248.0, 80.8]);
line([244.7, 58.3], [244.7, 38.0]);
polyline([[233.2, 35.8], [233.2, 38.0], [256.1, 38.0], [256.1, 35.8]]);
polyline([[50.4, 58.3], [75.1, 58.3], [75.1, 65.7], [50.4, 65.7]], closed=true);
translate([62.7, 62.0]) label(text="AC BUS 1", size=2.5);
polyline([[232.3, 58.3], [257.0, 58.3], [257.0, 65.7], [232.3, 65.7]], closed=true);
translate([244.7, 62.0]) label(text="AC BUS 2", size=2.5);
polyline([[142.8, 58.3], [171.6, 58.3], [171.6, 65.7], [142.8, 65.7]], closed=true);
translate([157.2, 62.0]) label(text="AC ESS BUS", size=2.5);
arrow([74.9, 62.0], [142.8, 62.0]);
line([232.1, 62.0], [226.7, 62.0]);
arrow([208.7, 62.0], [171.6, 62.0]);
line([62.7, 42.1], [146.0, 42.1]);
line([164.0, 42.1], [244.7, 42.1]);
translate([155.0, 35.8]) korry_outline();
translate([155.0, 49.8]) label(text="BUS TIE", size=2.5);
translate([169.4, 37.6]) label(text="AUTO", size=2, direction="ttb");
translate([62.0, 21.0]) korry_outline();
translate([62.0, 35.1]) label(text="GEN 1", size=2.5);
line([42.2, 20.7], [53.0, 20.7]);
translate([117.0, 21.0]) korry_outline();
translate([117.0, 35.1]) label(text="APU GEN", size=2.5);
polyline([[126.0, 21.8], [147.6, 21.8], [147.6, 26.8]]);
translate([193.4, 20.7]) korry_outline();
translate([193.4, 34.7]) label(text="EXT PWR", size=2.5);
polyline([[184.4, 21.8], [162.4, 21.8], [162.4, 26.8]]);
translate([244.7, 21.0]) korry_outline();
translate([244.7, 35.1]) label(text="GEN 2", size=2.5);
line([253.7, 20.7], [267.4, 20.7]);
translate([276.4, 19.9]) korry_outline();
translate([276.4, 34.0]) label(text="IDG 2", size=2.5);
}
translate([-11.0, -1, -1]) cube([93.0, 101, 20]);
}
