"""Compare formation changes, defeat and the full roster count on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, PARTY, STACK, Machine
from build_matching import HELPERS_345, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from verify import DEFAULT, load


class PartyMachine(Machine):
    trace = None

    def external(self, pc, registers):
        raise ValueError(f'Unexpected external call to {pc:08X}')

    def put(self, address, value, n=4):
        super().put(address, value, n)
        if self.trace is not None and not STACK-1024 <= address < STACK:
            self.trace.append((address, n, self.get(address, n)))

    def execute(self, name, args):
        self.trace = []
        result = self.run(name, *args), self.trace
        self.trace = None
        return result


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = [PartyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    counts = Counter()

    def install(cpu, name, start, body):
        cpu.entries[name] = start
        for i, (word,) in enumerate(iter_unpack('<I', body)):
            cpu.code[start+4*i] = word

    for unit, names in [
        ('combat', (*HELPERS_345['combat'], 'mark_in_formation', 'clear_formation_mark',
                    'remove_from_formation', 'deactivate', 'slot_alignment',
                    'write_position', 'mask_status')),
        ('decisions', ('adjust_alignment', 'alignment_band')),
        ('encounters', ('flag',)),
        ('inventory', ('present',)),
        ('growth', ('status', 'set_status', 'defeat', 'set_hp', 'set_mp', 'remember', 'record_id')),
    ]:
        objects = {}
        for name in names:
            start, end, region = units[unit][2][name]
            require(region in (None, 0), name)
            group = 'Main' if region is None else 'OV0'
            path = directory / 'objects/base/sample' / group / (unit + '.o')
            if path not in objects:
                objects[path] = functions(path)
            body = objects[path][name]
            disc = ref.m[start-BASE:end-BASE]
            require(len(disc) == end-start and body == disc, name)
            install(ref, name, start, disc)
            install(linked, name, start, body)

    def put(address, value, n=2):
        for cpu in ref, linked:
            cpu.put(address, value, n)

    def run(name, *args, writes=(), want=None):
        result = ref.execute(name, args)
        require(result == linked.execute(name, args), f'Execution mismatch in {name}{args}')
        (value, events, changes), trace = result
        expected = [(addr, 2, v & 0xffff) for addr, v in writes]
        require(not events and trace == expected, f'{name}{args} writes {trace} expected {expected}')
        if want is not None:
            require(value == want, f'{name} returned {value}, expected {want}')
        counts[name] += 1

    def unit_at(slot):
        return PARTY + 124*slot

    def align_setup(values, locked, delta):
        put(PARTY+0xe08+251//8, 0xf7 | (locked << 3), 1)
        writes = []
        for i, value in enumerate(values):
            address = unit_at(i)+98
            put(address, value)
            if not locked and delta:
                writes.append((address, max(0, min(65535, value+delta))))
        return writes

    positions = PARTY+0xbf0
    pairs = [(0, 65535), (24, 65511), (25, 65510), (0x7000, 0x8fff), (65435, 65436)]
    for slot, value, locked, pair in product((4, 9, 15), (0, 1, 2, 3, 0x100, 0xffff),
                                              (0, 1), pairs):
        put(unit_at(slot)+98, value)
        delta = {0: -25, 2: 25}.get(value, 0)
        run('formation_alignment', slot, writes=align_setup(pair, locked, delta))
        for position in range(6):
            put(unit_at(slot)+12, 0x8001)
            put(positions+2*position, -1 if position % 2 else 3)
            writes = align_setup(pair, locked, delta)
            writes += [(unit_at(slot)+12, 0xc000), (positions+2*position, slot)]
            run('place_in_formation', slot, position, writes=writes)

    def removal(slot, index):
        # Index 6 is a miss. Index 7 places the same slot at two positions.
        occupied = (1, 5) if index == 7 else (index,)
        for i in range(6):
            put(positions+2*i, slot if i in occupied else -1)
        put(unit_at(slot)+12, 0xc057)
        if index == 6:
            return []
        return [(positions+2*occupied[0], -1), (unit_at(slot)+12, 0x8057)]

    states = (0, 1, 0xfff, 0x1000, 0x4000, 0x8100, 0xf000, 0xffff)
    for slot, index, state in product(range(4, 16), range(8), states):
        p = unit_at(slot)
        put(p+14, state)
        run('fall', slot, writes=removal(slot, index) + [(p+14, state & 0xf000)])
        for locked, pair in product((0, 1), pairs):
            put(p+14, state)
            writes = removal(slot, index) + [(p+12, 0)]
            writes += align_setup(pair, locked, 100 if state else 25)
            run('dismiss_slot', slot, writes=writes + [(p+14, 0)])

    # Use the actual growth caller and inspect both writes to status on demon defeat.
    message = ref.get(units['growth'][1]['message'])
    require(message == 0x8010d610, 'Message pointer')
    for slot, index, state in product(range(16), (0, 5, 6, 7), states):
        p = unit_at(slot)
        extra = removal(slot, index)
        put(p+14, state)
        put(p+16, 185+slot)
        put(p+22, 999)
        put(p+26, 200)
        status = (state & 0x8100) | 0x4000
        writes = [(p+14, status), (p+22, 0), (p+26, 0), (message+20, 185+slot)]
        if slot >= 4:
            writes += extra + [(p+14, status & 0xf000)]
        run('defeat', slot, writes=writes)

    # Slots outside the demon roster are occupied. Test both capacity extremes.
    for slot in range(24):
        put(unit_at(slot)+12, 0xffff)
    for flags in (0, 0xe0):
        put(PARTY+0xe08+237//8, flags, 1)
        for mask in range(1 << 12):
            for i in range(12):
                occupied = (1, 0x4000, 0x8000, 0xc000)[i % 4]
                put(unit_at(4+i)+12, occupied if mask & (1 << i) else 0)
            run('roster_count', want=mask.bit_count())

    require(set(counts) == set(HELPERS_345['combat']) | {'defeat'}, 'Missing coverage')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(root, version, directory)
