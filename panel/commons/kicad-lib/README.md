# KiCad libraries

Shared by every board in the repository.

- `a320.kicad_sym`, `a320.pretty/`, `a320.3dshapes/`: parts made for this project. The Korry switch symbol and footprint are original. The MTS-102 toggle switch, Bourns PTV09A pot and 1P12T rotary switch footprints, and the 3D models, come from the author's [synth](https://github.com/gehel/synth) repository.
- `arduino-library.kicad_sym`, `arduino-library.pretty/`: the Arduino Mega 2560 Pro socket from [arduino-kicad-library](https://github.com/Alarm-Siren/arduino-kicad-library), copyright 2017-2023 Nicholas Parks Young. It is licensed under [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), with this exception: "To the extent that the creation of electronic designs that use the Licensed Material can be considered to be Adapted Material, the Licensor waives Section 3 of the Public License with respect to these electronic designs and any generated files which incorporate data provided as part of the Licensed Material."
- `stock/`: copies of the KiCad 9 stock symbols and footprints that the generators place, written by `python -m panel.commons.kicad.vendor`. The [KiCad libraries](https://www.kicad.org/libraries/license/) are licensed under CC-BY-SA 4.0 with a similar exception for designs that use them.
