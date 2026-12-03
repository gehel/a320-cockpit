* [ ] create the planned panels, listed in `panel/overhead/lanes.py`: the CKPT DOOR BK UP panel above FIRE, the 3rd audio control and radio management panels, after `panel/overhead/msfs-overhead.png`, and the aft overhead's (MAINT; ELT, CKPT DOOR, DATA LOADING), based on https://www.aviationhunt.com/a320-cockpit-panels/#overhead
* [ ] rotary selectors: the Lorlin CK's body is 12.8 mm tall (its datasheet, as in our 3D model), more than the 12 mm `board_gap` under the faceplate. Measure ours, then pick a shorter switch, or make room for it
* [ ] controller: wire the side lanes' five panels. Each takes 6 pins (an input chain and its LED chain; the dimming lines are shared): 30, more than the 20 digital pins left, and the CARGO HEAT knob an analog pin. Their TLC5917s would also bring the Arduino's USB draw past a USB 2 port's 500 mA (about 530 mA at most with four panels). Check MobiFlight's limits on shift register devices too: a second controller for the side lanes may be simpler
* [ ] guards over the guarded controls, listed with their colours in `panel/overhead/controls.md` (the description's `guard`). Proposal:
  - a printed flip-up cover per control, in the screenshot's colour: red PETG for FIRE, IDG, RAT MAN ON, MAN ON, HIGH ALT LANDING and the cargo DISCH toggles, black for EMER GEN TEST, clear PETG (or a 1 mm polycarbonate window in a printed frame) for the others. Deep enough to clear the Korry's button (2.5 mm proud of the plate) or the toggle's lever;
  - each on a printed hinge base screwed to the faceplate's front with two M2 screws, the generator cutting their holes beside the control (and keeping cuts, rail screws and markings off it), its pin a piece of 1.75 mm filament. A separate base keeps the faceplate flat for its colour change, and a broken cover is a small reprint;
  - the overhead faces down, so gravity opens the covers: a 3 × 2 mm magnet in each cover, against one in the base, holds it closed; a detent in the hinge holds it open;
  - the FIRE pushbuttons stay Korrys, under a larger cover with its FIRE PUSH legend. The A320's stays out once pushed: its self-locking switch latches, and MobiFlight maps its state;
  - print one for a Korry and one for a toggle first, to check the hinge, the magnets and the Korry's travel under it
* [ ] check the doubts the controls' research left:
  - EXT PWR's ON light is blue here, as most sources give it; some say green;
  - EVAC COMMAND's and LDG FLAP 3's ON lights are white after crew flashcards only;
  - CARGO SMOKE is the screenshot's two-agent panel (AGENT 1 and 2 discharge controls): check which one the Fenix A320 has, the other has one DISCH pushbutton a compartment;
  - the momentary Korrys take an 8 × 8 mm momentary switch on the footprint tested with self-locking ones: check one fits
