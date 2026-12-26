"""Compare linked heap initialization, release and merging with both discs."""
from collections import Counter
from itertools import permutations, product
from pathlib import Path
from struct import iter_unpack, pack, pack_into
import sys

from additional_units import CHECKPOINT_626
from battle_cpu import BASE, GP
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_505 import MESSAGE_PTR, WORK_PTR
from test_checkpoint_586 import Code
from test_checkpoint_620 import HEAP, CHUNK

WORLD_PTR = 0x800b723c
SENTINEL = -999 & 0xffffffff
SUPPORT = {
    'heap': ['allocate_data', 'split_block'],
    'battle_setup': ['init_battle_work'],
    'group_mode': ['read_group_mode'],
    'battle_round': ['release_battle_work'],
    'world_map': ['release_world'],
}


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [PartyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_626.items()}
    selected.update(SUPPORT)
    # Only the byte clear in battle setup uses original code on both sides.
    for cpu in pair:
        cpu.entries['clear_bytes'] = 0x8009c6bc
        for pc in range(0x8009c6bc, 0x8009c6ec, 4):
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

    def word(a, value):
        put(a, value, 4)

    word(GP+260, HEAP)
    # Both headers have guards. The sentinel size is left alone. Capacity
    # is stored verbatim even when it is not a multiple of eight.
    for fill, offset, size in product((0x00, 0x55, 0xff), range(0, 64, 8),
                                      (0, 1, 7, 8, 47, 48, 49, 288, 512, 0x7fffffff)):
        first = CHUNK+offset
        guard = bytes([fill])*8
        seed(HEAP-8, guard*4)
        seed(first-8, guard*4)
        calls, _, writes = run('heap_init', first, size)
        require(calls == ['heap_init'], 'Initialization calls')
        require(block(HEAP-8, 32) == guard+pack('<3I', first, first, SENTINEL)+guard[:4]+guard,
                'Sentinel initialization')
        require(block(first-8, 32) == guard+pack('<4I', HEAP, HEAP, 0, size)+guard,
                'First header')
        require(len(writes) == 7, 'Initialization store count')

    # Model four blocks. Each eligible merge absorbs exactly one neighbor.
    # Compare the complete region, including payloads and retired headers.
    start = HEAP-8
    sizes = (8, 32, 16, 64)
    positions = [CHUNK+16*i+sum(sizes[:i]) for i in range(4)]
    end = positions[-1]+16+sizes[-1]+8

    def prepare(markers):
        buf = bytearray(b'\xa5'*(end-start))
        ring = [HEAP]+positions
        for i, pos in enumerate(ring):
            used, size = (SENTINEL, 0x55555555) if not i else (markers[i-1], sizes[i-1])
            pack_into('<4I', buf, pos-start, ring[i-1], ring[(i+1) % len(ring)], used, size)
        seed(start, buf)
        return buf

    for ptr in (0, HEAP+16):
        before = prepare([1]*4)
        calls, _, writes = run('release', ptr)
        require(calls == ['release'] and not writes and block(start, len(before)) == before,
                'Null or sentinel release')

    for markers in product((0, 1, 2, 0xffffffff), repeat=4):
        for i, name in product(range(4), ('merge', 'release')):
            expected = prepare(markers)
            pos = positions[i]
            freeing = name == 'release'
            calls, _, writes = run(name, pos+16 if freeing else pos)
            changes = []
            after = [name]
            if freeing and markers[i] == 1:
                changes.append((pos+8, 4, 0))
                after.extend(['merge', 'merge'])
            if markers[i] == int(freeing):
                limit = i+1
                if limit < 4 and markers[limit] == 0:
                    limit += 1
                    successor = positions[limit] if limit < 4 else HEAP
                    changes.extend([(pos+12, 4, sizes[i]+16+sizes[i+1]),
                                    (successor, 4, pos), (pos+4, 4, successor)])
                if freeing and i and markers[i-1] == 0:
                    left = positions[i-1]
                    successor = positions[limit] if limit < 4 else HEAP
                    capacity = sum(sizes[i-1:limit])+16*(limit-i)
                    changes.extend([(left+12, 4, capacity), (successor, 4, left),
                                    (left+4, 4, successor)])
            require(calls == after, f'{name} call order {markers} {i}')
            require(writes == changes, f'{name} stores {markers} {i}')
            for address, _, value in changes:
                pack_into('<I', expected, address-start, value)
            require(block(start, len(expected)) == expected, f'{name} memory')

    def check_ring(records):
        nodes = [HEAP]
        cursor = CHUNK
        for used, size in records:
            nodes.append(cursor)
            cursor += 16+size
        require(cursor == CHUNK+528, 'Heap extent')
        for i, (used, size) in enumerate([(SENTINEL, 0)]+records):
            require(block(nodes[i], 16) == pack('<4I', nodes[i-1], nodes[(i+1) % len(nodes)],
                                                used, size), 'Circular links or capacity')
        return nodes[1:]

    def fresh():
        seed(HEAP, bytes(16))
        seed(CHUNK, b'\xa5'*528)
        run('heap_init', CHUNK, 512)
        return check_ring([(0, 512)])

    # Free five allocations in every order, checking all live data after
    # each release. A second release must not touch the remaining blocks.
    for order in permutations(range(5)):
        fresh()
        records = [(0, 512)]
        live = {}
        for i, size in enumerate((8, 24, 64, 144, 80)):
            address = check_ring(records)[-1]+16
            calls, result, _ = run('allocate_data', size-1)
            require(result == address and 'split_block' in calls, 'Allocation or split')
            records[-1:] = [(1, size), (0, records[-1][1]-size-16)]
            live[i] = (address, bytes([i+1])*size)
            seed(*live[i])
        for i in order:
            p, _ = live.pop(i)
            ix = check_ring(records).index(p-16)
            calls, _, _ = run('release', p)
            require(calls == ['release', 'merge', 'merge'], 'Release order')
            records[ix] = (0, records[ix][1])
            merged = []
            for used, capacity in records:
                if not used and merged and not merged[-1][0]:
                    merged[-1] = (0, merged[-1][1]+16+capacity)
                else:
                    merged.append((used, capacity))
            records = merged
            check_ring(records)
            calls, _, writes = run('release', p)
            require(calls == ['release'] and not writes, 'Repeated release')
            for address, content in live.values():
                require(block(address, len(content)) == content, 'Live payload changed')
        check_ring([(0, 512)])
        calls, result, _ = run('allocate_data', 512)
        require(result == CHUNK+16 and calls == ['allocate_data'], 'Full reuse')
        check_ring([(1, 512)])

    # Allocate battle work and a separate world buffer. Exercise both real
    # cleanup callers twice, with both allocation orders and both free orders.
    message = ref.get(MESSAGE_PTR)
    for mode, world_first, free_world_first in product((-1, 0, 1, 32767), (0, 1), (0, 1)):
        fresh()
        put(message+40, mode)
        word(WORK_PTR, 0)
        word(WORLD_PTR, 0)
        for world in (world_first, 1-world_first):
            if world:
                _, data_ptr, _ = run('allocate_data', 96)
                word(WORLD_PTR, data_ptr)
            else:
                run('init_battle_work')
        a, b = (96, 288) if world_first else (288, 96)
        nodes = check_ring([(1, a), (1, b), (0, 96)])
        expect(WORK_PTR, nodes[world_first]+16, 4)
        expect(WORLD_PTR, nodes[1-world_first]+16, 4)
        expect(ref.get(WORK_PTR)+6, mode)
        for world in (free_world_first, 1-free_world_first):
            fn, ptr = ('release_world', WORLD_PTR) if world else ('release_battle_work', WORK_PTR)
            calls, _, _ = run(fn)
            require(calls == [fn, 'release', 'merge', 'merge'], 'Cleanup order')
            expect(ptr, 0, 4)
            calls, _, writes = run(fn)
            require(calls == [fn] and writes == [(ptr, 4, 0)], 'Cleared owner')
            if world == free_world_first:
                check_ring([(0, a), (1, b), (0, 96)] if world == world_first else
                           [(1, a), (0, b+112)])
        check_ring([(0, 512)])

    expect(GP+260, HEAP, 4)
    expected = {n for _, ranges in CHECKPOINT_626.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
