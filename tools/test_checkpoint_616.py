"""Check both sprite buffers and their ordering-table links on each disc."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack_into
import sys

from additional_units import CHECKPOINT_616
from battle_cpu import BASE, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY
from test_checkpoint_612 import handle, sprite
from test_checkpoint_614 import EnemyMachine, ENABLE, ROOT, PARENT, texture

DRAW, TABLE = 0x80184000, 0x80185000
SUPPORT = {
    'enemy_display': 'create_enemy_display update_enemy_display',
    'growth': 'status special_enemy record_id',
    'inventory': 'present',
    'encounters': 'two_groups',
    'battle_display': 'display_groups refresh_groups mark_enemy_display',
    'group_display': 'show_single show_split',
}
SERVICES = {'fill', 'allocate_display', 'image_info', 'image_index'}
# The two runs use the same six original dependencies from the current disc.
# They are not counted in the matched sample.
ORIGINAL = {
    'set_draw_mode': (0x80095b1c, 0x80095bb0),
    'set_semitrans': (0x800958dc, 0x80095904),
    'set_shading': (0x8009590c, 0x80095934),
    'add_primitive': (0x8009587c, 0x800958b8),
    'init_sprite': (0x8001a798, 0x8001a830),
    'init_packet': (0x80095a5c, 0x80095a70),
}


def mode_word(page):
    return 0xe1000600 | (page & 0x9ff)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [EnemyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_616.items()}
    selected.update({u: names.split() for u, names in SUPPORT.items()})
    hooks = {units[u][1][n]: n for u in selected for n in units[u][1] if n in SERVICES}
    require(set(hooks.values()) == SERVICES, str(SERVICES - set(hooks.values())))
    for cpu in pair:
        cpu.hooks = hooks
        for name, (start, end) in ORIGINAL.items():
            require(start not in hooks, name)
            cpu.entries[name] = start
            for pc in range(start, end, 4):
                cpu.code[pc] = cpu.get(pc)
    objects, counts = {}, Counter()
    for u, names in selected.items():
        for name in names:
            start, end, overlay = units[u][2][name]
            require(overlay in (None, 0) and start not in hooks, name)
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

    def compare_sprite(p, expected, label):
        actual = block(p, len(expected))
        for off, (got, want) in enumerate(zip(actual, expected)):
            require(got == want, f'{label} byte {off} got {got}, expected {want}')

    put(0x800b73e8, TABLE, 4)
    p = sprite(0)
    # Arbitrary starting bytes also expose writes to tags and untouched fields.
    initial = bytearray((i*13+57) & 255 for i in range(132))
    for x, y, page, mode, enabled in product((0, 160, 32767, -32768), (-31, 70, 239),
                                             (0, 31, -1), (0, 1, -1), (0, 1)):
        seed(p, initial)
        draw = bytearray(24)
        pack_into('<8h6Bh', draw, 0, x, y, 64, 37, page, 0x3210, mode, enabled,
                  211, 39, 0, 128, 255, 93, 26)
        seed(DRAW, draw)
        calls, _, _ = run('setup_sprite', p, DRAW)
        require(calls == ['setup_sprite']+['set_draw_mode', 'set_semitrans', 'set_shading']*2,
                'Setup helper order')
        expected = initial.copy()
        ox, oy = (x-160) & 65535, (y-70) & 65535
        for i in range(2):
            q, m = 20*i, 40+12*i
            code = (initial[q+7] & 0xfc) | (2 if mode else 0) | enabled
            pack_into('<4B2H2B3H', expected, q+4, 0, 128, 255, code, ox, oy, 211, 39, 0x3210, 64, 37)
            pack_into('<BII', expected, m+3, 2, mode_word(page), 0)
        pack_into('<6H2BH', expected, 66, page & 65535, 0x3210, ox, oy, 64, 37, 211, 39, 26)
        compare_sprite(p, expected, 'Setup')
        require(block(DRAW, 24) == draw, 'Changed setup input')

    # Cover every mask, both packet indices, both motion phases and finite
    # and negative counters. Include arithmetic that crosses a halfword boundary.
    for flags, index, phase, remaining in product(range(64), (0, 1), (0, 1), (-2, -1, 0, 1, 2)):
        page, order = 0x815, (flags*7+index) % 64
        entry = TABLE+4*order
        values = initial.copy()
        pack_into('<7H2BH', values, 64, index, page, 0x6172, 32766, 32769, 53, 28, 170, 193, order)
        pack_into('<4h', values, 92, 5, -8, remaining, phase)
        pack_into('<I', values, 112, flags | 0x80000000)
        seed(p, values)
        put(entry, 0xab123456, 4)
        calls, _, writes = run('draw_sprite', p)
        require(calls == ['draw_sprite', 'set_draw_mode', 'add_primitive', 'add_primitive'],
                'Draw helper order')
        expected = values.copy()
        q, m = 20*index, 40+12*index
        for bit, dest, source, length in ((1, 8, 70, 4), (2, 16, 74, 4), (4, 12, 78, 2), (16, 14, 68, 2)):
            if not (flags & bit):
                expected[q+dest:q+dest+length] = values[source:source+length]
        if not flags & 32 and remaining:
            sign = -1 if phase else 1
            pack_into('<HH', expected, q+8, (32766+sign*5) & 65535, (32769-sign*8) & 65535)
            pack_into('<hh', expected, 96, remaining-int(remaining > 0), phase ^ 1)
        pack_into('<BII', expected, m+3, 2, mode_word(page), 0)
        pack_into('<I', expected, q, (initial[q+3] << 24) | 0x123456)
        pack_into('<I', expected, m, 0x02000000 | ((p+q) & 0xffffff))
        pack_into('<H', expected, 64, index ^ 1)
        compare_sprite(p, expected, 'Draw')
        links = [(entry, 4, 0xab000000 | ((p+i) & 0xffffff)) for i in (q, m)]
        require([w for w in writes if not p <= w[0] < p+132] == links, 'Ordering table writes')
        expect(entry, links[-1][2], 4)

    # Create all eight objects through each group caller. The real resident
    # packet routines run beneath the matched OV0 creator and update callback.
    put(0x800b73c0, ROOT, 4)
    put(ROOT, PARENT, 4)
    put(CTX+52, DISPLAY, 4)
    put(unit(16)+16, 25)
    entry = TABLE+4*26
    for split, mask in product((0, 1), (0, 1, 0x52, 0xa5, 0xff)):
        for cpu in pair:
            cpu.next_index, cpu.missing, cpu.callbacks = 0, None, {}
        put(WORK+6, split)
        for i in range(8):
            put(handle(i)+52, sprite(i), 4)
            put(handle(i)+60, 1)
            seed(sprite(i), bytes(132))
            put(unit(16+i)+12, int(bool(mask & (1 << i))))
            put(unit(16+i)+14, 0)
        calls, _, _ = run('display_groups', CTX)
        require(calls.count('setup_sprite') == calls.count('init_sprite') == 8, 'Creation path')
        for i in range(8):
            expect(DISPLAY+12+4*i, handle(i), 4)
            expect(sprite(i)+80, 26)
            require(ref.callbacks[i] == linked.callbacks[i] == ref.entries['update_enemy_display'],
                    'Callback registration')
        for frame in range(32):
            if frame == 28:
                run('mark_enemy_display', CTX, 16)
            if frame == 30:
                run('refresh_groups', CTX)
            put(entry, 0x00ffffff, 4)
            chain = 0xffffff
            for i in range(8):
                p = sprite(i)
                index = frame % 2
                q, m = p+20*index, p+40+12*index
                calls, _, _ = run(ref.code.symbols[ref.callbacks[i]], handle(i))
                require(calls.count('draw_sprite') == 1, 'Update path')
                expect(p+64, index ^ 1)
                expect(q, 0x04000000 | chain, 4)
                expect(m, 0x02000000 | (q & 0xffffff), 4)
                chain = m & 0xffffff
                expect(entry, chain, 4)
                _, u, v, page, palette = texture(19 if i == 0 and frame in (28, 29) else i+8)
                expect(q+12, u, 1)
                expect(q+13, v, 1)
                expect(q+14, palette)
                expect(q+16, 40+i)
                expect(m+4, mode_word(page), 4)
                expect(q+8, ref.get(p+70, 2))
                expect(q+10, ref.get(p+72, 2))
                if frame == 27:
                    expect(q+18, 16 if mask & (1 << i) else 0)
                if frame == 30:
                    expect(q+18, 0)
        put(ENABLE, 0)
        before = block(sprite(0), 66)
        calls, _, _ = run('update_enemy_display', handle(0))
        require('draw_sprite' not in calls and block(sprite(0), 66) == before, 'Disabled display')

    expected = set(CHECKPOINT_616['sprite_packets'][1])
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
