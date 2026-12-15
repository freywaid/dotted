"""
Tests for .github/workflows/publish.yml: the macOS wheel jobs are ALWAYS
first. The publish workflow runs these before it builds a wheel, so a
release with them anywhere else stops there.
"""
import pathlib
import re


PUBLISH = pathlib.Path(__file__).resolve().parents[1] / '.github' / 'workflows' / 'publish.yml'


def wheel_matrix(text):
    """
    The wheels job's matrix in a workflow's text: its top-level keys, and
    the os of each job in the order listed. Comments are left out.
    """
    job = text[text.index('\n  wheels:\n'):]
    matrix = job[job.index('\n      matrix:\n') + len('\n      matrix:\n'):job.index('\n    runs-on:')]
    lines = [line for line in matrix.splitlines() if not line.lstrip().startswith('#')]
    keys = [m.group(1) for m in (re.match(r' {8}(\w+):', line) for line in lines) if m]
    systems = re.findall(r'\bos: *([\w.-]+)', '\n'.join(lines))
    return keys, systems


def macos_leads(text):
    """
    True if the macOS jobs come before every other wheel job. An os or
    python list beside `include` fails it: GitHub queues the jobs those
    make ahead of the ones under `include`.
    """
    keys, systems = wheel_matrix(text)
    macos = [name for name in systems if name.startswith('macos')]
    return keys == ['include'] and bool(macos) and systems[:len(macos)] == macos


def test_macos_wheel_jobs_are_always_first():
    """
    macOS runners are the scarce ones, so the macOS jobs lead the queue.
    If this fails, put them back first: do not change the test.
    """
    assert macos_leads(PUBLISH.read_text(encoding='utf-8')), (
        'the macOS jobs must be FIRST in the wheels matrix of publish.yml')


def test_macos_check_catches_a_reordering():
    """
    The check fails for a matrix with macOS last, missing, or under
    `include` beside an os list.
    """
    workflow = '\n  wheels:\n    strategy:\n      matrix:\n{}\n    runs-on: x\n'
    mac = '          - {os: macos-15, python: cp311}'
    linux = '          - {os: ubuntu-latest, python: cp311}'
    include = '        include:'
    lists = '        os: [ubuntu-latest]\n        python: [cp311]'
    assert macos_leads(workflow.format('\n'.join([include, mac, linux])))
    assert not macos_leads(workflow.format('\n'.join([include, linux, mac])))
    assert not macos_leads(workflow.format('\n'.join([include, mac, linux, mac])))
    assert not macos_leads(workflow.format('\n'.join([include, linux])))
    assert not macos_leads(workflow.format('\n'.join([lists, include, mac])))
