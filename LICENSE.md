# Licenses

The project takes three licenses, by what each file is. [`REUSE.toml`](REUSE.toml) says which file takes which, after the [REUSE](https://reuse.software) specification, and [`LICENSES/`](LICENSES/) holds their texts.

- **The panels**, in the public domain: [CC0 1.0](LICENSES/CC0-1.0.txt). The faceplates and the printed parts, their OpenSCAD and FreeCAD sources, the STL and 3MF made from them, the legend sheet, the overview and the list of controls. Print them, change them, share them or sell them, without asking or crediting.
- **The boards**: the [CERN Open Hardware Licence version 2, Permissive](LICENSES/CERN-OHL-P-2.0.txt). The KiCad projects (schematics, boards, MobiFlight and pin maps, cables), the KiCad libraries' own parts, and what is made from them: gerbers, BoM, assembly guides. Use them, change them, make and sell boards from them: keep the licence's notice, which their title blocks carry, when you share them.
- **The code**, and everything else: the [Apache License 2.0](LICENSES/Apache-2.0.txt). The Python that describes the panels and generates the files above, the MobiFlight configuration they write, the tests, the tooling and the documentation.

What the project includes from others keeps its own license:

- [BOSL2](https://github.com/BelfrySCAD/BOSL2), the OpenSCAD library (`panel/commons/BOSL2/`, a Git submodule): BSD 2-Clause;
- KiCad's symbols and footprints (`panel/commons/kicad-lib/stock/`, and `a320.pretty/Sx39-1xxxxx`): CC BY-SA 4.0, with the KiCad libraries' exception for the designs that use them;
- the Arduino Mega 2560 Pro socket, from [arduino-kicad-library](https://github.com/Alarm-Siren/arduino-kicad-library) (`panel/commons/kicad-lib/arduino-library.*`): CC BY-SA 4.0, with a similar exception, which [the libraries' README](panel/commons/kicad-lib/README.md) quotes.

Some files aren't the project's to license, and it grants none for them ([`LicenseRef-NotLicensed`](LICENSES/LicenseRef-NotLicensed.txt)): the screenshots of Microsoft Flight Simulator (`panel/overhead/screenshots/`), references for the panels' layout, and the 3D models of the pot, Bourns', and of the toggle switch (`panel/commons/kicad-lib/a320.3dshapes/`, the `.stp` and `.step` files).
