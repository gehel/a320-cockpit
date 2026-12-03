"""Copy the stock KiCad symbols and footprints the generators use into panel/commons/kicad-lib/stock/.

The generators embed symbol and footprint definitions in the schematics and
boards they write, so they need them without a KiCad install (on CI, for
instance). Derived symbols are flattened. Refresh after a KiCad upgrade, from
KiCad's shared data directory:

    python -m panel.commons.kicad.vendor /usr/share/kicad
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from panel.commons.kicad.sexpr import Node, QStr, child, children, dumps, parse
from panel.commons.kicad.symbols import KICAD_LIB, flatten

STOCK = {
    '74xx': ['74HC165'],
    'Connector': ['Barrel_Jack_Switch'],
    'Connector_Generic': ['Conn_01x03', 'Conn_02x03_Odd_Even', 'Conn_02x04_Odd_Even', 'Conn_02x05_Odd_Even'],
    'Converter_DCDC': ['OKI-78SR-5_1.5-W36-C'],
    'Device': ['C', 'C_Polarized', 'D_TVS', 'LED', 'Polyfuse', 'R', 'R_Potentiometer_MountingPin'],
    'Diode': ['1N5822'],
    'Display_Character': ['SC39-11EWA'],
    'Driver_LED': ['MAX7219', 'TLC5917'],
    'Mechanical': ['MountingHole'],
    'Switch': ['SW_Push', 'SW_Rotary_1x12', 'SW_SPDT'],
    'power': ['+12V', '+5V', '+5VL', 'GND', 'PWR_FLAG'],
}

STOCK_FOOTPRINTS = {
    'Button_Switch_THT': ['SW_PUSH_6mm_H13mm'],
    'Capacitor_THT': ['C_Disc_D3.0mm_W1.6mm_P2.50mm', 'CP_Radial_D5.0mm_P2.00mm'],
    'Connector_BarrelJack': ['BarrelJack_GCT_DCJ200-10-A_Horizontal'],
    'Connector_IDC': [
        'IDC-Header_2x03_P2.54mm_Vertical',
        'IDC-Header_2x04_P2.54mm_Vertical',
        'IDC-Header_2x05_P2.54mm_Vertical',
    ],
    'Connector_JST': ['JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical'],
    'Converter_DCDC': ['Converter_DCDC_Murata_OKI-78SR_Vertical'],
    'Diode_THT': ['D_DO-15_P10.16mm_Horizontal', 'D_DO-201AD_P15.24mm_Horizontal'],
    'Fuse': ['Fuse_BelFuse_0ZRE0150FF_L23.4mm_W5.3mm'],
    'LED_THT': ['LED_D3.0mm'],
    'MountingHole': ['MountingHole_3.2mm_M3'],
    'Package_DIP': ['DIP-16_W7.62mm', 'DIP-24_W7.62mm'],
    'Resistor_THT': ['R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'],
}


def vendor_symbols(source: Path, dest: Path = KICAD_LIB / 'stock') -> None:
    """Copy the STOCK symbols from a directory of .kicad_sym libraries."""
    dest.mkdir(parents=True, exist_ok=True)
    for library, names in STOCK.items():
        tree = parse((source / f'{library}.kicad_sym').read_text())
        raw = {str(sym[1]): sym for sym in children(tree, 'symbol')}
        version = child(tree, 'version')
        assert version
        out: list[Node] = [
            'kicad_symbol_lib',
            ['version', version[1]],
            ['generator', QStr('a320-cockpit')],
            ['generator_version', QStr('10.0')],
            *[flatten(name, raw) for name in names],
        ]
        (dest / f'{library}.kicad_sym').write_text(dumps(out) + '\n')


def vendor_footprints(source: Path, dest: Path = KICAD_LIB / 'stock') -> None:
    """Copy the STOCK_FOOTPRINTS from a directory of .pretty libraries."""
    for library, names in STOCK_FOOTPRINTS.items():
        (dest / f'{library}.pretty').mkdir(parents=True, exist_ok=True)
        for name in names:
            target = dest / f'{library}.pretty' / f'{name}.kicad_mod'
            shutil.copyfile(source / f'{library}.pretty' / f'{name}.kicad_mod', target)


if __name__ == '__main__':
    share = Path(sys.argv[1])
    vendor_symbols(share / 'symbols')
    vendor_footprints(share / 'footprints')
