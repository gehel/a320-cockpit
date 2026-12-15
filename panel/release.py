"""Releases: `make release` tags pyproject.toml's version, and CI's Release workflow publishes it.

    python -m panel.release tag                     # the version's tag: v1.2.0
    python -m panel.release bump major|minor|patch  # the version: the last release's next, at that level
    python -m panel.release record <file>           # the fingerprint of this version, to release it, into <file>
    python -m panel.release released <file>         # on main, after a release: <file>, its record, becomes
                                                    # release.json, and the version moves past it
    python -m panel.release notes <tag>             # the release's notes, in markdown

The version is semantic, MAJOR.MINOR.PATCH: panel/compatibility.py says what each level covers. release.json holds
the last release's version and fingerprint, and tests/test_compatibility.py checks that the version has moved past
it as far as the changes since require: `bump` moves it.

Pushing the tag starts the Release workflow (.github/workflows/release.yml): it checks the tag is the version's,
runs the Python checks and builds the kit from the tag (python.yml and kit.yml), publishes the kit's zip in a GitHub
release, then records the release on `main` and moves the version to its next patch.
"""

from __future__ import annotations

import json
import re
import subprocess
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

# What a release says to whoever built from the one before
SAYS: dict[Level, str] = {
    'major': 'the faceplates and the boards made from {} no longer all work with it',
    'minor': 'the faceplates and the boards made from {} still work with it; the other printed parts may not',
    'patch': 'what there is to build is as in {}',
}


def parse_version(text: str) -> Version:
    found = SEMVER.fullmatch(text)
    if not found:
        raise ValueError(f'{text!r} is no version: MAJOR.MINOR.PATCH, as 1.2.0')
    major, minor, patch = (int(part) for part in found.groups())
    return major, minor, patch


def text(version: Version) -> str:
    return '.'.join(str(part) for part in version)


def tag(version: Version) -> str:
    return f'v{text(version)}'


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


def level_between(before: Version, after: Version) -> Level:
    return 'major' if after[0] != before[0] else 'minor' if after[1] != before[1] else 'patch'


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


def released(record: Mapping[str, Any], pyproject: str) -> str:
    """pyproject.toml, its text, after the release `record`: its version moved past it, if not already."""
    release, current = parse_version(record['version']), version(pyproject)
    return pyproject if current > release else with_version(pyproject, bumped(release, 'patch'))


def _git(*args: str, repo: Path = REPO) -> str:
    return subprocess.run(['git', *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def previous(release: str, repo: Path = REPO) -> str | None:
    """The release tagged before `release`, if any."""
    try:
        return _git('describe', '--tags', '--abbrev=0', '--match=v[0-9]*', f'{release}^', repo=repo)
    except subprocess.CalledProcessError:
        return None


def notes(release: str, before: str | None, found: Mapping[Level, list[str]], commits: list[str]) -> str:
    """A release's notes: the kit to download, what kind of release it is and what changed, then the commits."""
    kit = f'a320-cockpit-kit-{release}.zip'
    lines = [
        f'The kit to build the panels at {release}: download `{kit}` and start from its README. The boards built'
        f' from it print `{release}` and the commit on their back.',
        '',
    ]
    if before is None:
        return '\n'.join([*lines, 'The first release.']) + '\n'
    level = level_between(parse_version(before[1:]), parse_version(release[1:]))
    lines.append(
        f'A {level} release: {SAYS[level].format(before)} (panel/compatibility.py says what each level covers).'
    )
    listed = [f'- {at}: {what}' for at in ('major', 'minor') for what in found.get(at, [])]
    if listed:
        lines += ['', 'What changed:', '', *listed]
    return '\n'.join([*lines, '', f'Commits since {before}:', '', *commits]) + '\n'


def main(args: list[str]) -> None:
    match args:
        case ['tag']:
            print(tag(version(PYPROJECT.read_text())))
        case ['bump', ('major' | 'minor' | 'patch') as level]:
            record, pyproject = load(), PYPROJECT.read_text()
            new = bumped(parse_version(record['version']) if record else version(pyproject), level)
            PYPROJECT.write_text(with_version(pyproject, new))
            print(text(new))
        case ['record', path]:
            # Into build/ in CI, which a fresh checkout doesn't have
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(dump({'version': text(version(PYPROJECT.read_text())), **fingerprint()}))
        case ['released', path]:
            record = load(Path(path))
            assert record, f'no record in {path}'
            RECORD.write_text(dump(record))
            PYPROJECT.write_text(released(record, PYPROJECT.read_text()))
            print(text(version(PYPROJECT.read_text())))
        case ['notes', release]:
            before = previous(release)
            record = load()
            found = changes(prints(record), fingerprint()) if record else {}
            commits = _git('log', '--reverse', '--format=- %s', f'{before}..{release}').splitlines() if before else []
            print(notes(release, before, found, commits), end='')
        case _:
            sys.exit(
                f'usage: python -m panel.release tag | bump <level> | record <file> | released <file> | notes <tag>'
                f'\n{__doc__}'
            )


if __name__ == '__main__':
    main(sys.argv[1:])
