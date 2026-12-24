"""The controller's MobiFlight configuration, for the Fenix A320: the Arduino's devices, and the project.

Only the panels listed here are in it: those with links to the aircraft, a `fenix` module beside their description.
"""

from __future__ import annotations

import importlib
from pathlib import Path

from panel.commons.controller import DIMMING_PINS, PANELS, port_pins
from panel.commons.mobiflight import PanelLinks, devices, project

LINKED = ('panel.overhead.air_cond', 'panel.overhead.lights')

BOARD = 'A320 overhead'  # the Arduino's name in MobiFlight
NAME = 'A320 overhead, Fenix A320'
AIRCRAFT = ('FenixSim', 'A320')  # HubHop's vendor and name
DIRECTORY = Path(__file__).resolve().parent
DEVICES = DIRECTORY / 'a320-overhead.mfmc'
PROJECT = DIRECTORY / 'a320-overhead-fenix.mfproj'

# The dimming lines, shared by every panel, active low: 0 is full brightness, 255 off. ANN LT on DIM leaves the Korrys
# a quarter of their light; OVHD INTEG LT dims the backlight, down to off
ANNUN_DIM = 0.25
DIMMING = {
    'ANNUN_OE': f'(L:S_OH_IN_LT_ANN_LT) 0 == if{{ {round(255 * (1 - ANNUN_DIM))} }} els{{ 0 }}',
    'BACKLIGHT_OE': '1 (L:A_OH_LIGHTING_OVD) - 255 * near 0 max 255 min',
}
BACKLIGHT = '(L:A_OH_LIGHTING_OVD) 0 >'


def links() -> list[PanelLinks]:
    """The panels in the configuration, on their ports of the controller."""
    found = []
    for module in LINKED:
        port = PANELS.index(module) + 1
        pins = {line: pin for (number, line), pin in port_pins().items() if number == port}
        bindings = importlib.import_module(f'{module}.fenix').BINDINGS
        found.append(PanelLinks(port, importlib.import_module(module).PANEL.circuit(), bindings, pins))
    return found


def files() -> dict[Path, str]:
    panels = links()
    return {
        DEVICES: devices(BOARD, panels, DIMMING_PINS),
        PROJECT: project(NAME, BOARD, AIRCRAFT, panels, DIMMING, BACKLIGHT),
    }
