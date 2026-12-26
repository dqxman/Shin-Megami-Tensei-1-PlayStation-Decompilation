"""Compare pool setup, deferred removal and reuse against both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack, pack_into
import sys

from additional_units import CHECKPOINT_630
from battle_cpu import BASE, GP
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_620 import HEAP, CHUNK, READ, WRITE, AVAILABLE
from test_checkpoint_628 import DisplayMachine, slot, POOL, END, CLEANUP, NORMAL

ENDPOINTS, ROOT, RANGES = 0x800b73b4, 0x800b73c0, 0x800b9710
SUPPORT = {
    'heap_release': ['heap_init', 'release', 'merge'],
    'heap': ['allocate_data', 'split_block'],
    'display_dispatch': ['remove_display', 'dispatch_display'],
    'display_allocator': ['allocate_display'],
    'object_reset': ['reset_object'],
}
# Only the byte clear helper uses disc code on both sides.
HELPERS = {'clear_bytes': (0x8009c6bc, 0x8009c6ec)}


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [DisplayMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_630.items()}
    selected.update(SUPPORT)
    for cpu in pair:
        for name, (start, end) in HELPERS.items():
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
        cpu.step_limit = 100000  # Up to 126 payloads released by one sweep.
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

    # Overwrite a dirty pool. Even a failed head allocation installs both sentinels.
    for update, size in product((NORMAL, 0), (16, -1, 0, 1, 1999, 2048, 2049)):
        run('heap_init', CHUNK, 2048)
        seed(POOL-4, b'\xa5' * (4+128*64+128*4+40))
        seed(ENDPOINTS-4, b'\xcc' * 24)
        calls, _, _ = run('pool_init', update, size)
        require(calls.count('reset_object') == calls.count('clear_bytes') == 128,
                'Slot reset count')
        require(calls.count('allocate_data') == 1, 'Head allocation count')
        records = bytearray(128*64)
        for i in range(128):
            pack_into('<H', records, i*64+44, 1)
        pack_into('<I', records, 0, update)
        pack_into('<I', records, 20, slot(1))
        payload = CHUNK+16 if 0 <= size <= 2048 else 0
        pack_into('<I', records, 52, payload)
        pack_into('<I', records, 64, 0x80018bd0)
        pack_into('<III', records, 64+16, POOL, END, END)
        require(block(POOL, len(records)) == records, 'Initial records')
        require(block(AVAILABLE, 512) == pack('<128I', *map(slot, range(128))), 'Free queue')
        require(block(ENDPOINTS-4, 24) == pack('<IIIHHII', 0xcccccccc, POOL, slot(1),
                                             2, 0, ENDPOINTS, 0xcccccccc), 'List globals')
        require(block(RANGES, 40) == b'\xa5'*32 + bytes(4) + b'\xa5'*4, 'Range count')
        expect(POOL-4, 0xa5a5a5a5, 4)
        expect(CHUNK+8, int(bool(payload)), 4)

    # Synthetic mixed slots include both ends of the scan and every write cursor.
    # Null payloads isolate the pool stores from heap bookkeeping.
    cases = list(product((0, 1, 2, 3, END), (0, 1, 2, 3, 0xffff)))
    for start in range(128):
        put(READ, 73)
        put(WRITE, start)
        seed(AVAILABLE, b'\xef'*512)
        # The queue immediately follows the pool. Make an extra iteration
        # observable even when no queue writes would otherwise touch it.
        if start == 0:
            word(slot(128)+40, 2)
            put(slot(128)+46, 2)
        cursor = start
        stores = []
        releases = 0
        for i in range(128):
            p = slot(i)
            state, marker = cases[(i+start) % len(cases)]
            word(p+40, state)
            put(p+46, marker)
            word(p+52, 0)
            if state == 2 and marker == 2:
                stores.append((p+46, 2, 1))
            if state == 2 and marker == 1:
                releases += 1
                stores.extend([(p+40, 4, 0), (p+46, 2, 0), (p+52, 4, 0),
                               (WRITE, 2, cursor+1), (AVAILABLE+4*cursor, 4, p)])
                cursor = (cursor+1) & 127
                stores.append((WRITE, 2, cursor))
        calls, _, writes = run('reclaim')
        require(writes == stores, 'Recycling stores')
        require(calls.count('release') == releases, 'Null payload releases')
        expect(WRITE, cursor)
        expect(READ, 73)

    # Every subset of four nodes removes itself during dispatch. The others
    # leave before dispatch. Check the exact sweep that releases each payload.
    for mask in range(16):
        run('heap_init', CHUNK, 2048)
        run('pool_init', 0, 16)
        for i in range(4):
            update = ref.entries['remove_display'] if mask & (1 << i) else 0
            _, node, _ = run('allocate_display', update, CLEANUP, POOL, 100+i, 0, 40)
            require(node == slot(i+2), 'Allocation order')
        for i in range(4):
            if not mask & (1 << i):
                run('remove_display', slot(i+2))
        run('dispatch_display')
        expect(POOL+20, slot(1), 4)
        expect(slot(1)+16, POOL, 4)
        for i in range(4):
            expect(slot(i+2)+46, 2 if mask & (1 << i) else 1)
        calls, _, _ = run('reclaim')
        expect(WRITE, 4-mask.bit_count())
        require(calls.count('release') == 4-mask.bit_count(), 'Early releases')
        for i in range(4):
            delayed = mask & (1 << i)
            expect(slot(i+2)+46, int(bool(delayed)))
            expect(slot(i+2)+52, CHUNK+48+56*i if delayed else 0, 4)
        calls, _, _ = run('reclaim')
        expect(WRITE, 4)
        require(calls.count('release') == mask.bit_count(), 'Delayed releases')
        for i in range(4):
            expect(slot(i+2)+52, 0, 4)
        order = sorted(range(4), key=lambda i: bool(mask & (1 << i)))
        for j, i in enumerate(order):
            expect(AVAILABLE+4*j, slot(i+2), 4)
        expect(CHUNK+32+12, 2016, 4)

    # Fill all 126 usable slots. Remove in reverse allocation order, then
    # verify physical scan order, queue wrap, payload reuse and coalescing.
    run('heap_init', CHUNK, 8192)
    run('pool_init', 0, 16)
    for cycle in range(3):
        for i in range(126):
            _, node, _ = run('allocate_display', 0, 0, POOL, 126-i, 0, 40)
            require(node == slot(i+2), 'Reused slot')
            expect(node+52, CHUNK+48+56*i, 4)
        expect(READ, (126*cycle) & 127)
        for full in (True, False):
            calls, node, writes = run('allocate_display', 0, 0, POOL, 1, 0, 40)
            require(not node and not writes and 'allocate_data' not in calls, 'Exhausted queue')
            if full:
                for i in reversed(range(126)):
                    run('remove_display', slot(i+2))
        expect(POOL+20, slot(1), 4)
        expect(slot(1)+16, POOL, 4)
        calls, _, _ = run('reclaim')
        require(calls.count('release') == 126, 'Full sweep')
        expect(WRITE, (126*(cycle+1)) & 127)
        for i in range(126):
            expect(AVAILABLE + 4*((126*cycle+i) & 127), slot(i+2), 4)
            expect(slot(i+2)+52, 0, 4)
        expect(CHUNK+32+12, 8192-32, 4)
        require(not run('reclaim')[2], 'Repeated sweep')

    expected = {n for _, ranges in CHECKPOINT_630.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
