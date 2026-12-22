"""Audit the most recent successful build using the discs and the ELF symbol reader."""
import argparse
import json
from pathlib import Path
import zipfile

from build_matching import compare_previous, matching_units, require
from compiler_id import DEFAULT, OUT, analyze, load, original, summary
from mips_elf import functions


def audit(out, root):
    units = matching_units()
    images = [analyze(*load(root, key))[0] for key in ('en-v1.1', 'jp')]
    report = json.loads((out / 'progress/report.json').read_bytes())
    with zipfile.ZipFile(out / 'sample-progress.zip') as archive:
        require(sorted(archive.namelist()) == ['report.json', 'reports.json'], 'Unexpected files')
        for name in archive.namelist():
            require(archive.read(name) == (out / 'progress' / name).read_bytes(), name)

    by_key = {}
    for group in report['units']:
        _, region, unit = group['name'].split('/')
        path = group['name'] + '.o'
        target, base = [functions(out / 'objects' / side / path) for side in ('target', 'base')]
        names = {f['name'] for f in group['functions']}
        require(names == target.keys() == base.keys(), path)
        for fn in group['functions']:
            name = fn['name']
            key = (unit, name)
            require(key not in by_key, f'Duplicate {key}')
            spec = units[unit][2][name]
            start, end, overlay = spec
            require(region == ('Main' if overlay is None else f'OV{overlay}'), str(key))
            require(int(fn['metadata']['virtual_address']) == start and int(fn['size']) == end-start,
                    f'Wrong location for {key}')
            for image in images:
                require(original(image, spec) == target[name], f'Disc mismatch for {key}')
            exact = target[name] == base[name]
            require(fn['fuzzy_match_percent'] == (100 if exact else 0), f'Incorrect result for {key}')
            by_key[key] = dict(unit=unit, function=name, address=f'{start:08X}', region=region,
                               original_bytes=end-start, result='exact' if exact else 'different')

    require(by_key.keys() == {(u, n) for u, (_, _, specs) in units.items() for n in specs},
            'Missing or extra symbols')
    rows = list(by_key.values())
    compare_previous(rows)
    counts = summary(rows)
    totals = report['measures']
    require((len(rows), counts['exact'], counts['bytes'], sum(r['original_bytes'] for r in rows))
            == tuple(int(totals[k]) for k in ('total_functions', 'matched_functions',
                                              'matched_code', 'total_code')), 'Totals disagree')
    # Preserve the specific gains of this checkpoint while allowing future improvements.
    open_main = set('select_field relative_turn area_parameter choose_column skill_at derive_stats '
                    'swap_slot buy_value sell_value item_field set_gear get_gear reset_unit'.split())
    for r in rows:
        if r['result'] != 'exact':
            require(r['region'] == 'Main' and r['function'] in open_main, 'Regression ' + str(r))
    require(counts['exact'] >= 171 and counts['bytes'] >= 9048, 'Lost checkpoint matches')
    print('PASS - disc ranges, ELF symbols, match flags and progress archive verified.', counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?', default=DEFAULT)
    args = parser.parse_args()
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    audit(directory, args.root)
