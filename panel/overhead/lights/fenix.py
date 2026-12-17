"""The lights panel's links to the Fenix A320, for MobiFlight (panel/mobiflight).

The variables and their values are HubHop's Fenix presets (https://hubhop.mobiflight.com), read in 2026-12.
"""

from panel.commons.mobiflight import POT_ANGLE, POT_FRACTION, hold, knob, light, push, toggle
from panel.overhead.lights import LDG_ELEV_SCALE

# LDG ELEV: -3 for AUTO, then -2 to 14 (x 1000 ft), as the dial is drawn: the knob's pointer on AUTO at the pot's
# counterclockwise stop. It leaves AUTO three quarters of the way to -2. The pot stops short of 14, past 12
_FIRST = LDG_ELEV_SCALE['AUTO'] - LDG_ELEV_SCALE['-2']  # degrees clockwise from AUTO
_PER_THOUSAND = (LDG_ELEV_SCALE['-2'] - LDG_ELEV_SCALE['14']) / 16
LDG_ELEV = (
    f'{POT_ANGLE} {_FIRST:g} - {_PER_THOUSAND:g} / 2 - '
    's0 -2.5 < if{ -3 } els{ l0 -2 max 14 min } (>L:A_OH_PNEUMATIC_LDG_ELEV)'
)

BINDINGS = {
    # Anti ice and cabin pressure
    'WING ANTI ICE': push(
        'S_OH_PNEUMATIC_WING_ANTI_ICE', FAULT='I_OH_PNEUMATIC_WING_ANTI_ICE_U', ON='I_OH_PNEUMATIC_WING_ANTI_ICE_L'
    ),
    'ENG 1 ANTI ICE': push(
        'S_OH_PNEUMATIC_ENG1_ANTI_ICE', FAULT='I_OH_PNEUMATIC_ENG1_ANTI_ICE_U', ON='I_OH_PNEUMATIC_ENG1_ANTI_ICE_L'
    ),
    'ENG 2 ANTI ICE': push(
        'S_OH_PNEUMATIC_ENG2_ANTI_ICE', FAULT='I_OH_PNEUMATIC_ENG2_ANTI_ICE_U', ON='I_OH_PNEUMATIC_ENG2_ANTI_ICE_L'
    ),
    'PROBE/WINDOW HEAT': push('S_OH_PROBE_HEAT', ON='I_OH_PROBE_HEAT_L'),
    'MAN V/S CTL': toggle('S_OH_PNEUMATIC_PRESS_MAN', 2, 1, 0),
    'MODE SEL': push(
        'S_OH_PNEUMATIC_PRESS_MODE', FAULT='I_OH_PNEUMATIC_PRESS_MODE_U', MAN='I_OH_PNEUMATIC_PRESS_MODE_L'
    ),
    'LDG ELEV': knob(LDG_ELEV),
    'DITCHING': push('S_OH_PNEUMATIC_DITCHING', ON='I_OH_PNEUMATIC_DITCHING_L'),
    # Exterior lights
    'STROBE': toggle('S_OH_EXT_LT_STROBE', 0, 1, 2),
    'BEACON': toggle('S_OH_EXT_LT_BEACON', 0, 1),
    'EXT LT WING': toggle('S_OH_EXT_LT_WING', 0, 1),
    'NAV & LOGO': toggle('S_OH_EXT_LT_NAV_LOGO', 0, 1, 2),
    'RUNWAY TURN OFF': toggle('S_OH_EXT_LT_RWY_TURNOFF', 0, 1),
    'LAND L': toggle('S_OH_EXT_LT_LANDING_L', 0, 1, 2),
    'LAND R': toggle('S_OH_EXT_LT_LANDING_R', 0, 1, 2),
    'NOSE': toggle('S_OH_EXT_LT_NOSE', 0, 1, 2),
    # APU
    'APU MASTER SW': push('S_OH_ELEC_APU_MASTER', FAULT='I_OH_ELEC_APU_MASTER_U', ON='I_OH_ELEC_APU_MASTER_L'),
    'APU START': hold('S_OH_ELEC_APU_START', AVAIL='I_OH_ELEC_APU_START_U', ON='I_OH_ELEC_APU_START_L'),
    # Interior lights and signs
    'OVHD INTEG LT': knob(f'{POT_FRACTION} 0 max 1 min (>L:A_OH_LIGHTING_OVD)'),
    'ICE IND & STBY COMPASS': toggle('S_OH_IN_LT_ICE', 0, 1),
    'DOME': toggle('S_OH_INT_LT_DOME', 0, 1, 2),
    'ANN LT': toggle('S_OH_IN_LT_ANN_LT', 0, 1, 2),
    'SEAT BELTS': toggle('S_OH_SIGNS', 0, 1),
    'NO SMOKING': toggle('S_OH_SIGNS_SMOKING', 0, 1, 2),
    'EMER EXIT LT LIGHT': light(OFF='I_OH_INT_LT_EMER_OFF'),
    'EMER EXIT LT': toggle('S_OH_INT_LT_EMER', 0, 1, 2),
}
