"""Build a local program-span report for SMT I PSX. No network publishing here."""
import argparse
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys

from build_matching import require
from compiler_id import DEFAULT, OUT, ROOT, load
from function_map import MAIN, SLOT, WINDOWS, TABLE, COUNT, JRA, discover
from test_matching_build import audit

# Whole ranges, exclusive ends, alignment and inline library records included.
EXT = 0x801281B8
PUBLIC = OUT / 'tracking'
VERSION = 'en-v1.1'
LABELS = {'Main': 'Resident program', 'Extension': 'English extension (reserved)'}
NOTE = ('English v1.1 provisional program spans. Exact matches only. Includes padding, SDK code '
        'and the full 31,304-byte English extension reserved as unmatched. Function total unknown.')


def spans(exe, data):
    table = struct.unpack_from(f'<{COUNT}I', exe, TABLE - MAIN + 2048)
    require(table[0] == 0 and table[-1] <= len(data) and
            all(a < b and b % 2048 == 0 for a, b in zip(table, table[1:])), 'Archive layout')
    blocks = [exe[2048:]] + [data[a:b] for a, b in zip(table[:8], table[1:9])]
    limits = {}
    for i, (name, lo, hi, _) in enumerate(WINDOWS):
        base = SLOT if i else MAIN
        require(0 <= lo < hi <= len(blocks[i]) and lo % 4 == hi % 4 == 0, name)
        require(struct.unpack_from('<I', blocks[i], hi - 8)[0] == JRA, name)
        limits[name] = (base + lo, base + hi)
    # The loader at 8001A2C0 copies the last extent of archive block 10
    # to EXT and calls it. Reserve it as a unit without inspecting the payload.
    n, start, image, last, end = struct.unpack_from('<5I', data, table[10])
    require(n == 3 and start == 20 and start < image < last < end <= table[11]-table[10],
            'English extent table')
    require((last, end) == (0xA754, 0x1219C), 'Review extension length')
    limits['Extension'] = EXT, EXT + end - last
    require(len(limits) == 10 and sum(z-a for a,z in limits.values()) == 816468,
            'Review program layout')
    return limits, blocks


def inspect_flow(limits, blocks):
    """Check direct control transfers. A shared address need not identify a unique overlay."""
    counts = dict(branches=0, jumps=0, calls=0, shared_calls=0, extension_calls=0)
    for i, (name, lo, hi, _) in enumerate(WINDOWS):
        begin, end = limits[name]
        words = struct.unpack_from(f'<{(hi-lo)//4}I', blocks[i], lo)
        for index, word in enumerate(words):
            pc = begin + 4*index
            op = word >> 26
            if op in (1, 4, 5, 6, 7):
                target = pc + 4 + 4 * (((word & 65535) ^ 32768) - 32768)
                require(begin <= target < end, f'Branch outside {name} at {pc:08X}')
                counts['branches'] += 1
            elif op in (2, 3):
                target = ((pc+4) & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
                allowed = ['Main', 'Extension', name] if i else list(limits)
                hits = {k for k in allowed if limits[k][0] <= target < limits[k][1]}
                require(hits, f'Uncovered target from {name} at {pc:08X}')
                counts['calls' if op == 3 else 'jumps'] += 1
                if op == 3 and 'Extension' in hits:
                    counts['extension_calls'] += 1
                elif op == 3 and not i and 'Main' not in hits:
                    counts['shared_calls'] += 1
    return counts


def code(total, matching):
    return dict(total=total, matching=matching, non_matching=0, linked=0)


def assemble(limits, records, commit):
    amounts = {k: 0 for k in limits}
    previous = {}
    for region, address, size, exact in sorted(records):
        lo, hi = limits[region]
        require(region != 'Extension' and size > 0 and size % 4 == address % 4 == 0 and
                lo <= address < address+size <= hi, 'Invalid sample interval')
        require(address >= previous.get(region, lo), 'Duplicate or overlapping interval')
        previous[region] = address+size
        if exact:
            amounts[region] += size
    areas = []
    for name, (a,b) in limits.items():
        info = (f'0x{a:08X} to 0x{b:08X} (exclusive). ' +
                ('Full stored extent reserved. Internal code and data boundaries unverified.'
                 if name == 'Extension' else 'Exact matches only. Includes internal alignment.'))
        areas.append(dict(name=LABELS.get(name, name), description=info, code=code(b-a, amounts[name])))
    return dict(version=VERSION, unit='span bytes', layout='treemap', commit=commit, message=NOTE,
                code=code(sum(b-a for a,b in limits.values()), sum(amounts.values())), areas=areas)


def revision():
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()
    dirty = git('status', '--porcelain', '--untracked-files=all', '--',
                'matching', 'src', 'linker', 'tools', 'targets.json')
    allowed = {'?? tools/program_progress.py', '?? tools/test_program_progress.py',
               '?? tools/progress_gui.py'}
    require(set(dirty.splitlines()) <= allowed, 'Commit the build inputs before reporting')
    return git('rev-parse', 'HEAD')


def generate(root):
    commit = revision()
    subprocess.run([sys.executable, ROOT/'tools/build_matching.py', root, '--no-open'],
                   cwd=ROOT, check=True)
    folder = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    require(folder.resolve().parent == OUT.resolve(), 'Unexpected comparison directory')
    audit(folder, root)
    exe, data = load(root, VERSION)
    limits, blocks = spans(exe, data)
    flow = inspect_flow(limits, blocks)
    _, rows, calls = discover(exe, data)
    require(flow['calls'] == len(calls), 'Call count mismatch')
    starts = {(r[0], int(r[1],16)) for r in rows}
    sample = json.loads((folder/'progress/report.json').read_bytes())
    records = [(unit['name'].split('/')[1], int(fn['metadata']['virtual_address']),
                int(fn['size']), fn['fuzzy_match_percent']==100)
               for unit in sample['units'] for fn in unit['functions']]
    require(commit == revision(), 'Source changed during verification')
    report = assemble(limits, records, commit)
    known = {(m,a) for m,a,_,_ in records}
    exact = sum(x[3] for x in records)
    require(report['code']['matching'] == int(sample['measures']['matched_code']), 'Byte mismatch')
    review = dict(commit=commit, direct_transfers=flow, sample=len(records), exact=exact,
                  scanned=len(starts), additional_sample_starts=len(known-starts),
                  candidates_outside_sample=len(starts-known), archive_ranges=COUNT-1)
    PUBLIC.mkdir(exist_ok=True)
    for path, result in [('report.json', report), ('audit.json', review)]:
        tmp = folder/(path+'.tmp')
        tmp.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8', newline='\n')
        tmp.replace(PUBLIC/path)
    with (PUBLIC/'ranges.csv').open('w', encoding='utf8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['region','start','end_exclusive','span_bytes','exact_bytes','audited','exact'])
        for (name,(lo,hi)), area in zip(limits.items(), report['areas']):
            checks = [flag for m,a,n,flag in records if m == name]
            writer.writerow([name,hex(lo),hex(hi),hi-lo,area['code']['matching'],len(checks),sum(checks)])
    print(review)
    print('Local only. Provisional span coverage %.6f%%' %
          (report['code']['matching']*100/report['code']['total']))
    print(PUBLIC/'report.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=DEFAULT)
    generate(parser.parse_args().root.resolve())
