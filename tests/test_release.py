"""Releases: the version, its tag and its next ones, the record of the last release, and the release's notes."""

import json
import subprocess
from pathlib import Path

import pytest

from panel import release
from panel.commons.kicad.version import PYPROJECT, VERSION
from panel.compatibility import Fingerprint

PROJECT = '[project]\nname = "a320-cockpit"\n# The version\nversion = "{}"\n\n[tool.mypy]\npython_version = "3.11"\n'
PRINTS: Fingerprint = {'major': {'lights: holes': 'a'}, 'minor': {'lights: faceplate': 'b'}}


def test_the_version_is_pyprojects() -> None:
    assert release.version(PYPROJECT.read_text()) == release.parse_version(VERSION)


@pytest.mark.parametrize('version', ['1', '1.0', '01.0.0', '1.0.0-rc.1', 'v1.0.0', ''])
def test_the_version_is_major_minor_patch(version: str) -> None:
    with pytest.raises(ValueError, match=r'MAJOR\.MINOR\.PATCH'):
        release.version(PROJECT.format(version))


def test_a_new_version_changes_the_version_line_only() -> None:
    assert release.with_version(PROJECT.format('1.9.9'), (1, 10, 0)) == PROJECT.format('1.10.0')
    assert release.tag((1, 10, 0)) == 'v1.10.0'


def test_each_level_bumps_its_part_and_resets_those_below() -> None:
    assert release.bumped((1, 2, 3), 'major') == (2, 0, 0)
    assert release.bumped((1, 2, 3), 'minor') == (1, 3, 0)
    assert release.bumped((1, 2, 3), 'patch') == (1, 2, 4)
    assert release.level_between((1, 2, 3), (2, 0, 0)) == 'major'
    assert release.level_between((1, 2, 3), (1, 2, 4)) == 'patch'


def test_after_a_release_the_version_is_its_next_as_far_as_the_changes_go() -> None:
    """A minor change allows the next minor or major release, not the next patch, nor skipping one."""
    assert release.allowed((1, 2, 3), 'minor') == [(1, 3, 0), (2, 0, 0)]
    record = {'version': '1.2.3', **PRINTS}
    minor: Fingerprint = {'major': PRINTS['major'], 'minor': {'lights: faceplate': 'c'}}
    assert release.problem((1, 3, 0), record, minor) is None
    assert release.problem((2, 0, 0), record, minor) is None
    for version in ((1, 2, 4), (1, 4, 0), (1, 2, 3)):
        problem = release.problem(version, record, minor)
        assert problem and 'a minor release, 1.3.0 or 2.0.0' in problem
        assert 'bump minor' in problem and 'minor: lights: faceplate' in problem


def test_after_a_release_the_version_moves_on_even_without_changes() -> None:
    record = {'version': '1.2.3', **PRINTS}
    assert release.problem((1, 2, 4), record, PRINTS) is None
    problem = release.problem((1, 2, 3), record, PRINTS)
    assert problem and 'a patch release, 1.2.4 or 1.3.0 or 2.0.0' in problem


def test_before_the_first_release_any_version_goes() -> None:
    assert release.problem((1, 0, 0), None, PRINTS) is None


def test_once_released_the_version_moves_to_the_next_patch_unless_it_moved_already() -> None:
    record = {'version': '1.2.3', **PRINTS}
    assert release.released(record, PROJECT.format('1.2.3')) == PROJECT.format('1.2.4')
    assert release.released(record, PROJECT.format('2.0.0')) == PROJECT.format('2.0.0')


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A pyproject.toml at 1.2.3, and where release.json goes, with a fingerprint that doesn't change."""
    pyproject = tmp_path / 'pyproject.toml'
    pyproject.write_text(PROJECT.format('1.2.3'))
    monkeypatch.setattr(release, 'PYPROJECT', pyproject)
    monkeypatch.setattr(release, 'RECORD', tmp_path / 'release.json')
    monkeypatch.setattr(release, 'fingerprint', lambda: PRINTS)
    return tmp_path


def test_the_commands_tag_record_and_bump(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    release.main(['tag'])
    release.main(['bump', 'minor'])  # before the first release: from the version
    release.main(['record', str(project / 'build' / 'v1.3.0.json')])  # build/ made, as in CI's fresh checkout
    assert json.loads((project / 'build' / 'v1.3.0.json').read_text()) == {'version': '1.3.0', **PRINTS}
    release.main(['released', str(project / 'build' / 'v1.3.0.json')])
    assert release.load(project / 'release.json') == {'version': '1.3.0', **PRINTS}
    release.main(['bump', 'major'])  # from the last release
    release.main(['bump', 'patch'])
    assert capsys.readouterr().out == 'v1.2.3\n1.3.0\n1.3.1\n2.0.0\n1.3.1\n'
    assert (project / 'pyproject.toml').read_text() == PROJECT.format('1.3.1')
    with pytest.raises(SystemExit, match='usage'):
        release.main(['bump', 'twice'])


def test_the_first_releases_notes() -> None:
    notes = release.notes('v1.0.0', None, {}, [])
    assert '`a320-cockpit-kit-v1.0.0.zip`' in notes and 'print `v1.0.0`' in notes
    assert notes.endswith('The first release.\n')


def test_a_releases_notes_say_what_kind_it_is_what_changed_and_the_commits() -> None:
    notes = release.notes('v2.0.0', 'v1.2.3', {'major': ['lights: holes'], 'minor': []}, ['- Move a Korry'])
    assert 'A major release: the faceplates and the boards made from v1.2.3 no longer all work with it' in notes
    assert notes.endswith('What changed:\n\n- major: lights: holes\n\nCommits since v1.2.3:\n\n- Move a Korry\n')


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with a commit, then a release and a commit after it, out of the user's git configuration."""
    monkeypatch.setenv('GIT_CONFIG_GLOBAL', '/dev/null')
    monkeypatch.setenv('GIT_CONFIG_NOSYSTEM', '1')
    for who in ('AUTHOR', 'COMMITTER'):
        monkeypatch.setenv(f'GIT_{who}_NAME', 'Builder')
        monkeypatch.setenv(f'GIT_{who}_EMAIL', 'builder@example.com')

    def git(*args: str) -> None:
        subprocess.run(['git', *args], cwd=tmp_path, check=True, capture_output=True)

    git('init', '--quiet')
    for message, tag in (('Describe the lights', 'v1.0.0'), ('Describe ELEC', None), ('Route ELEC', 'v1.1.0')):
        git('commit', '--quiet', '--allow-empty', '-m', message)
        if tag:
            git('tag', '-a', tag, '-m', f'Release {tag}')
    return tmp_path


def test_the_previous_release_is_the_last_tag_before(repo: Path) -> None:
    assert release.previous('v1.0.0', repo) is None
    assert release.previous('v1.1.0', repo) == 'v1.0.0'
