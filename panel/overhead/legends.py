"""The overhead's Korry legends, to print: `make legends` (`python -m panel.overhead.legends`) lays them out into
build/legends/, where the kit and the Printables page's files take them. Generated for each build, they aren't
committed. It needs only Python's standard library, as the kit.
"""

import shutil
from pathlib import Path

from panel import kit
from panel.commons.legends import legends, sheets
from panel.overhead.lanes import OVERHEAD


def write(folder: Path) -> list[Path]:
    """Write every sheet into `folder`, from scratch: their paths."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    written = []
    for name, svg in sheets(legends(OVERHEAD.stacks)).items():
        written.append(folder / name)
        written[-1].write_text(svg)
    return written


if __name__ == '__main__':
    for path in write(kit.BUILD / kit.LEGENDS):
        print(path.relative_to(kit.REPO))
