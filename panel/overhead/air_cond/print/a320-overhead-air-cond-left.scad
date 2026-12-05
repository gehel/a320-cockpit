include <../../../commons/panels.scad>

$fn=100;
intersection() {
union() {
difference() {
color("grey")
translate([-10, 0])
linear_extrude(backplate_thickness)
rounded_square(x=330, y=112, r=3, center=false  );

translate([30.2, 84.3]) selector_hole();
translate([108.6, 81.3]) pot_hole();
translate([155.9, 81.3]) pot_hole();
translate([202.9, 81.3]) pot_hole();
translate([270.3, 79.4]) korry_hole();
translate([32.1, 50.3]) korry_hole();
translate([280.5, 51]) korry_hole();
translate([64.9, 20.8]) korry_hole();
translate([114.3, 20.8]) korry_hole(guard=true);
translate([156.6, 20.8]) korry_hole();
translate([202.9, 20.8]) selector_hole();
translate([244.8, 20.8]) korry_hole();
translate([13.0, 11.205]) screw_hole();
translate([140.5, 11.205]) screw_hole();
translate([17.0, 65.895]) screw_hole();
translate([165.5, 95.895]) screw_hole();
translate([180.5, 11.205]) screw_hole();
translate([293.0, 11.205]) screw_hole();
translate([207.5, 95.895]) screw_hole();
translate([293.0, 98.895]) screw_hole();
translate([-2.5, 7.5]) rail_hole();
translate([-2.5, 104.5]) rail_hole();
translate([312.5, 7.5]) rail_hole();
translate([312.5, 104.5]) rail_hole();
}
translate([9.5, 57]) label(text="AIR COND", size=5.8, direction="ttb");
line([3, 25.6], [3, 88.4]);
translate([300.5, 57]) label(text="AIR COND", size=5.8, direction="ttb");
line([307, 25.6], [307, 88.4]);
translate([30.2, 84.3]) selector_outline(text_top_1="PACK FLOW", positions=["LO", "NORM", "HI"], span=130);
translate([108.6, 81.3]) pot_outline(text_bottom_left="COLD", text_bottom_right="HOT");
polyline([[95.6, 100.3], [121.6, 100.3], [121.6, 107.89999999999999], [95.6, 107.89999999999999]], closed=true);
translate([108.6, 104.1]) label(text="COCKPIT");
line([108.6, 100.3], [108.6, 93]);
line([108.6, 72], [108.6, 61.7]);
translate([155.9, 81.3]) pot_outline(text_bottom_left="COLD", text_bottom_right="HOT");
polyline([[142.9, 100.3], [168.9, 100.3], [168.9, 107.89999999999999], [142.9, 107.89999999999999]], closed=true);
translate([155.9, 104.1]) label(text="FWD CABIN");
line([155.9, 100.3], [155.9, 93]);
line([155.9, 72], [155.9, 61.7]);
translate([202.9, 81.3]) pot_outline(text_bottom_left="COLD", text_bottom_right="HOT");
polyline([[189.9, 100.3], [215.9, 100.3], [215.9, 107.89999999999999], [189.9, 107.89999999999999]], closed=true);
translate([202.9, 104.1]) label(text="AFT CABIN");
line([202.9, 100.3], [202.9, 93]);
line([202.9, 72], [202.9, 61.7]);
translate([270.3, 98.3]) label(text="HOT AIR");
translate([270.3, 79.4]) korry_outline();
translate([32.1, 63.1]) label(text="PACK 1");
translate([32.1, 50.3]) korry_outline();
translate([280.5, 63.1]) label(text="PACK 2");
translate([280.5, 51]) korry_outline();
line([64.9, 61.7], [244.8, 61.7]);
polyline([[53.25000000000001, 49.5], [76.55000000000001, 49.5], [76.55000000000001, 57.099999999999994], [53.25000000000001, 57.099999999999994]], closed=true);
translate([64.9, 53.3]) label(text="PACK 1");
line([64.9, 61.7], [64.9, 57.1]);
line([64.9, 49.5], [64.9, 46.9]);
polyline([[233.15, 49.5], [256.45, 49.5], [256.45, 57.099999999999994], [233.15, 57.099999999999994]], closed=true);
translate([244.8, 53.3]) label(text="PACK 2");
line([244.8, 61.7], [244.8, 57.1]);
line([244.8, 49.5], [244.8, 46.9]);
line([64.9, 46.9], [109.0, 46.9]);
arc_line([114.3, 46.9], r=5.3, start=0, angle=180);
line([119.6, 46.9], [198.1, 46.9]);
arc_line([202.9, 46.9], r=4.8, start=0, angle=360);
line([207.70000000000002, 46.9], [244.8, 46.9]);
translate([202.9, 54.8]) label(text="X BLEED");
polyline([[102.3, 36.6], [102.3, 38.1], [126.3, 38.1], [126.3, 36.6]]);
translate([114.3, 33.6]) label(text="RAM AIR");
arrow([114.3, 42.2], [114.3, 56.7]);
line([114.3, 56.7], [114.3, 61.7]);
line([114.3, 38.1], [114.3, 42.2]);
polyline([[52.7, 36.6], [52.7, 38.1], [78.4, 38.1], [78.4, 36.6]]);
translate([64.9, 33.6]) label(text="ENG 1 BLEED");
arrow([64.9, 38.1], [64.9, 42.8]);
line([64.9, 42.8], [64.9, 46.9]);
arrow([88.6, 46.9], [88.6, 41.6]);
translate([88.6, 36.9]) label(text="START");
polyline([[126, 36.6], [126, 38.1], [142.6, 38.1], [142.6, 36.6]]);
translate([134.5, 33.6]) label(text="GND HP");
arrow([134.5, 38.1], [134.5, 42.8]);
line([134.5, 42.8], [134.5, 46.9]);
polyline([[144.9, 36.6], [144.9, 38.1], [168.9, 38.1], [168.9, 36.6]]);
translate([156.6, 33.6]) label(text="APU BLEED");
arrow([156.6, 38.1], [156.6, 42.8]);
line([156.6, 42.8], [156.6, 46.9]);
arrow([220.1, 46.9], [220.1, 41.6]);
translate([220.1, 36.9]) label(text="START");
polyline([[231.2, 36.6], [231.2, 38.1], [257.7, 38.1], [257.7, 36.6]]);
translate([244.8, 33.6]) label(text="ENG 2 BLEED");
arrow([244.8, 38.1], [244.8, 42.8]);
line([244.8, 42.8], [244.8, 46.9]);
translate([64.9, 20.8]) korry_outline();
translate([114.3, 20.8]) korry_outline(guard=true);
translate([156.6, 20.8]) korry_outline();
translate([202.9, 20.8]) selector_outline(positions=["SHUT", "AUTO", "OPEN"], span=130);
translate([244.8, 20.8]) korry_outline();
}
translate([-11.0, -1, -1]) cube([181.5, 114, 20]);
}
