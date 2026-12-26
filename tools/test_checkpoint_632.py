"""Compare priority-range scheduling, traversal and recycling on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack
import sys

from additional_units import CHECKPOINT_632
from battle_cpu import BASE, GP
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_620 import HEAP, CHUNK, READ, WRITE, AVAILABLE
from test_checkpoint_628 import DisplayMachine, slot, POOL, END, CLEANUP

ENDPOINTS, ROOT, RANGES = 0x800b73b4, 0x800b73c0, 0x800b9710
SUPPORT = {
    'display_pool': ['pool_init', 'reclaim'],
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
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_632.items()}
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

    def seed(address, data):
        for cpu in pair:
            cpu.m[address-BASE:address-BASE+len(data)] = data

    def word(a, value):
        put(a, value, 4)

    # The four resident callers use these three distinct unsigned intervals.
    common = (16, 0x0fffffff)
    upper = (0xe0000000, 0xefffffff)
    single = (0xfffffffc, 0xfffffffc)
    priorities = (1, 15, 16, 16, 17, 0x0fffffff, 0x10000000, 0x7fffffff,
                  0x80000000, 0xdfffffff, 0xe0000000, 0xefffffff, 0xf0000000,
                  0xfffffffb, 0xfffffffc, 0xfffffffc, 0xfffffffd, 0xfffffffe)
    head, tail = POOL, slot(1)
    # Physical order deliberately differs from priority order.
    nodes = [slot(2+(5*i) % len(priorities)) for i in range(len(priorities))]
    count = RANGES+32

    def check_ranges(stack, request=None, guarded=False):
        seed(POOL, bytes(64*(len(nodes)+2)))
        word(ROOT, ENDPOINTS)
        word(ENDPOINTS, head)
        word(ENDPOINTS+4, tail)
        word(tail+24, END)
        word(tail+20, END)
        chain = [head]+nodes+[tail]
        for prev, nxt in zip(chain, chain[1:]):
            word(prev+20, nxt)
            word(nxt+16, prev)
        states = {}
        for i, (p, priority) in enumerate(zip(nodes, priorities)):
            word(p+24, priority)
            word(p+4, CLEANUP)
            state, enabled, pending = i % 2, 1, 0
            if guarded:
                if i % 5 == 0:
                    enabled = 0
                elif i % 5 == 1:
                    pending = 1
                elif i % 5 == 2:
                    state = 2
            word(p+40, state)
            put(p+44, enabled)
            put(p+46, pending)
            states[p] = state, enabled, pending

        # Model stack writes, callback state and all link changes independently.
        seed(RANGES-4, b'\xa5'*44)
        word(count, len(stack))
        for i, bounds in enumerate(stack):
            seed(RANGES+8*i, pack('<II', *bounds))
        pending = list(stack)
        stores, events = [], []
        entries = ['process_ranges']
        if request is not None:
            entries.insert(0, 'schedule_range')
            dest = RANGES+8*len(stack)
            pending.append(request)
            stores.extend([(dest, 4, request[0]), (dest+4, 4, request[1]),
                           (count, 4, len(pending))])
        while pending:
            low, high = pending.pop()
            stores.append((count, 4, len(pending)))
            for p, priority in zip(nodes, priorities):
                if p not in chain or not low <= priority <= high:
                    continue
                entries.append('remove_display')
                state, enabled, marker = states[p]
                if marker or not enabled or state == 2:
                    continue
                i = chain.index(p)
                prev, nxt = chain[i-1], chain[i+1]
                events.append((CLEANUP, p, state, state+1, prev, nxt))
                stores.extend([(p+46, 2, state+1), (p+40, 4, 2), (p+44, 2, 0),
                               (nxt+16, 4, prev), (prev+20, 4, nxt)])
                chain.pop(i)

        calls, _, writes = run(entries[0], *(request or ()))
        require(writes == stores, 'Range and unlink writes')
        require(calls == entries, 'Range removal calls')
        require(ref.log == events, 'Callback order and links')
        expect(count, 0, 4)
        expect(RANGES-4, 0xa5a5a5a5, 4)
        expect(count+4, 0xa5a5a5a5, 4)
        for prev, nxt in zip(chain, chain[1:]):
            expect(prev+20, nxt, 4)
            expect(nxt+16, prev, 4)

    # Bounds exclude the head and tail sentinels, as in the resident calls.
    bounds = sorted(set(priorities))
    for low, high in product(bounds, repeat=2):
        check_ranges([], (low, high))
    for guarded in (False, True):
        for depth in range(5):
            for stack in product((common, upper, single), repeat=depth):
                check_ranges(stack, guarded=guarded)
                if depth < 4:
                    check_ranges(stack, (16, 0xe0000000), guarded)

    # A synthetic null-terminated walk reaches the null check. Give the first
    # priority above the upper bound an invalid successor to catch over-scans.
    for nxt, high in ((0, 30), (slot(2), 29)):
        word(head+20, nxt)
        word(slot(2)+24, 30)
        word(slot(2)+20, END)
        calls, _, writes = run('schedule_range', 20, high)
        require(calls == ['schedule_range', 'process_ranges'], 'Short walk')
        require(writes == [(RANGES, 4, 20), (RANGES+4, 4, high),
                           (count, 4, 1), (count, 4, 0)], 'Short walk writes')

    # Use real allocation, dispatch, removal and heap release for all subsets
    # of the three distinct caller ranges, before and after an update.
    word(GP+260, HEAP)
    for mask, updated in product(range(8), (False, True)):
        run('heap_init', CHUNK, 2048)
        run('pool_init', 0, 16)
        allocated = []
        for i, priority in enumerate(reversed(priorities)):
            _, p, _ = run('allocate_display', 0, CLEANUP, head, priority, 0, 40)
            require(p == slot(i+2), 'Allocated slot')
            allocated.append((p, priority))
        if updated:
            run('dispatch_display')
        removed = set()
        for i, (low, high) in enumerate((common, single, upper)):
            if mask & (1 << i):
                run('schedule_range', low, high)
                hits = [(p, v) for p, v in allocated if low <= v <= high]
                order = [p for p, _ in sorted(hits, key=lambda x: x[1])]
                require([e[1] for e in ref.log] == order, 'Stable priority order')
                removed.update(order)
        expect(WRITE, 0)
        for i, (p, _) in enumerate(allocated):
            expect(p+46, 1+updated if p in removed else 0)
            expect(p+52, CHUNK+48+56*i, 4)
        for sweep in range(2):
            calls, _, _ = run('reclaim')
            require(calls.count('release') == (len(removed) if sweep == updated else 0),
                    'Release timing')
            expect(WRITE, len(removed) if sweep >= updated else 0)
        for i, p in enumerate(sorted(removed)):
            expect(AVAILABLE+4*i, p, 4)
            expect(p+52, 0, 4)
        expect(READ, len(allocated)+2)
        run('schedule_range', 1, END-1)
        run('reclaim')
        run('reclaim')
        expect(WRITE, len(allocated))
        expect(head+20, tail, 4)
        expect(tail+16, head, 4)
        expect(CHUNK+32+12, 2016, 4)
        require(not run('process_ranges')[2], 'Empty stack')


    expected = {n for _, ranges in CHECKPOINT_632.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
