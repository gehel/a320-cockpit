"""Route boards with Freerouting, as its KiCad plugin does in its DSN mode: `make route`.

It runs in KiCad's Python, for its `pcbnew` module, not in the project's environment:

    python3 panel/commons/kicad/route.py <freerouting.jar> <work dir> <board.kicad_pcb>...

Each board's tracks and vias are ripped up, then the board is exported to a Specctra DSN, routed by
Freerouting without its GUI, and the session imported back. The project file goes along: Freerouting
reads the net classes' track widths from it. Run `make generate` afterwards: it rewrites the boards
as the tests expect, keeping the routing.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pcbnew  # type: ignore[import-not-found]

# Freerouting's routing passes, at most: a panel board routes in a few
PASSES = 100


def route(board_file: Path, jar: Path, work: Path) -> None:
    """Route a board in place, leaving the DSN, the session and Freerouting's log in `work`."""
    work.mkdir(parents=True, exist_ok=True)
    dsn, ses, log = (work / f'{board_file.stem}{suffix}' for suffix in ('.dsn', '.ses', '.log'))
    ses.unlink(missing_ok=True)

    board = pcbnew.LoadBoard(str(board_file))
    for track in list(board.GetTracks()):
        board.Delete(track)
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise RuntimeError(f'{board_file}: the DSN export failed')

    start = time.monotonic()
    command = ['java', '-jar', str(jar), '-de', str(dsn), str(board_file.with_suffix('.kicad_pro')), '-do', str(ses)]
    command += ['-mp', str(PASSES), '--gui.enabled=false', '--api_server.enabled=false', '--mcp_server.enabled=false']
    command += [f'--logging.file.location={work}/']
    with log.open('w') as output:
        subprocess.run(command, check=True, stdout=output, stderr=subprocess.STDOUT, cwd=work)
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise RuntimeError(f'{board_file}: the session import failed, see {log}')
    pcbnew.SaveBoard(str(board_file), board)
    print(f'{board_file}: routed in {time.monotonic() - start:.0f} s')


if __name__ == '__main__':
    jar, work, *boards = (Path(arg).resolve() for arg in sys.argv[1:])
    for board_file in boards:
        route(board_file, jar, work)
