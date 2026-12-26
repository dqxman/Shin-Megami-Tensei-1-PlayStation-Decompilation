"""Verify 350's resident halfword operations using each disc and linked MIPS."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, PARTY, MASK
from build_matching import HELPERS_350, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from verify import DEFAULT, load


def check(root, version, directory):
    exe, data = load(root, version)
    units = matching_units()
    ref, linked = [PartyMachine(exe, data, None, [], []) for _ in range(2)]
    counts = Counter()
    for unit, names in [('combat', HELPERS_350['combat']), ('growth', ('formation', 'status'))]:
        objects = functions(directory / 'objects/base/sample/Main' / (unit + '.o'))
        for name in names:
            start, end, region = units[unit][2][name]
            body = objects[name]
            disc = ref.m[start-BASE:end-BASE]
            require(region is None and len(body) == end-start and disc == body, name)
            for cpu, code in ((ref, disc), (linked, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', code)):
                    cpu.code[start+4*i] = word

    def put(address, value):
        for cpu in ref, linked:
            cpu.put(address, value, 2)

    def run(name, *args, write=None, want=None):
        result = ref.execute(name, args)
        if result != linked.execute(name, args):
            raise ValueError(f'{name}{args} differed between disc and compiled code')
        (value, events, dirty), trace = result
        if write is None:
            expected, changes = [], {}
        else:
            address, raw = write
            expected = [(address, 2, raw & 0xffff)]
            changes = {address: raw & 255, address+1: raw >> 8 & 255}
        if events or trace != expected or dirty != changes:
            raise ValueError(f'{name}{args} writes {trace}, expected {expected}')
        if want is not None and value != (want & MASK):
            raise ValueError(f'{name}{args} returned {value}, expected {want}')
        counts[name] += 1

    # Read back a signed formation entry, including the empty slot sentinel.
    wide = (-65537, -32768, -1, 0, 1, 2, 4, 15, 23, 0x7fff, 0x8000, 0xffff,
            0x10000, 0x12345678, 0x80000000, 0xffffffff)
    for position, value in product(range(6), wide):
        address = PARTY + 0xbf0 + 2*position
        put(address, ~value)
        run('write_position', position, value, write=(address, value))
        run('formation', position, want=((value & 0xffff) ^ 0x8000) - 0x8000)

    def alignment(slot, value):
        address = PARTY + 124*slot + 98
        put(address, ~value)
        run('set_slot_alignment', slot, value, write=(address, value))
        run('slot_alignment', slot, want=value & 0xffff)

    # Exercise high bits and signed arguments at every unit address.
    for slot, value in product(range(24), wide):
        alignment(slot, value)
        address = PARTY + 124*slot + 14
        for state in (0, 1, 0x5555, 0xaaaa, 0xc057, 0xffff):
            put(address, state)
            run('mask_status', slot, value, write=(address, state & value))
            run('status', slot, want=state & value)
            put(address, state)
            run('add_status_bits', slot, value, write=(address, state | value))
            run('status', slot, want=(state | value) & 0xffff)

    # All masks with a neutral starting field expose every bit of the mask.
    # Rotate slots through the full unit array while sweeping all raw alignments.
    for value in range(1 << 16):
        slot = value % 24
        address = PARTY + 124*slot + 14
        put(address, 0xffff)
        run('mask_status', slot, value, write=(address, value))
        put(address, 0)
        run('add_status_bits', slot, value, write=(address, value))
        alignment(slot, value)

    require(counts == {'write_position': 96, 'formation': 96, 'mask_status': 67840,
                       'add_status_bits': 67840, 'status': 4608,
                       'set_slot_alignment': 65920, 'slot_alignment': 65920}, 'Coverage')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(root, version, directory)
