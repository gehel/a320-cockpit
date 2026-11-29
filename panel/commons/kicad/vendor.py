"""Copy the stock KiCad symbols the generators use into panel/commons/kicad-lib/stock/.

The generators embed symbol definitions in the schematics they write, so they
need them without a KiCad install (on CI, for instance). Derived symbols are
flattened. Refresh after a KiCad upgrade:

    python -m panel.commons.kicad.vendor /usr/share/kicad/symbols
"""

from __future__ import annotations

import sys
from pathlib import Path

from panel.commons.kicad.sexpr import Node, QStr, child, children, dumps, parse
from panel.commons.kicad.symbols import KICAD_LIB, flatten

STOCK = {
    '74xx': ['74HC165'],
    'Connector': ['Barrel_Jack_Switch'],
    'Connector_Generic': ['Conn_01x02', 'Conn_02x05_Odd_Even'],
    'Converter_DCDC': ['OKI-78SR-5_1.5-W36-C'],
    'Device': ['C', 'C_Polarized', 'LED', 'R', 'R_Network08', 'R_Potentiometer_MountingPin'],
    'Display_Character': ['SC39-11EWA'],
    'Driver_LED': ['MAX7219', 'TLC5917'],
    'Switch': ['SW_Rotary_1x12', 'SW_SPDT'],
    'power': ['+12V', '+5V', 'GND', 'PWR_FLAG'],
}


def vendor(source: Path, dest: Path = KICAD_LIB / 'stock') -> None:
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
            ['generator_version', QStr('9.0')],
            *[flatten(name, raw) for name in names],
        ]
        (dest / f'{library}.kicad_sym').write_text(dumps(out) + '\n')


if __name__ == '__main__':
    vendor(Path(sys.argv[1]))
