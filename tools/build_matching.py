"""Rebuild the SMT I PSX English v1.1 sample, using JP as a cross-check."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import uuid
import zipfile

import compiler_id as cc
from compiler_probes import POINTERS, local_pointers

SOURCE = cc.ROOT / 'matching'
# English addresses with exclusive ends. OV0 is loaded into the shared slot.
ADDITIONS = {
    'encounters': {'party_effects': (0x8004C69C, 0x8004C6B0, None)},
    'decisions': {
        'set_channel': (0x8012463C, 0x8012464C, 0),
        'get_channel': (0x8012464C, 0x80124664, 0),
        'get_profile': (0x80124664, 0x8012467C, 0),
        'set_profile': (0x8012467C, 0x8012468C, 0),
        'set_score_a': (0x801246B4, 0x801246D8, 0),
        'set_score_b': (0x80124700, 0x80124724, 0),
    },
}
IMPORTS = {
    'decisions': {'growth': ('status', 'record_id'), 'inventory': ('present',)},
    'combat': {'growth': ('eligible',)},
    'encounters': {'growth': ('level',)},
}


def matching_units():
    # Reuse the address map, keeping the 177-function compiler experiment reproducible.
    units = {}
    for unit, _, symbols, specs in cc.probes():
        for name, spec in ADDITIONS.get(unit, {}).items():
            require(name not in specs and name not in symbols, 'Duplicate symbol ' + name)
            specs[name] = spec
            symbols[name] = spec[0]
        units[unit] = ((SOURCE / (unit + '.c')).read_text(encoding='utf8'), symbols, specs)
    for unit, providers in IMPORTS.items():
        for provider, names in providers.items():
            for name in names:
                address, _, region = units[provider][2][name]
                symbols = units[unit][1]
                require(region is None and symbols.get(name, address) == address, name)
                symbols[name] = address
    return units


def common_layout(unit, source):
    # The field pointer is loaded with LUI + LW even in the resident executable.
    return local_pointers(unit, source, {**POINTERS, 'encounters': 'party records map_info'})


def compare_previous(rows):
    """Compare identities and lengths, never use saved results to decide a match."""
    def key(row):
        return (row['unit'], row['function'], row['region'], row['address'], int(row['original_bytes']))

    with (SOURCE / 'previous.csv').open(encoding='utf8', newline='') as stream:
        previous = {key(r): r['result'] for r in csv.DictReader(stream)}
    require(len(previous) == 177 and list(previous.values()).count('exact') == 104,
            'Invalid previous sample')
    current = {key(r): r for r in rows}
    require(len(rows) == len(current) and previous.keys() <= current.keys(),
            'Original sample ranges changed or missing')
    lost = [k for k, old in previous.items() if old == 'exact' and current[k]['result'] != 'exact']
    require(not lost, f'Previous exact matches lost: {lost}')
    for k, r in current.items():
        r['previous'] = previous.get(k, 'added')
    prior = cc.summary([current[k] for k in previous])
    added = cc.summary([r for k, r in current.items() if k not in previous])
    print(f"Original sample: {prior['exact']}/177 exact, {prior['bytes']} bytes. "
          f"All 104 prior matches retained. Added: {added['exact']}/{added['probes']} exact.")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def collect(root):
    en, _ = cc.analyze(*cc.load(root, 'en-v1.1'))
    jp, _ = cc.analyze(*cc.load(root, 'jp'))
    cc.prepare()
    units = matching_units()
    objects = cc.compile_candidates(units, common_layout)
    rows = cc.select(cc.compare(objects, units, en, jp))
    cc.validate(rows, units)
    compare_previous(rows)
    cases = cc.verify_leaf(objects, units, en)
    require(cases == 71509, 'Incomplete helper checks')
    print(f'{cases:,} helper cases passed', flush=True)
    by_profile = {}
    for obj in objects:
        key = (obj['unit'], obj['opt'], obj['gpSize'], obj['layout'], obj['aspsxVersion'])
        require(key not in by_profile, 'Duplicate compiler profile')
        by_profile[key] = obj
    for r in rows:
        unit, name = r['unit'], r['function']
        _, symbols, specs = units[unit]
        obj = by_profile[unit, r['opt'], r['G'], r['layout'], r['assembler']]
        fn, = [f for f in obj['functions'] if f['name'] == name]
        original = cc.original(en, specs[name])
        built = cc.link(obj, fn, specs[name][0], symbols)
        require(r['result'] == ('exact' if built == original else 'different'), name)
        r['target'] = original.hex()
        r['base'] = built.hex()
    print('Japanese reference shares', sum(r['jp_identical'] for r in rows),
          'of', len(rows), 'original ranges. Only English counts toward the report.')
    return rows


def verify_elf(data, expected):
    """Independently parse the ELF headers, text, names and function boundaries."""
    require(data[:7] == b'\x7fELF\x01\x01\x01', 'Invalid ELF32 LE header')
    require(struct.unpack_from('<HH', data, 16) == (1, 8), 'Expected MIPS ET_REL')
    table, = struct.unpack_from('<I', data, 32)
    require(struct.unpack_from('<HHH', data, 46) == (40, 5, 4), 'Section layout')
    require(len(data) == table + 200, 'Truncated or extended object')
    sh = [struct.unpack_from('<10I', data, table + 40*i) for i in range(5)]

    def section(i):
        off, length = sh[i][4:6]
        require(off + length <= table, 'Section exceeds file')
        return data[off:off+length]

    names = section(4)
    require([names[s[0]:].split(b'\0', 1)[0] for s in sh] ==
            [b'', b'.text', b'.symtab', b'.strtab', b'.shstrtab'], 'Section names')
    text, symbols, strings = section(1), section(2), section(3)
    require(len(symbols) == 16*(len(expected)+1), 'Symbol count')
    pos = 0
    for i, (name, code) in enumerate(expected, 1):
        idx, off, size, info, other, sec = struct.unpack_from('<IIIBBH', symbols, 16*i)
        require(strings[idx:].split(b'\0', 1)[0] == name.encode(), 'Symbol name')
        require((off, size, info, other, sec) == (pos, len(code), 18, 0, 1), name)
        require(text[off:off+size] == code, 'Object text differs for ' + name)
        pos += size
    require(pos == len(text), 'Unaccounted code')


def save_json(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf8', newline='\n')


def write_project(out, rows):
    result = subprocess.run([cc.node_runtime(), cc.ROOT/'tools/matching_report.cjs'],
                            input=json.dumps(rows).encode(), stdout=subprocess.PIPE,
                            cwd=cc.ROOT, check=True)
    package = json.loads(result.stdout)
    report, config = package['report'], package['config']
    m = report['measures']
    counts = cc.summary(rows)
    require(counts['unlinked'] == 0, 'Unresolved symbols')
    require((m['total_functions'], m['matched_functions'], int(m['matched_code']),
             int(m['total_code'])) == (len(rows), counts['exact'], counts['bytes'],
             sum(r['original_bytes'] for r in rows)), 'Report totals disagree')
    expected = {}
    for r in sorted(rows, key=lambda x: x['address']):
        expected.setdefault('sample/'+r['region']+'/'+r['unit'], []).append(r)
    require(len(expected) == len(config['units']) == len(report['units']), 'Unit count')
    for unit, rep in zip(config['units'], report['units']):
        name = unit['name']
        group = expected.pop(name)
        require(rep['name'] == name and rep['metadata'] == unit['metadata'], name)
        require([(f['name'], int(f['size']), f['fuzzy_match_percent']) for f in rep['functions']]
                == [(r['function'], r['original_bytes'], 100 if r['result']=='exact' else 0)
                    for r in group], 'Function results differ for '+name)
        src = Path(group[0]['layout']) / (group[0]['unit']+'.c')
        require(unit['metadata']['source_path'] == 'src/'+src.as_posix(), name)
        dest = out/'src'/src
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(cc.OUT/'compiler-src'/src, dest)
        for side in ['target', 'base']:
            path = unit[side+'_path']
            require(path == 'objects/'+side+'/'+name+'.o', 'Unexpected output path')
            obj = out/path
            obj.parent.mkdir(exist_ok=True, parents=True)
            obj.write_bytes(bytes.fromhex(package['objects'][path]))
            verify_elf(obj.read_bytes(), [(r['function'], bytes.fromhex(r[side])) for r in group])
    require(not expected, 'Missing unit')
    save_json(out/'objdiff.json', config)
    save_json(out/'progress'/'report.json', report)
    save_json(out/'progress'/'reports.json', package['manifest'])
    (out/'index.html').write_text(package['html'], encoding='utf8')
    with zipfile.ZipFile(out/'sample-progress.zip', 'x', zipfile.ZIP_DEFLATED) as z:
        for name in ['reports.json', 'report.json']:
            z.write(out/'progress'/name, name)
    with zipfile.ZipFile(out/'sample-progress.zip') as z:
        require(z.testzip() is None and z.namelist() == ['reports.json', 'report.json'],
                'Report archive verification failed')
    print(f"Checked {2*len(config['units'])} MIPS objects. Exact matches: "
          f"{counts['exact']}/{len(rows)} functions, {counts['bytes']}/{m['total_code']} bytes.")
    return report


def native_check(out, cli, report):
    subprocess.run([cli, 'report', 'generate', '-o', 'native.json'], cwd=out, check=True)
    other = json.loads((out/'native.json').read_bytes())
    def signatures(doc):
        return sorted((u['name'], f['name'], int(f['size']), f.get('fuzzy_match_percent',0)==100)
                      for u in doc['units'] for f in u.get('functions', []))
    require(signatures(other) == signatures(report), 'objdiff function results differ from exact bytes')
    for key in ('total_code', 'matched_code', 'total_functions', 'matched_functions'):
        require(int(other['measures'].get(key,0)) == int(report['measures'][key]),
                'objdiff disagrees on '+key)
    print('Native objdiff cross-check passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?', default=cc.DEFAULT, help='Folder with both discs')
    parser.add_argument('--objdiff', type=Path, help='Optional path to objdiff-cli for a second comparison')
    parser.add_argument('--no-open', action='store_true', help='Do not launch the dashboard')
    args = parser.parse_args()
    cc.OUT.mkdir(exist_ok=True)
    subprocess.run([cc.node_runtime(), cc.ROOT/'tools/test_matching.cjs'], cwd=cc.ROOT, check=True)
    print('Checking English v1.1 and Japanese discs, then compiling the sample.', flush=True)
    rows = collect(args.root)
    # Inherit build's permissions on Windows. Python 3.13+ restricts
    # mkdtemp to the owner, which can lock out the current restricted token.
    out = cc.OUT / ('matching-' + uuid.uuid4().hex[:12])
    out.mkdir(exist_ok=False)
    print('Local build directory:', out, flush=True)
    (out/'.gitignore').write_text('*\n', encoding='ascii')
    report = write_project(out, rows)
    cli = str(args.objdiff.resolve(strict=True)) if args.objdiff else shutil.which('objdiff-cli')
    if cli:
        native_check(out, cli, report)
    else:
        print('objdiff-cli unavailable. Using the strict byte report only.')
    pointer = cc.OUT/'last-matching.txt'
    tmp = out/'pointer.tmp'
    tmp.write_text(str(out)+'\n', encoding='utf8')
    os.replace(tmp, pointer)
    print('PASS - English v1.1 sample only. No files were published.')
    print('Dashboard:', out/'index.html')
    print('Local sample archive:', out/'sample-progress.zip')
    if os.name == 'nt' and not args.no_open:
        try:
            os.startfile(str(out/'index.html'))
        except OSError:
            print('Open the dashboard path above in your browser.')


if __name__ == '__main__':
    main()
