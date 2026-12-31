# The Printables page

The model's page on [Printables](https://www.printables.com/): its settings, then its description. Printables has no API to upload to, so each release's files go up by hand: the release on GitHub has them in `a320-cockpit-printables-v<version>.zip`, with this page as it is at that version.

To publish a release on the page, replace its files with the zip's: a folder for each panel (`lights/`…) with its faceplate, in pieces and whole, and `parts/` with the printed parts, all as STL and 3MF, then `korry-legends-A4.svg`, the `korry-legends-10x10cm-…` sheets, their `-mirrored` ones and `controls.md`; and its pictures with `images/`, one of each faceplate. Then copy the description below into the page's, at least its version. `make generate` writes the blocks between `<!-- generated: … -->` and `<!-- end -->` from the panels' descriptions (`panel/printables.py`): edit the rest.

## Settings

- **Name:** A320 cockpit overhead panels
- **Summary:** Faceplates, Korry pushbuttons, knobs and guards for a home A320 cockpit's overhead panel, on boards for MobiFlight.
- **Tags:** a320, airbus, cockpit, home cockpit, flight simulator, msfs, mobiflight, overhead panel, korry, openscad
- **Category:** the closest Printables has to flight simulator hardware: its list is fixed.
- **License:** Creative Commons, public domain (CC0 1.0), as the faceplates' and printed parts' sources (`LICENSE.md`).
- **AI tag:** set it. Printables requires it when AI made the geometry, and leaves it optional for models a script makes, as OpenSCAD does here, but encourages it ([its rules](https://help.prusa3d.com/article/printables-ai-tag-rules-guidelines_1306155)). The project says how it uses AI, and so does the description, as the rules ask: what made the models.
- **Images:** the zip's `images/`, a render of each faceplate as it looks finished, grey with its markings white, in the description's order. Photos of built panels can join them, or replace them.

## Description

<!-- generated: version -->

**Version 1.1.0**, as the boards print it on their back: these files fit the boards of any 1.x version. Print the parts in `parts/` from one version: they are made for each other.

- [The build kit](https://github.com/gehel/a320-cockpit/releases/tag/v1.1.0): the boards' fabrication files, their parts, the assembly guides and the MobiFlight maps;
- the legend sheets, A4 and 10 × 10 cm, plain and mirrored, and [the list of controls](https://github.com/gehel/a320-cockpit/blob/v1.1.0/panel/overhead/controls.md), also among the files here;
- [the sources](https://github.com/gehel/a320-cockpit/tree/v1.1.0): OpenSCAD, KiCad and Python.

<!-- end -->

The faceplates of a home A320 cockpit's overhead panel, for a flight simulator, and the printed parts its controls take: the Korry pushbuttons, the FIRE pushbuttons, the round pushbuttons' caps, the knobs and the guards, the standoffs that hold each faceplate on its board, and the spacers under the displays' digits. The panels' layout, controls and labels follow the A320's overhead, as Microsoft Flight Simulator shows it.

Each faceplate goes on a board of its own, which carries its controls' switches and lights, its displays and its backlight. A controller board, an Arduino Mega running [MobiFlight](https://www.mobiflight.com/), reads and drives them for the simulator. The build kit has what it takes to build them.

Nothing here is invented: the panels reproduce the A320's. AI writes the code that builds them: Claude Code, Anthropic's AI coding assistant, writes the Python that describes each panel and the OpenSCAD that models the parts, as the author directs it. No AI model makes the geometry: OpenSCAD, with BOSL2, makes the faceplates and the parts from those sources, and KiCad the boards, which Freerouting routes. The project's README says [how it uses AI](https://github.com/gehel/a320-cockpit#how-this-project-uses-ai).

### The faceplates

Each is a 3 mm plate, its markings raised on its face and lit from behind. A faceplate wider than a Prusa MK3S's bed comes in pieces, which its board holds together, and whole, for a bed that takes it. Countersunk M3 screws hold it on its board's 15 mm standoffs, and on its lane's two 1515 aluminium rails.

<!-- generated: faceplates -->

Print them face up in clear PLA or PETG. Paint their faces grey, then sand the paint off the markings, raised 0.8 mm on the 3 mm plate: the backlight shines through them.

- Left lane, top to bottom:
  - A320 overhead COCKPIT DOOR VIDEO and ADIRS panel, 170 × 187 mm: `a320-overhead-adirs`
  - A320 overhead FLT CTL, EVAC, EMER ELEC PWR and GPWS panel, 170 × 172 mm: `a320-overhead-gpws`
  - A320 overhead RCDR, OXYGEN, CALLS and WIPER panel, 170 × 164 mm: `a320-overhead-calls`
- Center lane, top to bottom:
  - A320 overhead FIRE, HYD and FUEL panel, 330 × 203 mm: `a320-overhead-fire-hyd-fuel-left` and `a320-overhead-fire-hyd-fuel-right`, or whole, `a320-overhead-fire-hyd-fuel`
  - A320 overhead ELEC panel, 330 × 99 mm: `a320-overhead-elec-left` and `a320-overhead-elec-right`, or whole, `a320-overhead-elec`
  - A320 overhead AIR COND panel, 330 × 112 mm: `a320-overhead-air-cond-left` and `a320-overhead-air-cond-right`, or whole, `a320-overhead-air-cond`
  - A320 overhead lights panel, 330 × 130 mm: `a320-overhead-lights-left` and `a320-overhead-lights-right`, or whole, `a320-overhead-lights`
- Right lane, top to bottom:
  - A320 overhead FLT CTL, CARGO HEAT and CARGO SMOKE panel, 170 × 202 mm: `a320-overhead-cargo-smoke`
  - A320 overhead VENTILATION, ENG and WIPER panel, 170 × 120 mm: `a320-overhead-ventilation`

<!-- end -->

### The parts

None needs supports. As many as all the panels take:

<!-- generated: parts -->

- `korry-button`: 85, opaque, face up
- `korry-housing`: 85, black, top down
- `korry-spacer`: 85, as it stands on the board
- `fire-button`: 3, translucent red, face up
- `fire-housing`: 3, black, top down
- `fire-spacer`: 3, as it stands on the board
- `pushbutton-cap`: 17, standing on its base
- `knob-temperature`: 4, light grey, on its skirt, its line painted black
- `knob-ldg-elev`: 1, light grey, on its skirt, its line painted black
- `knob-integ-lt`: 1, light grey, on its skirt, its line painted black
- `knob-selector`: 7, light grey, on its skirt, its line painted black
- `guard-korry`: 14, face up, in the colour [the list of controls](https://github.com/gehel/a320-cockpit/blob/v1.1.0/panel/overhead/controls.md) gives its guard
- `guard-fire`: 3, face up, in its colour
- `guard-switch`: 2, on its plate's top, in its colour
- `guard-blocks`: 19, on their bottoms, a pair for each guard
- `standoff`: 63, on a flat side, solid, one for each screw between a board and its faceplate
- `digit-spacer`: 2, as it stands on the board, one for each display

<!-- end -->

A Korry is a printed button, housing and spacer over an 8 × 8 mm push switch and two 3 mm LEDs, which light its legends. Print the legend sheet on transparency film, at its actual size, or the `korry-legends-10x10cm` sheets on film cut in 10 × 10 cm squares, cut the legends out and glue each in its button's face: the A4 sheet says which switch takes each. The `-mirrored` sheets print on the film's back face, glued printed side down. A FIRE pushbutton is as wide as two Korrys, over two of their switches and four red LEDs: its button glows red, FIRE and PUSH dark on it.

A round pushbutton's cap goes on a 6 × 6 mm tactile switch with a 15 mm actuator, measured from the board (Same Sky TS02-66-150), and slides in the faceplate's hole. Its base, wider than the hole, holds it behind the faceplate: put the caps on before the faceplate.

A knob pushes onto its pot's 6 mm D shaft (Same Sky PT01-D130D-B103), after the A320's: the zone and cargo temperature selectors' (`knob-temperature`), LDG ELEV's and OVHD INTEG LT's. Its bore turns it to its scale: the temperature and OVHD INTEG LT knobs point straight up halfway, LDG ELEV's at AUTO at its stop. The list of controls, `controls.md`, says which pot takes which. A rotary selector's knob (`knob-selector`) pushes onto its RS264 switch's knurled shaft, 6 mm with 18 teeth, its pointer straight up at the middle position. Paint each knob's line black.

A guard hinges on two blocks screwed to the faceplate from behind. Each takes two M3 × 6 mm countersunk screws, two short M3 heat-set inserts, four 3 × 2 mm magnets, which hold it closed, and a piece of 1.75 mm filament for its pin.

A standoff holds a faceplate 15 mm in front of its board, at each of the board's screws: a hexagon, which prints lying on a flat side, and solid. The screws cut their own thread in it: an M3 × 8 mm countersunk screw through the faceplate into one end, and an M3 × 8 mm pan head screw through the board into the other.

A digit spacer goes under a display's three 0.39" 7-segment digits (Kingbright SC39-11's package), and raises them 4 mm toward the faceplate: it is made for 6 mm leads through a 1 mm thick board.

The faceplates and the printed parts are in the public domain (CC0 1.0): print them, change them, share them. The boards are under the CERN Open Hardware Licence version 2, Permissive, and the code under the Apache License 2.0 ([the licenses](https://github.com/gehel/a320-cockpit/blob/main/LICENSE.md)).

A home cockpit project, not affiliated with Airbus.
