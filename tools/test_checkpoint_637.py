"""Check individual callback transitions and the pending removal scan on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_637
from battle_cpu import BASE, GP
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_620 import HEAP, CHUNK, WRITE
from test_checkpoint_628 import DisplayMachine, slot, POOL, END, CLEANUP, ALTERNATE, NORMAL

PAYLOAD = 0x80188000
SUPPORT = {
    'display_pool': ['pool_init', 'reclaim'],
    'heap_release': ['heap_init', 'release', 'merge'],
    'heap': ['allocate_data', 'split_block'],
    'display_dispatch': ['remove_display', 'dispatch_display'],
    'display_allocator': ['allocate_display'],
    'object_reset': ['reset_object'],
}
# Run the original mode caller and byte clear on both sides, outside the count.
HELPERS = {
    'clear_bytes': (0x8009c6bc, 0x8009c6ec),
    'change_mode': (0x80025308, 0x800253a8),
}


class ObjectMachine(DisplayMachine):
    reads = None

    def get(self, address, n=4):
        if self.reads is not None:
            self.reads.append((address, n))
        return super().get(address, n)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [ObjectMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_637.items()}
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

    # Exercise every pair of saved/current selector values independently.
    # A null callback is a valid override. The guard for restore reads +36.
    set_cb, restore = 'set_object_callback', 'restore_object_callback'
    values = (0, 1, 2, 0x10001, 0x80000000, END)
    for name in (set_cb, restore):
        for cb in ((0, ALTERNATE) if name == set_cb else (None,)):
            args = (0, cb) if name == set_cb else (0,)
            calls, result, writes = run(name, *args)
            require(result == END and not writes and calls == [name], 'Null object')
        callbacks = (0, NORMAL, ALTERNATE) if name == set_cb else (None,)
        for current, saved, kind, cb in product(values, values, (0, 1, 7), callbacks):
            p = slot(127)
            seed(p, b'\xcc'*64)
            word(p, NORMAL)
            word(p+8, CLEANUP)
            word(p+32, current)
            word(p+36, saved)
            word(p+52, PAYLOAD)
            word(p+56, kind)
            seed(PAYLOAD, b'\xa5'*256)
            if name == set_cb:
                args = (p, cb)
                reject = current == 1
                stores = [(p+36, 4, current), (p+32, 4, 1), (p+8, 4, cb)]
            else:
                args = (p,)
                reject = saved == 1
                stores = [(p+32, 4, saved), (p+8, 4, 0)]
            calls, result, writes = run(name, *args)
            require(calls == [name] and not ref.log, 'Unexpected callback')
            require(result == (END-1 if reject else 0), 'Callback return')
            require(writes == ([] if reject else stores), 'Callback stores')
            expect(p, NORMAL, 4)
            expect(PAYLOAD+112, 0xa5a5a5a5, 4)
            expect(PAYLOAD+224, 0xa5a5a5a5, 4)

    # A real caller uses a null override for mode 0 and restores for mode 1.
    # Its status byte records the old low nibble followed by the new mode.
    p = slot(8)
    word(GP+1956, p)
    word(p+52, PAYLOAD)
    for locked, old, new, prior in product((0, 1), (0, 1, 2, 15), (0, 1, 2, 15), (0, 2)):
        word(p+8, CLEANUP)
        word(p+32, prior)
        word(p+36, END)
        put(PAYLOAD+7336, locked, 1)
        put(PAYLOAD+7337, 0xb0 | old, 1)
        entries, stores = ['change_mode'], []
        if not locked:
            if old != new and new == 0:
                entries.append(set_cb)
                stores += [(p+36, 4, prior), (p+32, 4, 1), (p+8, 4, 0)]
            if old != new and new == 1:
                entries.append(restore)
                stores += [(p+32, 4, END), (p+8, 4, 0)]
            stores.append((PAYLOAD+7337, 1, (old << 4) | new))
        calls, _, writes = run('change_mode', new)
        require(calls == entries and writes == stores, 'Mode transition')

    # Verify the exact halfword addresses and read order independently of the
    # result. Include the two sentinel slots and the last slot of the pool.
    scan = [(slot(i)+46, 2) for i in range(128)]

    def check_count(want):
        for cpu in pair:
            cpu.reads = []
        calls, result, writes = run('count_pending_removals')
        for cpu in pair:
            require(cpu.reads == scan, 'Marker scan')
            cpu.reads = None
        require(result == want and not writes and calls == ['count_pending_removals'],
                'Pending count')

    seed(POOL, b'\xa5'*(128*64))
    for i in range(128):
        word(slot(i)+40, i % 4)
        put(slot(i)+46, 0)
    check_count(0)
    for i in range(128):
        put(slot(i)+46, 0x8000)
        check_count(1)
        put(slot(i)+46, 0)
    for i in range(128):
        put(slot((i*37) % 128)+46, (1, 2, 3, 256, 0xffff)[i % 5])
        check_count(i+1)
    # Each possible unsigned 16-bit marker occurs once in these batches.
    for base in range(0, 65536, 128):
        for i in range(128):
            put(slot(i)+46, base+i)
        check_count(127 if base == 0 else 128)

    # A single-object callback can suppress update, call an alternate, or
    # remove itself. Exercise both repeated requests and selector recovery.
    word(GP+260, HEAP)
    for prior, cb in product((0, 2, END), (0, ALTERNATE)):
        run('heap_init', CHUNK, 2048)
        run('pool_init', 0, 16)
        _, p, _ = run('allocate_display', NORMAL, CLEANUP, POOL, 50, 0, 40)
        require(p == slot(2), 'Allocation')
        word(p+32, prior)
        require(run(set_cb, p, cb)[1] == 0, 'First install')
        require(run(set_cb, p, CLEANUP)[1:] == (END-1, []), 'Repeated install')
        run('dispatch_display')
        require([(e[0], e[1]) for e in ref.log] == ([(cb, p)] if cb else []),
                'Alternate dispatch')
        for _ in range(2):
            require(run(restore, p)[1] == 0, 'Repeated restore')
            expect(p+8, 0, 4)
            expect(p+32, prior, 4)
            expect(p+36, prior, 4)
        run('dispatch_display')
        require([(e[0], e[1]) for e in ref.log] == [(NORMAL, p)], 'Normal dispatch')
        check_count(0)

    # All splits between immediate removal, self-removal on the next update,
    # and restored nodes that remain linked. Markers survive unlinking until
    # the appropriate cleanup sweep. Held nodes must dispatch normally.
    for modes in product(range(3), repeat=3):
        run('heap_init', CHUNK, 2048)
        run('pool_init', 0, 16)
        nodes = []
        for i, mode in enumerate(modes):
            _, p, _ = run('allocate_display', NORMAL, CLEANUP, POOL, 10+i, 0, 40)
            nodes.append(p)
            require(run(set_cb, p, ref.entries['remove_display'])[1] == 0, 'Removal callback')
            if mode == 2:
                run(restore, p)
        check_count(0)
        for p, mode in zip(nodes, modes):
            if mode == 0:
                run('remove_display', p)
        check_count(modes.count(0))
        run('dispatch_display')
        require([(e[0], e[1]) for e in ref.log] ==
                [(CLEANUP if m == 1 else NORMAL, p) for p, m in zip(nodes, modes) if m],
                'Dispatch and unlink')
        check_count(3-modes.count(2))
        for p, mode in zip(nodes, modes):
            expect(p+46, (1, 2, 0)[mode])
        for sweep in (0, 1):
            calls, _, _ = run('reclaim')
            require(calls.count('release') == modes.count(sweep), 'Release timing')
            check_count(modes.count(1) if sweep == 0 else 0)
        expect(WRITE, 3-modes.count(2))
        for p, mode in zip(nodes, modes):
            if mode == 2:
                run('remove_display', p)
        check_count(modes.count(2))
        run('reclaim')
        check_count(modes.count(2))
        run('reclaim')
        check_count(0)
        expect(WRITE, 3)
        expect(CHUNK+44, 2016, 4)


    expected = {n for _, ranges in CHECKPOINT_637.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
