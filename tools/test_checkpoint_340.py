"""Compare Main formation and roster helpers and OV0 recruitment on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, MASK, PARTY, WORK
from build_matching import HELPERS_340, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from test_combat import Combat
from verify import DEFAULT, load


def halfword(address, value):
    return {address: value & 255, address+1: (value >> 8) & 255}


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = [Combat(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    counts = Counter()
    # Unlike the older negotiation harness, run the real free_slot and its
    # dependencies. Only current_slot and copy_enemy are external in case 9.
    objects = {}
    for unit, names in [('combat', (*HELPERS_340['combat'], 'talk_result', 'add_battle_flags')),
                        ('encounters', ('flag',)), ('inventory', ('present',)),
                        ('growth', ('record_id',))]:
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
            for cpu, block in ((ref, disc), (linked, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    def put(address, value, width=2):
        for cpu in ref, linked:
            cpu.put(address, value, width)

    def run(name, *args, want=None, writes=None, events=(), **options):
        results = []
        for cpu in ref, linked:
            cpu.stream = iter(())
            cpu.opt = options
            results.append(cpu.run(name, *args))
        require(results[0] == results[1], f'Disc and compiled executions differ in {name}{args}')
        value, log, changes = results[1]
        if want is not None:
            require(value == want & MASK, f'{name}{args} got {value}, expected {want}')
        require(log == events and changes == (writes or {}),
                f'{name}{args} unexpected calls {log} or writes {changes}')
        counts[name] += 1

    def field(slot):
        return PARTY + 124*slot + 12

    # Mark replaces the halfword. Clearing only removes bit 14.
    for slot, old in product(range(24), (0, 1, 0x3fff, 0x4000, 0x8000, 0xc000, 0xffff)):
        addr = field(slot)
        put(addr+2, 0x5151)
        put(addr, old)
        run('mark_in_formation', slot, writes=halfword(addr, 0xc000))
        put(addr, old)
        run('clear_formation_mark', slot, writes=halfword(addr, old & ~0x4000))
        require(linked.get(addr+2, 2) == 0x5151, 'Changed status')

    # All six positions can independently be empty, unrelated or a match.
    # Only the first match is removed, even for duplicate entries.
    formation = PARTY+0xbf0
    for slot in (0, 4, 15):
        for entries in product((-1, 3, slot), repeat=6):
            for i, current in enumerate(entries):
                put(formation+2*i, current)
            put(field(slot), 0xc057)
            expected = {}
            if slot in entries:
                expected.update(halfword(formation+2*entries.index(slot), -1))
                expected.update(halfword(field(slot), 0x8057))
            run('remove_from_formation', slot, writes=expected)

    # Flags 237 through 239 share a byte. Each contributes two slots.
    # All slots outside the unlocked interval are vacant to catch overruns.
    for bits in range(8):
        capacity = 6 + 2*bits.bit_count()
        for low in (0, 31):
            put(PARTY+0xe08+237//8, (bits << 5) | low, 1)
            run('roster_capacity', want=capacity)
        for slot in range(24):
            put(field(slot), 0)
        for mask in range(1 << capacity):
            for i in range(capacity):
                occupied = (1, 0x4000, 0x8000, 0xc000)[i % 4]
                put(field(4+i), occupied if mask & (1 << i) else 0)
            first = next((4+i for i in range(capacity) if not mask & (1 << i)), -1)
            run('free_slot', want=first)

        # Check the recruitment branch with each possible vacancy and a full roster.
        for opening in (-1, *range(4, 4+capacity)):
            for i in range(4, 4+capacity):
                put(field(i), 0 if i == opening else 0x8000)
            source = 16 + bits
            ident = 185 + bits
            put(field(source)+4, ident)
            put(WORK+0xa2, 9)
            put(WORK, 0x21)
            put(WORK+4, 0)
            expected = halfword(WORK, 0x421) | halfword(WORK+4, -1)
            events = () if opening < 0 else ('current_slot', ('copy_enemy', opening, ident))
            run('talk_result', current_slot=source, events=events, writes=expected)

    require(counts['free_slot'] == 8000 and counts['talk_result'] == 80, 'Roster coverage')
    require(set(counts) == set(HELPERS_340['combat']) | {'talk_result'}, 'Missing helper')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(root, version, directory)
