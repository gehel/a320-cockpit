# Build guide

The order to build the panels in, and where to find the details. The [README](../README.md) says what to buy and how to print and assemble each part; the [build log](build-log/README.md) shows a build under way.

Work from the build kit: download it from the [latest release](https://github.com/gehel/a320-cockpit/releases/latest) and unzip it. The paths below in `code` are in it. Take everything from the same release.

## 1. Order and print

- Order the boards and their parts: [What to buy](../README.md#what-to-buy), and [Hardware](../README.md#hardware) for the rest (rails, standoffs, screws, filament).
- Print the faceplates and the parts, then paint and sand the faceplates: [Printing](../README.md#printing). The kit's `README.md` says how many of each part to print.

You can start with a single panel, but it takes the controller too. The controller has ports for the center lane only: the side lanes can't be connected yet.

## 2. Solder the boards

Each board has an interactive assembly guide, an HTML page to open in a browser: pick a part in the list and the page shows where it goes, on which side, and lets you tick it off.

| Board | Assembly guide | Inputs, outputs and pinouts |
| --- | --- | --- |
| Controller | `controller/pcb/a320-controller-ibom.html` | [pin map](../panel/commons/controller/pcb/pin-map.md) |
| FIRE, HYD and FUEL | `overhead/fire-hyd-fuel/pcb/a320-overhead-fire-hyd-fuel-ibom.html` | [I/O map](../panel/overhead/fire_hyd_fuel/pcb/io-map.md) |
| ELEC | `overhead/elec/pcb/a320-overhead-elec-ibom.html` | [I/O map](../panel/overhead/elec/pcb/io-map.md) |
| AIR COND | `overhead/air-cond/pcb/a320-overhead-air-cond-ibom.html` | [I/O map](../panel/overhead/air_cond/pcb/io-map.md) |
| Lights | `overhead/lights/pcb/a320-overhead-lights-ibom.html` | [I/O map](../panel/overhead/lights/pcb/io-map.md) |
| ADIRS | `overhead/adirs/pcb/a320-overhead-adirs-ibom.html` | [I/O map](../panel/overhead/adirs/pcb/io-map.md) |
| GPWS | `overhead/gpws/pcb/a320-overhead-gpws-ibom.html` | [I/O map](../panel/overhead/gpws/pcb/io-map.md) |
| CALLS | `overhead/calls/pcb/a320-overhead-calls-ibom.html` | [I/O map](../panel/overhead/calls/pcb/io-map.md) |
| CARGO SMOKE | `overhead/cargo-smoke/pcb/a320-overhead-cargo-smoke-ibom.html` | [I/O map](../panel/overhead/cargo_smoke/pcb/io-map.md) |
| VENTILATION | `overhead/ventilation/pcb/a320-overhead-ventilation-ibom.html` | [I/O map](../panel/overhead/ventilation/pcb/io-map.md) |

On a panel's board:

1. **The back first**, lowest parts first: resistors, chip sockets, capacitors, connectors. Their joints are on the front, where the switches would cover them.
2. **Then the front**: the backlight LEDs, the Korrys and FIRE pushbuttons, the round pushbuttons, the pots, the rotary selectors, the toggles and the digits. Put a Korry's spacer on before its switch and LEDs, and a display's before its digits: [Assembling](../README.md#assembling) has the steps, and the board marks each LED's colour.
3. **Check** for shorts between each supply (`+5V`, `+5VL`, `+12V`) and GND, then put the chips in their sockets, their notches as the silkscreen shows.

Mind which way round the LEDs, the electrolytic capacitors, the diodes and the chips go.

## 3. Check the controller

Before you plug in the Arduino or any panel, power the controller from its 12 V supply and measure `+12V` and `+5VL` (5 V) on a panel's power connector. Its pinout is in the panel's I/O map. Unplug it, then fit the Arduino.

## 4. Assemble the panels

[Assembling](../README.md#assembling) has the details of each step.

1. Screw the standoffs onto the boards. On the AIR COND board, also fix the controller's four 30 mm standoffs now: the faceplate will cover their screws.
2. Fit the guards' blocks to the faceplates: their screws go in from behind.
3. Put the Korrys' housings and buttons on, and the round pushbuttons' caps, then the faceplate, and the toggles' nuts.
4. Glue the legends in the buttons, and push the knobs on.
5. Mount the faceplates on the rails, top to bottom: the [overview](../panel/overhead/overview.svg) shows each lane.

## 5. Connect

1. Make the [cables](../panel/commons/controller/pcb/pin-map.md#cables).
2. Plug the AIR COND panel's into its board, then mount the controller over it.
3. With the power off, plug each panel into its port. Then connect the 12 V supply and the USB.

## 6. Set MobiFlight up

Follow [Setting up MobiFlight](../README.md#setting-up-mobiflight). For the Fenix A320, a configuration covers AIR COND and the lights so far, not yet tried on hardware. For the other panels, use their I/O maps above. Then try every control against the [list of controls](../panel/overhead/controls.md).

## If something doesn't fit or work

[`TODO.md`](../TODO.md) lists what hasn't been checked on hardware yet, the guards and the FIRE pushbuttons among them. Otherwise, [open an issue](https://github.com/gehel/a320-cockpit/issues) with the version and commit printed on the board's back.
