"""Exercise archive copies with the matched heap and check both request slots."""
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack, pack_into
import sys

from additional_units import CHECKPOINT_623, CHECKPOINT_655
from battle_cpu import BASE
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_640 import PadMachine

SLOTS, HEAP_PTR = 0x800B9830, 0x800B6D60
SOURCE, HEAD, BLOCK = 0x80160000, 0x80190000, 0x80190100
COPY, RESET = 'copy_archive_block', 'reset_archive_slots'
MATCH, SET = 'archive_slot_matches', 'set_archive_slot'


def machines(root, version, directory):
    exe, data = load(root, version)
    pair = [PadMachine(exe, data, None, [], []) for _ in range(2)]
    for unit, manifest in [('archive_slots', CHECKPOINT_655), ('heap', CHECKPOINT_623)]:
        built = functions(directory / f'objects/base/sample/Main/{unit}.o')
        ranges = manifest[unit][1]
        require(set(built) == set(ranges), unit)
        for name, (start, end, region) in ranges.items():
            original = exe[2048+start-0x80010000:2048+end-0x80010000]
            require(region is None and original == built[name], name)
            for cpu, code in zip(pair, (original, built[name])):
                cpu.entries[name] = start
                for i, (op,) in enumerate(iter_unpack('<I', code)):
                    cpu.code[start+4*i] = op
    for cpu in pair:
        # Use the disc byte loops including their null-destination checks.
        for name, start, end in [('copy_bytes', 0x8009C72C, 0x8009C760),
                                 ('fill', 0x8009C7DC, 0x8009C80C)]:
            cpu.entries[name] = start
            for pc in range(start, end, 4):
                cpu.code[pc] = cpu.get(pc)
        cpu.code = Code(cpu.code)
        cpu.code.symbols = {a: n for n, a in cpu.entries.items()}
    return pair


def run(pair, name, *args):
    results = []
    for cpu in pair:
        cpu.trace, cpu.code.calls = [], []
        results.append((cpu.run(name, *args), cpu.trace, cpu.code.calls))
    require(results[0] == results[1], f'Execution mismatch {name} {args}')
    (value, _, _), trace, calls = results[0]
    return value, trace, calls


def copies(pair):
    count = 0
    for entries, length, mode, tail in product(
            (0, 1, 3, 16), (0, 1, 7, 8, 9, 15, 16, 47, 48, 129),
            (0, 1, 2, -1), (0, 48, 56, -8, None)):
        header = pack('<I', entries) + bytes(range(4*entries)) + pack('<I', length)
        payload = bytes((i*23+85) & 255 for i in range(length))
        source = header + payload
        want = source if mode == 1 else payload
        aligned = (len(want)+7) & ~7
        busy = tail is None
        capacity = max(0, aligned + (tail or 0))
        success = not busy and capacity >= aligned
        split = success and capacity-aligned > 48
        head = pack('<4I', BLOCK, BLOCK, 1, 0)
        chunk = pack('<4I', HEAD, HEAD, busy, capacity) + bytes([0xcc])*(capacity+8)
        for cpu in pair:
            for address, data in [(SOURCE, source), (HEAP_PTR, pack('<I', HEAD)),
                                  (HEAD, head), (BLOCK, chunk)]:
                cpu.m[address-BASE:address-BASE+len(data)] = data
        value, trace, calls = run(pair, COPY, SOURCE, mode)
        path = [COPY, 'allocate_data'] + (['split_block'] if split else []) + ['copy_bytes']
        require(calls == path and value == (BLOCK+16 if success else 0), 'Heap path')
        expected = bytearray(chunk)
        if success:
            pack_into('<I', expected, 8, 1)
            expected[16:16+len(want)] = want
            if split:
                rest = BLOCK+16+aligned
                head = pack('<4I', rest, BLOCK, 1, 0)
                pack_into('<4I', expected, 0, HEAD, rest, 1, aligned)
                pack_into('<4I', expected, 16+aligned, BLOCK, HEAD, 0, capacity-aligned-16)
        writes = [(a, x) for a, n, x in trace if n == 1]
        require(writes == (list(enumerate(want, BLOCK+16)) if success else []), 'Copy bytes')
        for a, n, _ in trace:
            require(success and (a == HEAD or BLOCK <= a < BLOCK+16+capacity),
                    f'Unexpected write at {a:08x}')
        for address, data in [(HEAD, head), (BLOCK, expected), (SOURCE, source)]:
            require(pair[0].m[address-BASE:address-BASE+len(data)] == data,
                    f'Copy or heap mismatch {entries} {length} {mode} {tail}')
        count += 1
    return count


def slots(pair):
    count = 0
    window = slice(SLOTS-BASE-4, SLOTS-BASE+20)
    for seed in range(256):
        guard = pack('<I', seed * 0x01010101)
        for cpu in pair:
            cpu.m[window] = guard * 6
        _, trace, calls = run(pair, RESET)
        require(calls == [RESET, 'fill'] and trace == [(SLOTS+i, 1, 255) for i in range(16)],
                'Slot reset')
        count += 1
        state = [0xffffffff] * 4
        for step, value in enumerate((seed, seed << 24, 0x80000000, 0xffffffff)):
            index = (step + seed) % 2
            addr = SLOTS+8*index
            old = state[2*index]
            for query in (old, old ^ 0x80000000):
                got, trace, calls = run(pair, MATCH, query, index)
                require(calls == [MATCH] and not trace and got == int(query == old),
                        'Slot comparison')
            _, trace, calls = run(pair, SET, value, index)
            require(calls == [SET] and trace == [(addr, 4, value), (addr+4, 4, old)],
                    'Slot write order')
            state[2*index:2*index+2] = [value, old]
            require(pair[0].m[window] == guard + pack('<4I', *state) + guard, 'Slot state')
            count += 3
    return count


def check(root, version, directory):
    pair = machines(root, version, directory)
    count = copies(pair) + slots(pair)
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count:,} paired calls, 4 archive entries')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
