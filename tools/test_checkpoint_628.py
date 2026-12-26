"""Check removal, callback selection, live list changes and drawing on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_628
from battle_cpu import BASE, GP
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY
from test_checkpoint_614 import ROOT
from test_checkpoint_619 import TABLE, ORIGINAL
from test_checkpoint_620 import HEAP, CHUNK, READ, WRITE, AVAILABLE, PACKETS

POOL = 0x800b7510
END = 0xffffffff
NORMAL, ALTERNATE, CLEANUP, HIDE = 0x801d0000, 0x801d0004, 0x801d0008, 0x801d000c
SUPPORT = {
    'battle_menu': ['remove_help_window'],
    'display_allocator': ['allocate_display'],
    'object_reset': ['reset_object'],
    'heap': ['allocate_data', 'split_block'],
    'heap_release': ['heap_init'],
    'enemy_display': ['create_enemy_display', 'update_enemy_display'],
    'sprite_images': ['init_sprite', 'image_index', 'image_info'],
    'sprite_packets': ['setup_sprite', 'draw_sprite'],
    'growth': ['status', 'hp', 'maximum_hp', 'record_id', 'special_enemy'],
    'inventory': ['present'],
}
# Original packet helpers and drawing callees on both sides, outside the count.
HELPERS = {
    **ORIGINAL,
    'clear_bytes': (0x8009c6bc, 0x8009c6ec),
    'draw_type_2': (0x8001c3a0, 0x8001c4a4),
    'draw_type_3': (0x8001c688, 0x8001c78c),
    'draw_type_4': (0x8001ca30, 0x8001cb68),
    'draw_type_5': (0x8001cde0, 0x8001cf74),
    'draw_type_6': (0x8001ac38, 0x8001add0),
    'draw_type_7': (0x8001b018, 0x8001b654),
    'draw_type_8': (0x8001b978, 0x8001baec),
    'draw_type_9': (0x8001bde4, 0x8001bfd4),
    'draw_type_10': (0x8001d290, 0x8001d364),
}


class DisplayMachine(PartyMachine):
    # Controlled callbacks record state at the instant of the indirect call.
    def external(self, pc, r):
        require(pc in (NORMAL, ALTERNATE, CLEANUP, HIDE), f'Unknown callback {pc:08x}')
        p = r[4]
        self.log.append((pc, p, self.get(p+40), self.get(p+46, 2),
                         self.get(p+16), self.get(p+20)))
        if pc == HIDE:
            self.put(p+60, 0, 2)
        return 0


def slot(i):
    return POOL+64*i


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [DisplayMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_628.items()}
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

    def block(address, size):
        return ref.m[address-BASE:address-BASE+size]

    def seed(address, data):
        for cpu in pair:
            cpu.m[address-BASE:address-BASE+len(data)] = data

    def word(a, value):
        put(a, value, 4)

    head, tail = slot(0), slot(127)
    remove = ref.entries['remove_display']
    word(0x800b73c0, ROOT)
    word(0x800b73e8, TABLE)
    word(CTX+52, DISPLAY)

    def chain(nodes):
        seed(POOL, bytes(128*64))
        word(ROOT, head)
        for left, right in zip([head]+nodes, nodes+[tail]):
            word(left+20, right)
            word(right+16, left)
        word(tail+20, END)
        word(tail+24, END)
        for p in nodes:
            put(p+44, 1)

    # Exercise membership at different depths, the removal guard, each state,
    # and both the public help-window caller and a direct call.
    nodes = [slot(7), slot(122), slot(3)]
    for p, state, enabled, pending, callback, wrapper in product(
            [0, slot(15)]+nodes, (0, 1, 2, 3, END), (0, 1, -1),
            (0, 1, 2, 0xffff), (0, CLEANUP), (False, True)):
        chain(nodes)
        if p:
            word(p+40, state)
            put(p+44, enabled)
            put(p+46, pending)
            word(p+4, callback)
        word(DISPLAY+3884, p)
        calls, _, writes = run('remove_help_window', CTX) if wrapper else run('remove_display', p)
        require(calls == ['remove_help_window']*wrapper+['remove_display'], 'Removal entry')
        changes, events = [], []
        if p in nodes and not pending and enabled and state != 2:
            index = nodes.index(p)
            prev, nxt = ([head]+nodes)[index], (nodes+[tail])[index+1]
            flag = {0: 1, 1: 2}.get(state, 0)
            if flag:
                changes.append((p+46, 2, flag))
            if callback:
                events.append((CLEANUP, p, state, flag, prev, nxt))
            changes += [(p+40, 4, 2), (p+44, 2, 0), (nxt+16, 4, prev), (prev+20, 4, nxt)]
            expect(p+16, prev, 4)
            expect(p+20, nxt, 4)
        require(ref.log == events, 'Removal callback state')
        require(writes == changes, 'Removal stores')

    # Record every reset, including slots outside the linked list. Only an
    # alternate selector of exactly 1 changes the update callback.
    for phase, selector, primary, alternate in product(
            range(4), (0, 1, 2, END), (0, NORMAL), (0, ALTERNATE)):
        chain(nodes)
        expected, events = [], []
        for i in range(128):
            state = (i+phase) % 4
            word(slot(i)+40, state)
            if state != 2:
                expected.append((slot(i)+40, 4, 0))
        for i, p in enumerate([head]+nodes):
            word(p, primary)
            word(p+8, alternate)
            word(p+32, selector)
            if ((p-POOL)//64+phase) % 4 == 2:
                continue
            expected.append((p+40, 4, 1))
            cb = alternate if selector == 1 else primary
            if cb:
                events.append((cb, p, 1, 0, ([0, head]+nodes)[i], (nodes+[tail])[i]))
        calls, _, writes = run('dispatch_display')
        require(calls == ['dispatch_display'], 'Unexpected draw')
        require(writes == expected, 'Pool reset and update order')
        require(ref.log == events, 'Update callback selection')

    # Exercise every table destination and the signed active test. State 2
    # skips update but is independent of the draw gate for a still-linked node.
    p, payload = slot(9), 0x80188000
    for kind, active, state, index in product(range(-1, 13), (-1, 0, 1, 2), (0, 2), (0, 1)):
        chain([p])
        seed(payload, bytes(256))
        word(TABLE, 0xffffff)
        word(p, NORMAL)
        word(p+40, state)
        word(p+52, payload)
        word(p+56, kind)
        put(p+60, active)
        if kind in PACKETS:
            selector = PACKETS[kind][2]
            put(payload+selector, index)
        calls, _, _ = run('dispatch_display')
        draw = active > 0 and kind in PACKETS
        name = 'draw_sprite' if kind == 1 else f'draw_type_{kind}'
        require([c for c in calls if c.startswith('draw_')] == [name]*draw, 'Drawing target')
        require(len(ref.log) == int(state != 2), 'Draw and update gates')
        packets = {1: 2, 7: 0}.get(kind, 1)
        require(calls.count('add_primitive') == packets*draw, 'Packet count')
        if kind in PACKETS:
            expect(payload+selector, index ^ draw)

    # Type 7 can reach its draw routine but submit no primitives. Vary its
    # payload independently of both the update state and the selected buffer.
    for level, extra, index in product((-1, 0, 128), (0, 1), (0, 1)):
        chain([p])
        seed(payload, bytes(256))
        word(TABLE, 0xffffff)
        word(p+52, payload)
        word(p+56, 7)
        put(p+60, 1)
        put(payload+160, index)
        put(payload+186, level)
        put(payload+208, extra)
        calls, _, _ = run('dispatch_display')
        require(calls.count('draw_type_7') == 1, 'Type 7 dispatch')
        require(calls.count('add_primitive') == (1+extra if level > 0 else 0), 'Type 7 packets')
        expect(payload+160, index ^ 1)

    # A real update can remove itself. A secondary callback pointing back
    # to removal must return immediately. The second pass uses the new list.
    for mask, recursive in product(range(8), (False, True)):
        chain(nodes)
        live = [head]
        word(TABLE, 0xffffff)
        for i, obj in enumerate(nodes):
            data_ptr = payload+256*i
            seed(data_ptr, bytes(256))
            word(obj+52, data_ptr)
            word(obj+56, 1)
            put(obj+60, 1)
            word(obj+4, remove if recursive else CLEANUP)
            if mask & (1 << i):
                word(obj, remove)
            else:
                word(obj, NORMAL)
                live.append(obj)
        live.append(tail)
        calls, _, _ = run('dispatch_display')
        require(calls.count('remove_display') == mask.bit_count()*(1+recursive), 'Removal recursion')
        require(calls.count('draw_sprite') == len(live)-2, 'Removed object drawn')
        for left, right in zip(live, live[1:]):
            expect(left+20, right, 4)
            expect(right+16, left, 4)
        for i, obj in enumerate(nodes):
            removed = bool(mask & (1 << i))
            expect(obj+46, 2 if removed else 0)
            expect(payload+256*i+64, int(not removed))
        calls, _, _ = run('dispatch_display')
        require('remove_display' not in calls, 'Removed object updated again')

    chain([p])
    word(p, HIDE)
    word(p+52, payload)
    word(p+56, 1)
    put(p+60, 1)
    calls, _, _ = run('dispatch_display')
    require('draw_sprite' not in calls and len(ref.log) == 1, 'Visibility changed in callback')

    # Build real type-zero enemy objects and run their registered callbacks.
    # Their own drawing must not be repeated by the type switch.
    word(GP+260, HEAP)
    put(unit(16)+16, 25)
    for count in range(9):
        chain([])
        run('heap_init', CHUNK, 2048)
        put(READ, 0)
        put(WRITE, 8)
        for i in range(count):
            obj = slot(1+i)
            word(AVAILABLE+4*i, obj)
            put(unit(i+16)+12, 1)
            put(unit(i+16)+14, 0)
            put(unit(i+16)+22, 100)
            put(unit(i+16)+24, 100)
            _, result, _ = run('create_enemy_display', i, 160, 16, i, 14, 0x34000)
            require(result == obj, 'Enemy allocation')
        for frame in range(4):
            word(TABLE+26*4, 0xffffff)
            calls, _, _ = run('dispatch_display')
            require(calls.count('update_enemy_display') == calls.count('draw_sprite') == count,
                    'Enemy callback count')
            for i in range(count):
                expect(ref.get(slot(i+1)+52)+64, (frame+1) % 2)
        for i in reversed(range(count)):
            run('remove_display', slot(i+1))
        expect(head+20, tail, 4)
        expect(tail+16, head, 4)

    expected = {n for _, ranges in CHECKPOINT_628.values() for n in ranges}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
