"""Verify heap and reset routines directly and through battle and enemy creation."""
from collections import Counter
from itertools import permutations, product
from pathlib import Path
from struct import iter_unpack, pack, pack_into
import sys

from additional_units import CHECKPOINT_623
from battle_cpu import BASE, GP
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_505 import MESSAGE_PTR, WORK_PTR
from test_checkpoint_586 import Code, unit
from test_checkpoint_612 import handle
from test_checkpoint_614 import ROOT, ENABLE
from test_checkpoint_619 import TABLE, ORIGINAL
from test_checkpoint_620 import HEAP, CHUNK, HEAD, TAIL, AVAILABLE, READ, WRITE

SUPPORT = {
    'battle_setup': ['init_battle_work'],
    'group_mode': ['read_group_mode'],
    'display_allocator': ['allocate_display'],
    'enemy_display': ['create_enemy_display', 'update_enemy_display'],
    'sprite_images': ['init_sprite', 'image_index', 'image_info'],
    'sprite_packets': ['setup_sprite', 'draw_sprite'],
    'growth': ['status', 'hp', 'maximum_hp', 'record_id', 'special_enemy'],
    'inventory': ['present'],
}


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [PartyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_623.items()}
    selected.update(SUPPORT)
    # Supporting routines run from the current disc on both sides.
    helpers = dict(ORIGINAL, clear_bytes=(0x8009c6bc, 0x8009c6ec),
                   heap_init=(0x80019384, 0x800193c0),
                   release=(0x80019478, 0x800194c4),
                   merge=(0x80019520, 0x8001958c))
    for cpu in pair:
        for name, (start, end) in helpers.items():
            cpu.entries[name] = start
            for pc in range(start, end, 4):
                cpu.code[pc] = cpu.get(pc)
    objects, counts = {}, Counter()
    for u, names in selected.items():
        for name in names:
            start, end, overlay = units[u][2][name]
            require(overlay in (None, 0), name)
            region = 'Main' if overlay is None else 'OV0'
            path = directory / 'objects/base/sample' / region / (u + '.o')
            if path not in objects:
                objects[path] = functions(path)
            body = objects[path][name]
            disc = ref.m[start-BASE:end-BASE]
            require(body == disc and len(body) == end-start, name)
            for cpu, block in zip(pair, (disc, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    def put(a, value, size=2):
        for cpu in pair:
            cpu.put(a, value, size)

    def expect(a, value, size=2):
        got = ref.get(a, size)
        require(got == value & ((1 << (size*8))-1), f'{a:08x} got {got}, expected {value}')

    for cpu in pair:
        cpu.code = Code(cpu.code)
        cpu.code.symbols = {a: n for n, a in cpu.entries.items()}
    visited = set()

    def run(name, *args):
        for cpu in pair:
            cpu.code.calls = []
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Execution mismatch {name}{args}')
        calls = ref.code.calls
        require(calls == linked.code.calls, 'Call order')
        visited.update(calls)
        counts[name] += 1
        return calls, first[0][0], first[1]

    def block(address, size):
        return ref.m[address-BASE:address-BASE+size]

    def seed(address, data):
        for cpu in pair:
            cpu.m[address-BASE:address-BASE+len(data)] = data

    def compare_bytes(p, expected, label):
        actual = block(p, len(expected))
        for off, (got, want) in enumerate(zip(actual, expected)):
            require(got == want, f'{label} byte {off} got {got}, expected {want}')

    def word(a, value):
        put(a, value, 4)

    # Validate every store in the reset, including the final byte-clear helper.
    for i in range(256):
        p = handle(i % 8)
        initial = bytearray((i+13*j) & 255 for j in range(80))
        seed(p-8, initial)
        calls, _, writes = run('reset_object', p)
        require(calls == ['reset_object', 'clear_bytes'], 'Reset call order')
        expected = initial.copy()
        expected[8:72] = bytes(64)
        expected[8+44] = 1
        compare_bytes(p-8, expected, 'Reset')
        stores = [(p+k, 4, 0) for k in range(0, 44, 4)]
        stores += [(p+44, 2, 1), (p+46, 2, 0), (p+52, 4, 0), (p+48, 4, 0)]
        stores += [(p+k, 1, 0) for k in range(56, 64)]
        require(writes == stores, 'Reset stores')

    # Reconstruct each expected circular list from the physical block sizes.
    # No interpreter output is used to select the first fit or locate a header.
    def layout(records):
        positions = [HEAP]
        end = CHUNK
        for used, size in records:
            positions.append(end)
            end += 16+size
        headers = {p: pack('<4I', positions[i-1], positions[(i+1) % len(positions)], used, size)
                   for i, (p, (used, size)) in enumerate(zip(positions, [(-999 & 0xffffffff, 0)]+records))}
        return positions[1:], headers, end

    def prepare(records):
        positions, headers, end = layout(records)
        word(GP+260, HEAP)
        seed(HEAP-8, b'\xa5'*(end-HEAP+16))
        for address, header in headers.items():
            seed(address, header)
        return positions

    def verify(records, label, payloads=()):
        _, headers, end = layout(records)
        start = HEAP-8
        expected = bytearray(b'\xa5'*(end-start+8))
        for address, data in [*headers.items(), *payloads]:
            expected[address-start:address-start+len(data)] = data
        require(block(start, len(expected)) == expected, label+' headers, payload or guards')
        expect(GP+260, HEAP, 4)

    # Split at the front, middle and end. A split preserves the first block's
    # allocation marker and creates a free remainder with a 16-byte header.
    for index, used, amount, slack in product(range(3), (0, 1), range(0, 129, 8), (48, 56, 128)):
        records = [(1, 24), (0, 80), (1, 32)]
        records[index] = used, amount+slack
        pos = prepare(records)[index]
        calls, _, writes = run('split_block', pos, amount)
        require(calls == ['split_block'], 'Split call order')
        records[index:index+1] = [(used, amount), (0, slack-16)]
        verify(records, 'Split')
        require(len(writes) == 7, 'Split store count')

    def allocate(records, size):
        positions, _, _ = layout(records)
        aligned = (size+7)//8*8
        fit = next((i for i, (used, capacity) in enumerate(records)
                    if size >= 0 and used != 1 and capacity >= aligned), None)
        calls, result, writes = run('allocate_data', size)
        require(result == (0 if fit is None else positions[fit]+16), 'First fit')
        if fit is None:
            require(not writes and calls == ['allocate_data'], 'Failed allocation wrote memory')
        else:
            capacity = records[fit][1]
            split = capacity-aligned > 48
            require(calls == ['allocate_data']+['split_block']*split, 'Split threshold')
            if split:
                records[fit:fit+1] = [(1, aligned), (0, capacity-aligned-16)]
            else:
                records[fit] = (1, capacity)
            require(writes[-1] == (result-8, 4, 1), 'Allocation marker')
        verify(records, 'Allocation')

    # Test all byte requests near alignment boundaries, exact fits, and the
    # distinct outcomes when 48 or 49 bytes remain after rounding.
    for capacity, size in product((*range(0, 161, 8), 49, 57, 113), range(-1, 170)):
        records = [(0, capacity)]
        prepare(records)
        allocate(records, size)
    for size in (-2147483648, -1, 0, 1, 128, 2147483640):
        prepare([])
        allocate([], size)

    # All occupancy patterns. Reuse the updated list for each subsequent call.
    for mask, sizes in product(range(32), ((8, 96, 48, 64, 152), (256, 32, 80, 128, 24))):
        records = [((mask >> i) & 1, capacity) for i, capacity in enumerate(sizes)]
        prepare(records)
        for size in (17, 32, 7, 48, 136, 0, -1, 289):
            allocate(records, size)
    for flag in (2, 0x80000000, 0xffffffff):
        records = [(flag, 96), (0, 64)]
        prepare(records)
        allocate(records, 64)

    # Start with the original heap initializer and free four allocations in
    # every order. Coalescing can leave old headers in unused payload space.
    def check_headers(records):
        for address, expected in layout(records)[1].items():
            require(block(address, 16) == expected, 'Heap lifecycle links or capacity')

    for order in permutations(range(4)):
        word(GP+260, HEAP)
        seed(HEAP, bytes(16))
        seed(CHUNK, b'\xa5'*528)
        run('heap_init', CHUNK, 512)
        records = [(0, 512)]
        check_headers(records)
        addresses = []
        for request, size in ((7, 8), (23, 24), (64, 64), (137, 144)):
            pos = layout(records)[0][-1]
            calls, result, _ = run('allocate_data', request)
            require(result == pos+16 and 'split_block' in calls, 'Lifecycle allocation')
            addresses.append(result)
            records[-1:] = [(1, size), (0, records[-1][1]-size-16)]
            check_headers(records)
        for index in order:
            address = addresses[index]
            at = layout(records)[0].index(address-16)
            run('release', address)
            records[at] = (0, records[at][1])
            merged = []
            for used, capacity in records:
                if not used and merged and not merged[-1][0]:
                    merged[-1] = (0, merged[-1][1]+16+capacity)
                else:
                    merged.append((used, capacity))
            records = merged
            check_headers(records)
        require(records == [(0, 512)], 'Recovered heap')
        calls, result, _ = run('allocate_data', 512)
        require(calls == ['allocate_data'] and result == CHUNK+16, 'Whole block reuse')
        check_headers([(1, 512)])

    # Initialize the real 288-byte battle record after skipping two unsuitable
    # blocks. Check all fields, untouched tail bytes and group-mode transfer.
    message = ref.get(MESSAGE_PTR)
    for mode, capacity in product((-32768, -1, 0, 1, 32767), (288, 296, 336, 344, 1024)):
        records = [(1, 320), (0, 280), (0, capacity)]
        work = prepare(records)[2]+16
        word(WORK_PTR, 0)
        put(message+40, mode)
        calls, _, _ = run('init_battle_work')
        expected = bytearray(288)
        pack_into('<h', expected, 6, mode)
        pack_into('<8h', expected, 86, *([-1]*8))
        pack_into('<4h', expected, 164, 8, 8, 8, 8)
        split = capacity > 336
        require(calls == ['init_battle_work', 'allocate_data']+['split_block']*split+
                ['clear_bytes', 'read_group_mode'], 'Battle initialization order')
        expect(WORK_PTR, work, 4)
        records[2:] = [(1, 288), (0, capacity-304)] if split else [(1, capacity)]
        verify(records, 'Battle', [(work, expected)])

    # Allocate a real enemy sprite using the same fragmented heap. A 132-byte
    # request needs 136 bytes. An exhausted heap must leave the object queued.
    word(0x800b73c0, ROOT)
    word(ROOT, HEAD)
    word(0x800b73e8, TABLE)
    put(unit(16)+16, 25)
    for i, capacity in product(range(8), (128, 136, 144, 184, 192, 512)):
        records = [(1, 152), (0, 128), (0, capacity), (1, 64)]
        payload = prepare(records)[2]+16
        node = handle(i)
        seed(node, b'\xcc'*64)
        word(AVAILABLE+4*127, node)
        put(READ, 127)
        put(WRITE, 0)
        put(ENABLE, 0)
        word(HEAD+20, TAIL)
        word(TAIL+16, HEAD)
        word(TAIL+24, 0xffffffff)
        calls, result, writes = run('create_enemy_display', i, 160, 16, 0, 14, 0x34000)
        if capacity < 136:
            require(not result and not writes and 'reset_object' not in calls, 'Failed creation')
            verify(records, 'Exhaustion')
            expect(READ, 127)
            continue
        split = capacity > 184
        require(calls[:5+split] == ['create_enemy_display', 'allocate_display', 'allocate_data']+
                ['split_block']*split+['reset_object', 'clear_bytes'], 'Enemy allocation order')
        require(result == node, 'Enemy object')
        expect(READ, 0)
        expect(node+44, 1)
        expect(node+52, payload, 4)
        expect(node+60, 1)
        expect(payload+124, 16+i)
        records[2:3] = [(1, 136), (0, capacity-152)] if split else [(1, capacity)]
        verify(records, 'Enemy', [(payload, block(payload, 132))])
        expect(node, ref.entries['update_enemy_display'], 4)
        put(unit(16+i)+12, 1)
        put(unit(16+i)+14, 0)
        put(unit(16+i)+22, 100)
        put(unit(16+i)+24, 100)
        calls, _, _ = run(ref.code.symbols[ref.get(node)], node)
        require('draw_sprite' in calls, 'Registered draw')
        expect(payload+64, 1)
        verify(records, 'Draw', [(payload, block(payload, 132))])

    expected = {n for _, ranges in CHECKPOINT_623.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
