"""Exercise the linked checkpoint objects on both discs with the existing paired suites."""
import argparse
from collections import Counter
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path
from struct import iter_unpack
from unittest.mock import patch
from uuid import uuid4

from battle_cpu import BASE
from build_matching import GROUPS, INDEXED_317, matching_units, require
from compiler_id import OUT
from mips_elf import functions
import test_combat
import test_decisions
import test_fusion
from verify import DEFAULT, load


@contextmanager
def suite_output():
    # Inherit build/ permissions as build_matching.py does. Owner-only
    # temporary directories can deny cleanup under a restricted Windows token.
    folder = OUT / ('suite317-' + uuid4().hex)
    folder.mkdir()
    try:
        yield folder
    finally:
        for name in ('fusion-quick.json', 'fusion-verified.json'):
            (folder / name).unlink(missing_ok=True)
        folder.rmdir()


def exercise(image, directory, unit, suite, machine, specs, full):
    # The older suites expect one section per index at a synthetic address.
    # Use these keys only to transport sections. Absolute calls and jump tables
    # in a matching build must run at their original Main/overlay addresses.
    sections = {}
    used = Counter()
    groups = {}
    for i, (a, end, name, _) in enumerate(suite.INDEX):
        start, stop, overlay = specs[name]
        require((start, stop) == (BASE+a, BASE+end), name)
        region = 'Main' if overlay is None else f'OV{overlay}'
        if region not in groups:
            path = directory / 'objects/base/sample' / region / (unit + '.o')
            groups[region] = functions(path)
        sections[0x80300000+4096*i] = groups[region][name]

    class Linked(machine):
        def __init__(self, exe, data, compiled, *args):
            super().__init__(exe, data, None, *args)
            self.linked = compiled is not None
            if not self.linked:
                return
            require(compiled is sections, unit)
            for i, (a, end, name, _) in enumerate(suite.INDEX):
                block = compiled[0x80300000+4096*i]
                require(self.entries[name] == BASE+a and self.m[a:end] == block, name)
                for j, (word,) in enumerate(iter_unpack('<I', block)):
                    self.code[BASE+a+4*j] = word

        def run(self, name, *args, **kwargs):
            result = super().run(name, *args, **kwargs)
            if self.linked:
                used[name] += 1
            return result

    # Keep the original suites, assertions and controlled external calls.
    # Isolate their output files and suppress their relocated-build summaries.
    log = StringIO()
    with suite_output() as tmp, \
            patch.object(suite, 'compile_one', return_value=sections), \
            patch.object(suite, machine.__name__, Linked), \
            patch.object(suite, 'BUILD', Path(tmp), create=True), redirect_stdout(log):
        if suite is test_fusion:
            suite.verify(*image, quick=not full)
        else:
            suite.verify(*image)
    require(set(used) == {n for _, _, n, _ in suite.INDEX}, f'Incomplete suite in {unit}')
    print(f'{unit} passed {sum(used.values()):,} paired calls across {len(used)} entry points')
    for name in INDEXED_317[unit]:
        print(f'  {name:20} {used[name]:6} direct calls')
    return used


def check_ranges(units):
    # Some indexes share a routine. Count one body per region and address.
    ranges = {}
    for unit, (_, _, specs) in units.items():
        for name, (a, b, region) in specs.items():
            ranges.setdefault(region, []).append((a, b, unit, name))
    covered = set()
    for region, entries in ranges.items():
        end = 0
        for a, b, unit, name in sorted(entries):
            require(end <= a < b, f'Overlapping or empty range {unit}/{name}')
            covered.add((region, a, b))
            end = b
    indexed = set()
    for unit, (source, overlay, _) in GROUPS.items():
        for a, b, name, _ in source.INDEX:
            key = (overlay if a >= 0x110000 else None, BASE+a, BASE+b)
            require(key in covered, f'Missing indexed range {unit}/{name}')
            indexed.add(key)
    print(f'Covered all {len(indexed)} distinct indexed ranges in {len(GROUPS)} subsystems')


def check(root, full):
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    units = matching_units()
    check_ranges(units)
    for version in ('en-v1.1', 'jp'):
        image = load(root, version)
        total = 0
        for unit, suite, machine in (
                ('combat', test_combat, test_combat.Combat),
                ('decisions', test_decisions, test_decisions.Decisions),
                ('fusion', test_fusion, test_fusion.Overlay)):
            used = exercise(image, directory, unit, suite, machine, units[unit][2], full)
            total += sum(used.values())
        print(f'PASS {version} {total:,} paired calls with controlled dependencies', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=DEFAULT)
    parser.add_argument('--full', action='store_true', help='Include the larger fusion preview sweep')
    args = parser.parse_args()
    check(args.root, args.full)
