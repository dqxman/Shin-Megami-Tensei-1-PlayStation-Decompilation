"""Compare alternate callback ranges and drawing behavior on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack
import sys

from additional_units import CHECKPOINT_634
from battle_cpu import BASE
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_614 import ROOT
from test_checkpoint_619 import TABLE, ORIGINAL
from test_checkpoint_628 import DisplayMachine, slot, POOL, END, CLEANUP, NORMAL, ALTERNATE

OVERRIDES, RESTORES, PAYLOAD = 0x800b9740, 0x800b9780, 0x80188000
SUPPORT = {
    'display_dispatch': ['dispatch_display'],
    'sprite_packets': ['draw_sprite'],
}
# Run these uncounted callers and drawing helpers from the current disc.
HELPERS = {
    'queue_override': (0x800188cc, 0x80018954),
    'queue_restore': (0x80018a74, 0x80018ad0),
    'draw_type_7': (0x8001b018, 0x8001b654),
    'set_draw_mode': ORIGINAL['set_draw_mode'],
    'add_primitive': ORIGINAL['add_primitive'],
}


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [DisplayMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_634.items()}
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

    head, tail = POOL, slot(1)
    word(0x800b73c0, ROOT)
    word(0x800b73e8, TABLE)
    word(ROOT, head)

    def chain(nodes):
        seed(POOL, bytes(128*64))
        for left, right in zip([head]+nodes, nodes+[tail]):
            word(left+20, right)
            word(right+16, left)
        word(tail+20, END)
        word(tail+24, END)

    # Each fixture puts the linked nodes in a different order from the pool.
    # The model predicts all stores, including the pop before each walk.
    priorities = (1, 15, 16, 16, 17, 0x7fffffff, 0x80000000, 0xfffffffe)
    nodes = [slot(i) for i in (5, 21, 11, 127, 2, 90, 4, 30)]

    def exercise(install, requests, rotation, null_end=False):
        chain(nodes)
        if null_end:
            word(nodes[-1]+20, 0)
        base, stride = (OVERRIDES, 12) if install else (RESTORES, 8)
        count = base+stride*4
        seed(OVERRIDES-4, b'\x5a'*108)
        word(count, len(requests))
        for i, (low, high, cb) in enumerate(requests):
            seed(base+stride*i, pack('<III', low, high, cb)[:stride])
        model = {}
        for i, p in enumerate(nodes):
            n = (i+rotation) % 8
            kind = (1, 7, 0, 2, 7, 1, 10, END)[n]
            selector = (0, 2, END, 1, 1, 1, 1, 0)[n]
            saved = (END, 1, 0, 0x80000000, 2, 0, 1, 2)[n]
            data = PAYLOAD+256*i if kind in (1, 7) else 0
            flags = (0x70a50028, 0x80000107, END, 0)[(i+rotation//2) % 4]
            word(p, NORMAL)
            word(p+8, CLEANUP)
            word(p+24, priorities[i])
            word(p+32, selector)
            word(p+36, saved)
            word(p+40, i % 3)
            word(p+52, data)
            word(p+56, kind)
            flag_addr = data + (112 if kind == 1 else 224) if data else None
            if data:
                seed(data, b'\xcc'*256)
                word(flag_addr, flags)
            model[p] = (selector, saved, CLEANUP, flag_addr, flags)

        stores = []
        for index in reversed(range(len(requests))):
            low, high, cb = requests[index]
            stores.append((count, 4, index))
            for p, priority in zip(nodes, priorities):
                selector, saved, current, addr, flags = model[p]
                if not low <= priority <= high or (selector == 1) == install:
                    continue
                if install:
                    saved, selector, current = selector, 1, cb
                    stores.extend([(p+32, 4, selector), (p+36, 4, saved), (p+8, 4, cb)])
                else:
                    selector, current = saved, 0
                    stores.extend([(p+8, 4, 0), (p+32, 4, selector)])
                if addr:
                    flags = flags | 32 if install else flags & ~32
                    stores.append((addr, 4, flags))
                model[p] = (selector, saved, current, addr, flags)
        name = 'install_alternate' if install else 'restore_alternate'
        calls, _, writes = run(name)
        require(calls == [name] and not ref.log, 'Unexpected callback')
        require(writes == stores, 'Override stores' if install else 'Restore stores')
        expect(count, 0, 4)
        for p, (selector, saved, current, addr, flags) in model.items():
            expect(p+8, current, 4)
            expect(p+32, selector, 4)
            expect(p+36, saved, 4)
            if addr:
                expect(addr, flags, 4)

    bounds = sorted(set(priorities))
    for install, rotation in product((True, False), range(8)):
        for low, high in product(bounds, repeat=2):
            exercise(install, [(low, high, ALTERNATE)], rotation)
        # Empty through full stacks. The newest matching install wins, even
        # with a null callback. A null link can terminate the final walk.
        choices = ((1, END-1, ALTERNATE), (16, 0x80000000, 0), (16, 16, NORMAL))
        for depth in range(5):
            for stack in product(choices, repeat=depth):
                exercise(install, stack, rotation, True)


    # Enter through the original wrappers. Dispatch once under an override
    # and once after restoration. Verify the draw effects in both buffers.
    for kind, prior, cb, buffer, effect in product(
            (1, 7), (0, 2, END), (0, ALTERNATE), (0, 1), (1, 2)):
        p, data = slot(6), PAYLOAD
        chain([p])
        seed(data, bytes(256))
        word(OVERRIDES+48, 0)
        word(RESTORES+32, 0)
        word(p, NORMAL)
        word(p+24, 16)
        word(p+32, prior)
        word(p+52, data)
        word(p+56, kind)
        put(p+60, 1)
        flags = data+(112 if kind == 1 else 224)
        index = data+(64 if kind == 1 else 160)
        put(index, buffer)
        if kind == 1:
            put(data+70, 100)
            put(data+72, 40)
            put(data+92, 5)
            put(data+94, 2)
            put(data+96, 3)
            put(data+98, effect-1)
        else:
            for offset in (186, 188, 190):
                put(data+offset, 64)
            word(data+204, effect)
            put(data+208, 3)

        for request in (cb, CLEANUP):
            calls, _, _ = run('queue_override', 16, 16, request)
            require(calls == ['queue_override', 'install_alternate'], 'Install path')
            expect(p+8, cb, 4)
            expect(p+32, 1, 4)
            expect(p+36, prior, 4)
            expect(flags, 32, 4)
        for restored in (False, True):
            if restored:
                for _ in range(2):
                    calls, _, _ = run('queue_restore', 16, 16)
                    require(calls == ['queue_restore', 'restore_alternate'], 'Restore path')
                    expect(p+8, 0, 4)
                    expect(p+32, prior, 4)
                    expect(flags, 0, 4)
            word(TABLE, 0xffffff)
            calls, _, _ = run('dispatch_display')
            selected = NORMAL if restored else cb
            require([(event[0], event[1]) for event in ref.log] ==
                    ([(selected, p)] if selected else []), 'Selected callback')
            require(calls.count('add_primitive') == 2, 'Packet submissions')
            expect(index, buffer ^ 1)
            if kind == 1:
                delta = (1 if effect == 1 else -1) if restored else 0
                expect(data+20*buffer+8, 100+5*delta)
                expect(data+20*buffer+10, 40+2*delta)
                expect(data+96, 3-restored)
                expect(data+98, (effect-1) ^ restored)
            else:
                delta = (-3 if effect == 1 else 3) if restored else 0
                for offset in (186, 188, 190):
                    expect(data+offset, 64+delta)
            buffer ^= 1


    expected = {n for _, ranges in CHECKPOINT_634.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
