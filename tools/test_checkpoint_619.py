"""Check sprite resets, image records and status priority through both display paths."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack_into, unpack_from
import sys

from additional_units import CHECKPOINT_619
from battle_cpu import BASE, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY
from test_checkpoint_612 import handle, sprite
from test_checkpoint_614 import EnemyMachine, ENABLE, ROOT, PARENT

OUTPUT, TABLE, IMAGES = 0x80184000, 0x80185000, 0x8009fc70
SUPPORT = {
    'enemy_display': 'create_enemy_display update_enemy_display',
    'sprite_packets': 'setup_sprite draw_sprite',
    'growth': 'status hp maximum_hp special_enemy record_id',
    'inventory': 'present',
    'encounters': 'two_groups',
    'battle_display': 'display_groups refresh_groups mark_enemy_display',
    'group_display': 'show_single show_split',
}
SERVICES = {'fill', 'allocate_display'}
# The two runs use the same five original dependencies from the current disc.
# They are not counted in the matched sample.
ORIGINAL = {
    'set_draw_mode': (0x80095b1c, 0x80095bb0),
    'set_semitrans': (0x800958dc, 0x80095904),
    'set_shading': (0x8009590c, 0x80095934),
    'add_primitive': (0x8009587c, 0x800958b8),
    'init_packet': (0x80095a5c, 0x80095a70),
}


def mode_word(page):
    return 0xe1000600 | (page & 0x9ff)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [EnemyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_619.items()}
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
    for flags, index in product(range(64), (0, 1)):
        initial = bytearray((i*13+flags+57) & 255 for i in range(132))
        pack_into('<H', initial, 64, index)
        pack_into('<I', initial, 112, 0xa5ff0080 | flags)
        seed(p, initial)
        calls, _, _ = run('init_sprite', p)
        require(calls == ['init_sprite', 'init_packet', 'init_packet'], 'Initialization order')
        expected = initial.copy()
        for start in (0, 20):
            expected[start+3] = 4
            expected[start+7] = 0x64
        expected[64:66] = bytes(2)
        expected[92:98] = bytes(6)
        expected[112] = 0x80
        compare_sprite(p, expected, 'Reset')

    # The ABI passes the destination of the returned struct in a0. Include
    # all four byte alignments and check the unused last halfword and guards.
    rows = bytes(block(IMAGES, 20*12))
    for i, offset in product(range(20), range(4)):
        out = OUTPUT+4+offset
        seed(OUTPUT, b'\xa5'*24)
        calls, result, _ = run('image_info', out, i)
        require(calls == ['image_info'] and result == out, 'Image destination')
        expected = bytearray(b'\xa5'*24)
        expected[4+offset:16+offset] = rows[12*i:12*i+12]
        compare_sprite(OUTPUT, expected, 'Lookup')

    def texture(i):
        width, _, u, v, page, palette = unpack_from('<hhBBhh', rows, 12*i)
        return width, u, v, 16+(11-page) % 16, ((480+palette//16)*64+palette % 16) & 65535

    def selection(slot, flags, current, maximum):
        # Most significant active bit wins, with different low-HP precedence.
        if flags >= 0x4000:
            return 1 if slot < 16 else 2
        if current < maximum//4 and (slot >= 16 or not flags):
            return 2
        return (0, 15, 14, 17, 11, 10, 13, 12, 9, 18, 7, 6, 16, 5, 4)[flags.bit_length()]

    # Every single bit, pair of bits, and highest bit with all lower bits set.
    bits = [0] + [1 << i for i in range(16)]
    masks = sorted({x | y for x in bits for y in bits} | {2*x-1 for x in bits[1:]})
    health = [(24, 103), (25, 103), (26, 103), (-1, 0), (0, 3),
              (8190, 32767), (8191, 32767), (-32768, -1), (-1, -1)]
    for slot, flags, (current, maximum) in product(range(24), masks, health):
        put(unit(slot)+14, flags)
        put(unit(slot)+22, current)
        put(unit(slot)+24, maximum)
        calls, result, writes = run('image_index', slot)
        require(calls == ['image_index', 'status', 'hp', 'maximum_hp'] and not writes,
                'Selection helper order or side effects')
        want = selection(slot, flags, current, maximum)
        require(result == want, f'Selection {slot} {flags:04x} {current}/{maximum} got {result}, expected {want}')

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
            put(unit(16+i)+22, 100)
            put(unit(16+i)+24, 100)
        calls, _, _ = run('display_groups', CTX)
        require(calls.count('image_info') == calls.count('setup_sprite') == calls.count('init_sprite') == 8, 'Creation path')
        for i in range(8):
            expect(DISPLAY+12+4*i, handle(i), 4)
            expect(sprite(i)+80, 26)
            expect(sprite(i)+74, texture(i)[0])
            expect(sprite(i)+78, texture(i)[1], 1)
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
                flags = bits[(frame+i) % len(bits)] if 0 < frame < 27 else 0
                current = 24 if frame == 24 else 100
                put(unit(16+i)+14, flags)
                put(unit(16+i)+22, current)
                calls, _, _ = run(ref.code.symbols[ref.callbacks[i]], handle(i))
                require(calls.count('draw_sprite') == 1, 'Update path')
                expect(p+64, index ^ 1)
                expect(q, 0x04000000 | chain, 4)
                expect(m, 0x02000000 | (q & 0xffffff), 4)
                chain = m & 0xffffff
                expect(entry, chain, 4)
                marked = i == 0 and frame in (28, 29)
                require(calls.count('image_info') == 1 and calls.count('image_index') == int(not marked),
                        'Marked display bypass')
                image = 19 if marked else selection(16+i, flags, current, 100)
                _, u, v, page, palette = texture(image)
                expect(q+12, u, 1)
                expect(q+13, v, 1)
                expect(q+14, palette)
                expect(q+16, texture(i)[0])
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

    require(block(IMAGES, len(rows)) == rows, 'Changed image table')
    expected = set(CHECKPOINT_619['sprite_images'][1])
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
