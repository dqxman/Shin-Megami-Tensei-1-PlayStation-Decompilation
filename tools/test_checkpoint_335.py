"""Compare Main stat and HP helpers with both discs and independent boundary cases."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, MASK, PARTY, Machine
from build_matching import HELPERS_335, TABLES, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from verify import DEFAULT, load


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = [Machine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    counts = Counter()
    readers = ('strength', 'intelligence', 'magic', 'vitality', 'agility', 'luck')
    for unit, dependencies in [('inventory', readers), ('combat', ('hp_delta',))]:
        obj = functions(directory / 'objects/base/sample/Main' / (unit + '.o'))
        for name in (*HELPERS_335[unit], *dependencies):
            start, end, overlay = units[unit][2][name]
            disc = ref.m[start-BASE:end-BASE]
            require(overlay is None and len(disc) == end-start and obj[name] == disc, name)
            for cpu, block in ((ref, disc), (linked, obj[name])):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    # build_matching compares each compiler-emitted table against both discs.
    # Independently check that all six dispatch targets lie inside their owner.
    tables = []
    for name in ('effective_stat', 'change_base_stat'):
        section, address, count, width = TABLES['inventory', name]
        require((section, count, width) == ('.rdata', 6, 4), name)
        start, end, _ = units['inventory'][2][name]
        targets = tuple(ref.get(address+i*width) for i in range(count))
        require(len(set(targets)) == 6 and all(start <= t < end and t % 4 == 0 for t in targets),
                f'Invalid dispatch in {name}')
        tables.append(targets)

    def put(address, value, width=1):
        for cpu in ref, linked:
            cpu.put(address, value, width)

    def run(name, *args, want, writes=None):
        original = ref.run(name, *args)
        compiled = linked.run(name, *args)
        require(original == compiled, f'{name}{args} differs from disc')
        require(compiled == (want & MASK, (), writes or {}),
                f'{name}{args} got {compiled}, expected {want} with writes {writes}')
        counts[name] += 1

    def clamp(value):
        return max(0, min(value, 40))

    for value in (-2147483648, *range(-256, 257), 2147483647):
        run('clamp_stat', value, want=clamp(value))

    # The two stat arrays are distinct. Sweep each signed byte in every column.
    for index, raw in product(range(6), range(256)):
        slot = raw % 24
        unit = PARTY + 124*slot
        signed = (raw ^ 128) - 128
        put(unit+54+index, raw)
        put(unit+48+index, raw ^ 255)
        run('effective_stat', slot, index, 0x13579bdf, want=signed & 65535)
        dest = unit+48+index
        put(dest, raw)
        run('normalize_base_stat', slot, index, 123, -1,
            want=clamp(signed), writes={dest: clamp(signed)})
        for delta in (-128, -1, 0, 1, 40, 128):
            put(dest, raw)
            value = clamp(signed+delta)
            run('change_base_stat', slot, index, delta, -1, want=value, writes={dest: value})
        require(linked.get(unit+54+index, 1) == raw, 'Effective stat changed')

    # Extra inputs express register state at entry. Invalid selectors do not
    # write to the unit, even when a zero delta would normally clamp the byte.
    for index, incoming in product((-2147483648, -1, 6, 7, 255, 65536, 2147483647),
                                   (-1, 0, 41, 0x89abcdef)):
        run('effective_stat', 3, index, incoming, want=incoming)
        run('change_base_stat', 3, index, 17, incoming, want=incoming)
        run('normalize_base_stat', 3, index, -55, incoming, want=incoming)

    # Scale current HP with truncation toward zero. hp_delta stores a halfword
    # before checking for negative HP and the 999 limit for slots below 16.
    for slot, hp, percent in product(range(24), (-1, 0, 1, 3, 99, 100, 101, 500, 999, 1000, 3000, 32767),
                                     (-200, -100, -99, -75, -1, 0, 1, 33, 75, 100, 200)):
        address = PARTY+124*slot+22
        put(address, hp, 2)
        put(address+2, 700, 2)
        scaled = hp * percent
        delta = (abs(scaled) // 100) * (-1 if scaled < 0 else 1)
        total = (((hp+delta) & 65535) ^ 32768) - 32768
        want = max(0, min(total, 999 if slot < 16 else 32767))
        run('hp_percent', slot, percent, want=want, writes={address: want & 255, address+1: want >> 8})

    require(set(counts) == {n for group in HELPERS_335.values() for n in group}, 'Missing helpers')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')
    return tables


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    en, jp = [check(root, version, directory) for version in ('en-v1.1', 'jp')]
    require(en == jp, 'Stat dispatch targets differ between discs')
    print('PASS 12 shared dispatch entries in the two new tables')
