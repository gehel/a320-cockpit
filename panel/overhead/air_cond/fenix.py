"""The AIR COND panel's links to the Fenix A320, for MobiFlight (panel/mobiflight).

The variables and their values are HubHop's Fenix presets (https://hubhop.mobiflight.com), read in 2026-12.
"""

from panel.commons.mobiflight import POT_FRACTION, Binding, knob, push, selector


def _temperature(zone: str) -> Binding:
    """A zone's temperature knob: 0 at COLD to 1 at HOT."""
    return knob(f'{POT_FRACTION} 0 max 1 min (>L:A_OH_PNEUMATIC_{zone}_TEMP)')


BINDINGS = {
    'PACK FLOW': selector('S_OH_PNEUMATIC_PACK_FLOW', LO=0, NORM=1, HI=2),
    'COCKPIT': _temperature('COCKPIT'),
    'FWD CABIN': _temperature('FWD'),
    'AFT CABIN': _temperature('AFT'),
    'HOT AIR': push('S_OH_PNEUMATIC_HOT_AIR', FAULT='I_OH_PNEUMATIC_HOT_AIR_U', OFF='I_OH_PNEUMATIC_HOT_AIR_L'),
    'PACK 1': push('S_OH_PNEUMATIC_PACK_1', FAULT='I_OH_PNEUMATIC_PACK_1_U', OFF='I_OH_PNEUMATIC_PACK_1_L'),
    'PACK 2': push('S_OH_PNEUMATIC_PACK_2', FAULT='I_OH_PNEUMATIC_PACK_2_U', OFF='I_OH_PNEUMATIC_PACK_2_L'),
    'ENG 1 BLEED': push(
        'S_OH_PNEUMATIC_ENG1_BLEED', FAULT='I_OH_PNEUMATIC_ENG1_BLEED_U', OFF='I_OH_PNEUMATIC_ENG1_BLEED_L'
    ),
    'RAM AIR': push('S_OH_PNEUMATIC_RAM_AIR', ON='I_OH_PNEUMATIC_RAM_AIR_L'),
    'APU BLEED': push('S_OH_PNEUMATIC_APU_BLEED', FAULT='I_OH_PNEUMATIC_APU_BLEED_U', ON='I_OH_PNEUMATIC_APU_BLEED_L'),
    'X BLEED': selector('S_OH_PNEUMATIC_XBLEED_SELECTOR', SHUT=0, AUTO=1, OPEN=2),
    'ENG 2 BLEED': push(
        'S_OH_PNEUMATIC_ENG2_BLEED', FAULT='I_OH_PNEUMATIC_ENG2_BLEED_U', OFF='I_OH_PNEUMATIC_ENG2_BLEED_L'
    ),
}
