* [ ] upgrade to Kicad 10.x
* [ ] create other panels, based on https://www.aviationhunt.com/a320-cockpit-panels/#overhead
* [ ] rotary selectors: the Lorlin CK's body is 12.8 mm tall (its datasheet, as in our 3D model), more than the 12 mm `board_gap` under the faceplate. Measure ours, then pick a shorter switch, or make room for it
* [ ] controller: wire the side lanes' four panels. The Arduino has pins for one more port (10 digital, 4 PWM left; a port takes 6 and 2): a second controller for the side lanes, or dimming lines shared by every panel
