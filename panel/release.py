"""The project's version: semantic, MAJOR.MINOR.PATCH, by what changed since the last release.

    python -m panel.release bump major|minor|patch  # the version: the last release's next, at that level
    python -m panel.release record <file>           # the fingerprint of this version, to release it, into <file>

panel/compatibility.py says what each level covers. release.json holds the last release's version and fingerprint, and
tests/test_compatibility.py checks that the version has moved past it as far as the changes since require: `bump`
moves it.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from panel.commons.kicad.version import PYPROJECT
from panel.compatibility import LEVELS, Fingerprint, Level, changes, fingerprint, required

REPO = PYPROJECT.parent
RECORD = REPO / 'release.json'
VERSION_LINE = re.compile(r'^version = "(.*)"$', re.MULTILINE)
SEMVER = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)')
Version = tuple[int, int, int]


def parse_version(text: str) -> Version:
    found = SEMVER.fullmatch(text)
    if not found:
        raise ValueError(f'{text!r} is no version: MAJOR.MINOR.PATCH, as 1.2.0')
    major, minor, patch = (int(part) for part in found.groups())
    return major, minor, patch


def text(version: Version) -> str:
    return '.'.join(str(part) for part in version)


def version(pyproject: str) -> Version:
    """The version in a pyproject.toml, its text."""
    found = VERSION_LINE.findall(pyproject)
    if len(found) != 1:
        raise ValueError(f'pyproject.toml takes one version line: found {found}')
    return parse_version(found[0])


def with_version(pyproject: str, new: Version) -> str:
    version(pyproject)
    return VERSION_LINE.sub(f'version = "{text(new)}"', pyproject)


def bumped(release: Version, level: Level) -> Version:
    """The release's next version, at that level."""
    major, minor, patch = release
    return {'major': (major + 1, 0, 0), 'minor': (major, minor + 1, 0), 'patch': (major, minor, patch + 1)}[level]


def allowed(release: Version, level: Level) -> list[Version]:
    """The versions that may follow a release with changes of that level: its next, at that level or above."""
    return [bumped(release, at) for at in LEVELS[LEVELS.index(level) :]]


def problem(current: Version, record: Mapping[str, Any] | None, now: Fingerprint) -> str | None:
    """What's wrong with the current version, after the release `record` and the changes since to `now`; before any
    release, nothing."""
    if record is None:
        return None
    release = parse_version(record['version'])
    found = changes(prints(record), now)
    level = required(found)
    versions = allowed(release, level)
    if current in versions:
        return None
    listed = ''.join(f'\n  {at}: {what}' for at in ('major', 'minor') for what in found[at])
    return (
        f'the version is {text(current)}, after {text(release)}: a {level} release, {" or ".join(map(text, versions))}.'
        f' Run `python -m panel.release bump {level}`, then `make generate`.{listed}'
    )


def load(path: Path | None = None) -> dict[str, Any] | None:
    """A release's record: release.json, the last release's, unless another."""
    path = path or RECORD
    return json.loads(path.read_text()) if path.exists() else None


def prints(record: Mapping[str, Any]) -> Fingerprint:
    """A release's fingerprint, from its record."""
    return {level: dict(record[level]) for level in ('major', 'minor')}


def dump(record: Mapping[str, Any]) -> str:
    return json.dumps(record, indent=2, sort_keys=True) + '\n'


def main(args: list[str]) -> None:
    match args:
        case ['bump', ('major' | 'minor' | 'patch') as level]:
            record, pyproject = load(), PYPROJECT.read_text()
            new = bumped(parse_version(record['version']) if record else version(pyproject), level)
            PYPROJECT.write_text(with_version(pyproject, new))
            print(text(new))
        case ['record', path]:
            Path(path).write_text(dump({'version': text(version(PYPROJECT.read_text())), **fingerprint()}))
        case _:
            sys.exit(f'usage: python -m panel.release bump <level> | record <file>\n{__doc__}')


if __name__ == '__main__':
    main(sys.argv[1:])
