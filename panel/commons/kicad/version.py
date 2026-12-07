"""The project's version, and the commit the boards are built from: each board's back prints them beside its barcode.

VERSION is pyproject.toml's, the project's one version: the boards print it, their title blocks carry it as their
revision, and a release tags it (`v1.0.0`). It is semantic, MAJOR.MINOR.PATCH, by what changed since the last release
(panel/compatibility.py). The commit is a KiCad text variable, COMMIT: `make pcbs` has KiBot set it to the commit
the boards are built from (`git describe`, `-dirty` with uncommitted changes, kibot.yaml), and in KiCad the project's
own value, UNKNOWN_COMMIT, stands in for it.

The boards' license, LICENSE, goes in their schematics' and boards' title blocks, as REUSE.toml gives it to their
projects.
"""

import tomllib
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[3] / 'pyproject.toml'
VERSION: str = tomllib.loads(PYPROJECT.read_text())['project']['version']
COMMIT = 'COMMIT'
UNKNOWN_COMMIT = 'unknown'
COMMIT_WIDTH = len('01234567-dirty')  # git describe's short hash, in a tree with changes
LICENSE = 'CERN-OHL-P-2.0'

# What a board's back prints, and how many characters it takes, its commit expanded
VERSION_TEXT = f'v{VERSION} ${{{COMMIT}}}'
VERSION_LENGTH = len(f'v{VERSION} ') + COMMIT_WIDTH
