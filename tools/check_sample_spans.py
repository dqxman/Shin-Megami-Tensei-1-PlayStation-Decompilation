"""Check the 658-function sample without a Git revision or writing tracking reports."""
from collections import Counter
from pathlib import Path
from struct import unpack_from
import json
import sys

from additional_units import ADDITIONAL, CHECKPOINT_505, CHECKPOINT_525, CHECKPOINT_531, CHECKPOINT_586, CHECKPOINT_600, CHECKPOINT_608, CHECKPOINT_610, CHECKPOINT_612, CHECKPOINT_614, CHECKPOINT_616, CHECKPOINT_619, CHECKPOINT_620, CHECKPOINT_623, CHECKPOINT_626, CHECKPOINT_628, CHECKPOINT_630, CHECKPOINT_632, CHECKPOINT_634, CHECKPOINT_637, CHECKPOINT_640, CHECKPOINT_641, CHECKPOINT_645, CHECKPOINT_648, CHECKPOINT_651, CHECKPOINT_655, CHECKPOINT_657, CHECKPOINT_658
from build_matching import enemy_callback, item_targets, matching_units, require, skill_targets
from compiler_id import DEFAULT, OUT, load
from function_map import MAIN, SLOT, JRA, discover
from program_progress import spans, inspect_flow, assemble, VERSION
from test_matching_build import audit


def check(root):
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    require(directory.resolve().parent == OUT.resolve(), 'Build location')
    audit(directory, root)
    sample = json.loads((directory / 'progress/report.json').read_bytes())
    exe, data = load(root, VERSION)
    limits, blocks = spans(exe, data)
    flow = inspect_flow(limits, blocks)
    _, _, calls = discover(exe, data)
    require(flow['calls'] == len(calls), 'Call count mismatch')
    targets = {(region, int(pc, 16)) for _, _, region, pc in calls}
    units = matching_units()
    indirect = skill_targets(units, {None: blocks[0]})
    # Main JALs into a shared slot need overlay context. Accept only calls
    # inside the verified skill handlers bound to a specific OV0 wrapper.
    shared = {(int(pc, 16), int(dest, 16)) for src, pc, region, dest in calls
              if src == 'Main' and region == 'Shared slot'}
    for unit in ('skill_dispatch', 'skill_special'):
        _, symbols, ranges = units[unit]
        for name, (dest, _, _) in units['skill_stages'][2].items():
            if name not in symbols:
                continue
            require(symbols[name] == dest and any(
                (pc, dest) in shared for start, end, _ in ranges.values()
                if ('Main', start) in indirect for pc in range(start, end, 4)),
                'Missing shared-slot skill call to ' + name)
            targets.add(('OV0', dest))
    indirect.update(item_targets(units, {None: blocks[0]}))
    indirect.add(enemy_callback(units, {0: blocks[1]}))
    entries = targets | indirect
    records = [(group['name'].split('/')[1], int(fn['metadata']['virtual_address']),
                int(fn['size']), fn['fuzzy_match_percent'] == 100)
               for group in sample['units'] for fn in group['functions']]
    report = assemble(limits, records, None)
    totals = report['code']
    require(len(records) == 658 and all(r[3] for r in records)
            and totals['matching'] == int(sample['measures']['matched_code']) == 81680,
            'Unexpected 658 sample')
    added = []
    for _, functions in (ADDITIONAL | CHECKPOINT_505 | CHECKPOINT_525 | CHECKPOINT_531 | CHECKPOINT_586 | CHECKPOINT_600 | CHECKPOINT_608 | CHECKPOINT_610 | CHECKPOINT_612 | CHECKPOINT_614 | CHECKPOINT_616 | CHECKPOINT_619 | CHECKPOINT_620 | CHECKPOINT_623 | CHECKPOINT_626 | CHECKPOINT_628 | CHECKPOINT_630 | CHECKPOINT_632 | CHECKPOINT_634 | CHECKPOINT_637 | CHECKPOINT_640 | CHECKPOINT_641 | CHECKPOINT_645 | CHECKPOINT_648 | CHECKPOINT_651 | CHECKPOINT_655 | CHECKPOINT_657 | CHECKPOINT_658).values():
        for name, (start, end, overlay) in functions.items():
            require(overlay in (None, 0), name)
            region, block, base = (('Main', blocks[0], MAIN) if overlay is None
                                   else ('OV0', blocks[1], SLOT))
            require((region, start, end-start, True) in records, name)
            # Only verified table destinations and the registered callback can use indirect entry.
            require((region, start) in entries, 'Missing caller for ' + name)
            require(not any((region, p) in entries for p in range(start+4, end, 4)),
                    'Interior call target in ' + name)
            for address in (start-8, end-8):
                require(unpack_from('<I', block, address-base)[0] == JRA, 'Boundary ' + name)
            for pc in range(start, end, 4):
                word = unpack_from('<I', block, pc-base)[0]
                op = word >> 26
                if op in (1, 4, 5, 6, 7):
                    dest = pc+4 + 4 * (((word & 65535) ^ 32768) - 32768)
                elif op == 2:
                    dest = ((pc+4) & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
                else:
                    continue
                require(start <= dest < end, 'Direct branch or jump leaves ' + name)
            added.append(end-start)
    require((len(added), sum(added)) == (298, 43644), 'New function count or size')
    print('PASS 298 post-360 entries with verified callers, dispatch pointers or callback registration and checked boundaries')
    counts = Counter(r[0] for r in records)
    for region, area in zip(limits, report['areas']):
        code = area['code']
        print(f"{region:10} {counts[region]:3} exact  {code['matching']:6,} / {code['total']:7,} bytes")
    print('Provisional English span coverage %.6f%%' % (100*totals['matching']/totals['total']))
    print(report['message'])


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
