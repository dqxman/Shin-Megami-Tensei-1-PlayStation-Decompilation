"""Compare Main party effects, field state and MAG operations on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, MASK, PARTY, signed
from build_matching import HELPERS_355, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from verify import DEFAULT, load


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = [PartyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    counts = Counter()
    for unit, helpers in [('encounters', ('party_effects', 'suppressed', 'contains_lower', 'level_byte')),
                          ('combat', ('add_mag',)), ('decisions', ('has_mag',)), ('growth', ('level',))]:
        objects = functions(directory / 'objects/base/sample/Main' / (unit + '.o'))
        for name in (*HELPERS_355.get(unit, {}), *helpers):
            start, end, region = units[unit][2][name]
            body = objects[name]
            disc = ref.m[start-BASE:end-BASE]
            require(region is None and len(body) == end-start and body == disc, name)
            for cpu, code in ((ref, disc), (linked, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', code)):
                    cpu.code[start+4*i] = word

    def put(address, value, width=2):
        for cpu in ref, linked:
            cpu.put(address, value, width)

    def run(name, *args, writes=(), want=None):
        result = ref.execute(name, args)
        if result != linked.execute(name, args):
            raise ValueError(f'{name}{args} differed between disc and compiled code')
        (value, events, dirty), trace = result
        if events or trace != list(writes):
            raise ValueError(f'{name}{args} writes {trace}, expected {writes}')
        changed = {}
        for address, width, raw in writes:
            for i in range(width):
                changed[address+i] = raw >> (8*i) & 255
        if dirty != changed:
            raise ValueError(f'{name}{args} touched unexpected bytes')
        if want is not None and value != (want & MASK):
            raise ValueError(f'{name}{args} returned {value}, expected {want}')
        counts[name] += 1

    effects = PARTY + 0x128c
    field = PARTY + 0x1294
    mag = PARTY + 0xba4

    # Derive the level cutoff independently from the sixteen encounter entries.
    symbols = units['encounters'][1]
    row = symbols['enemies']
    records = ref.get(symbols['records'])
    require(records == BASE+0xa5edc and row == BASE+0xa91d4, 'Encounter table addresses')
    lowest = min(ref.get(records+26*ref.get(row+i, 1)+6, 1) for i in range(16))
    require(lowest == 1, 'First encounter row changed')
    wide = (-65537, -1, 0, 1, 5, 0x10, 0x7f, 0x80, 0x100, 0x8000, 0xff7f,
            0xffef, 0xffff, 0x10000, 0x80000000, 0x12345678)

    def field_pair(value):
        put(field, ~value)
        run('set_party_field_1294', value, writes=[(field, 2, value & 0xffff)])
        run('party_field_1294', want=value & 0xffff)

    for value in wide:
        field_pair(value)
    for state, mask in product((0, 0x80, 0x5555, 0xaaaa, 0xff7f, 0xffff), wide):
        for name, expected in [('mask_party_effects', state & mask),
                               ('add_party_effects', (state | mask) & 0xffff)]:
            put(effects, state)
            run(name, mask, writes=[(effects, 2, expected)])
            run('party_effects', want=expected)
            for level in (0, lowest, lowest+1, 255):
                put(PARTY+30, level, 1)
                run('suppressed', 42, want=bool(expected & 0x80 and level > lowest))

    # Check the unmodified word before arithmetic. add_mag stores the wrapped
    # sum first, then writes a second time only when the signed result clamps.
    amounts = (-2147483648, -100000, -1, 0, 1, 65535, 65536, 99998, 99999,
               100000, 100001, 2147483647)
    for initial, delta in product(amounts, repeat=2):
        put(mag, initial, 4)
        run('mag_balance', want=initial)
        run('has_mag', delta, want=initial >= delta)
        raw = (initial + delta) & MASK
        balance = min(99999, max(0, signed(raw)))
        writes = [(mag, 4, raw)]
        if raw != balance:
            writes.append((mag, 4, balance))
        run('add_mag', delta, writes=writes, want=balance)
        run('mag_balance', want=balance)
        for cost in (balance-1, balance, balance+1):
            run('has_mag', cost, want=cost <= balance)

    for value in range(1 << 16):
        put(effects, 0xffff)
        run('mask_party_effects', value, writes=[(effects, 2, value)])
        put(effects, 0)
        run('add_party_effects', value, writes=[(effects, 2, value)])
        field_pair(value)

    require(counts == {'mask_party_effects': 65632, 'add_party_effects': 65632,
                       'set_party_field_1294': 65552, 'party_field_1294': 65552,
                       'party_effects': 192, 'suppressed': 768, 'mag_balance': 288,
                       'add_mag': 144, 'has_mag': 576}, 'Coverage')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(root, version, directory)
