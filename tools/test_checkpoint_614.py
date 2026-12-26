"""Compare enemy display creation, callback registration and updates on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_614
from battle_cpu import BASE, STACK, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY
from test_checkpoint_612 import handle, sprite

ENABLE, ROOT, PARENT = 0x80125246, 0x80182000, 0x80183000
SUPPORT = {
    'growth': 'status special_enemy record_id',
    'inventory': 'present',
    'encounters': 'two_groups',
    'battle_display': 'display_groups refresh_groups mark_enemy_display',
    'group_display': 'show_single show_split',
}
SERVICES = set('fill allocate_display image_info init_sprite setup_sprite image_index draw_sprite'.split())


def image_fields(index):
    # Synthetic lookup rows exercise page wrapping and both palette components.
    return (40+index, 80+index, 120+index, index-4, (index*17)-1)


def texture(index):
    width, u, v, page, palette = image_fields(index)
    return width, u, v, 16+(11-page) % 16, ((480+palette//16)*64+palette % 16) & 65535


class EnemyMachine(PartyMachine):
    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected service {pc:08x}')
        name = self.hooks[pc]
        a, b, c, d = r[4:8]
        if name == 'fill':
            require(STACK-256 <= a <= STACK-16 and b == 0 and c == 16, 'Live flags')
            for i in range(c):
                self.put(a+i, 0, 1)
            return a
        if name == 'allocate_display':
            self.log.append((name, a, b, c, d, self.get(r[29]+16), self.get(r[29]+20)))
            i = self.next_index
            self.next_index += 1
            require(i < 8, 'Unexpected allocation')
            if i == self.missing:
                return 0
            self.callbacks[i] = a
            return handle(i)
        if name == 'image_index':
            self.log.append((name, a))
            return a-8
        if name == 'image_info':
            require(STACK-256 <= a <= STACK-10 and b < 20, 'Image info arguments')
            self.log.append((name, b))
            for off, size, val in zip((0, 4, 5, 6, 8), (2, 1, 1, 2, 2), image_fields(b)):
                self.put(a+off, val, size)
        elif name == 'setup_sprite':
            row = [self.get(b+offset, 2) for offset in range(0, 16, 2)]
            row += [self.get(b+offset, 1) for offset in range(16, 21)]
            self.log.append((name, a, *row, self.get(b+22, 2)))
        else:
            self.log.append((name, a))
        return 0


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [EnemyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_614.items()}
    selected.update({u: names.split() for u, names in SUPPORT.items()})
    hooks = {units[u][1][n]: n for u in selected for n in units[u][1] if n in SERVICES}
    require(set(hooks.values()) == SERVICES, str(SERVICES - set(hooks.values())))
    for cpu in pair:
        cpu.hooks = hooks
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

    def events(name):
        return [e[1:] for e in ref.log if e[0] == name]

    put(0x800b73c0, ROOT, 4)
    put(ROOT, PARENT, 4)
    put(CTX+52, DISPLAY, 4)
    callback = units['enemy_display'][2]['update_enemy_display'][0]

    def reset(first, missing=None):
        for cpu in pair:
            cpu.next_index, cpu.missing, cpu.callbacks = first, missing, {}
        put(ENABLE, 0)
        for i in range(8):
            put(handle(i)+52, sprite(i), 4)
            put(handle(i)+60, 1)
            put(sprite(i)+112, 0xa5a5ffff, 4)
            for off in range(120, 132, 2):
                put(sprite(i)+off, 0x4444)

    def created(i, x, y, delay):
        p = sprite(i)
        expect(p+112, 0xa5a5ffc0, 4)
        for off, val in enumerate((x, y+16, 16+i, 0, delay, 0)):
            expect(p+120+2*off, val)
        width, u, v, page, palette = texture(i)
        return (p, x & 65535, (y+16) & 65535, width, 0, page, palette, 0, 1,
                u, v, 128, 128, 128, 26)

    for i, priority, values, fail in product(range(8), (0x31000, 0x34000),
            ((160, 16, 0), (115, -16, 21), (-10, 32767, -1), (32767, -32768, 32767)), (0, 1)):
        reset(i, i if fail else None)
        calls, result, writes = run('create_enemy_display', i, *values, 14, priority)
        require(events('allocate_display') == [(callback, 0, PARENT, priority, 0, 132)], 'Allocation')
        if fail:
            require(result == 0 and not writes and len(ref.log) == 1, 'Allocation failure')
            expect(ENABLE, 0)
        else:
            require(result == handle(i), 'Returned object')
            expect(ENABLE, 1)
            require(ref.log[1:] == [('image_info', i), ('init_sprite', sprite(i)),
                    ('setup_sprite', *created(i, *values))], 'Sprite setup')

    def frame(i):
        # Select the entry through the callback recorded by the allocator.
        address = ref.callbacks[i]
        require(address == linked.callbacks[i] == callback, 'Registered callback')
        p = sprite(i)
        state = ref.get(p+130, 2)
        enabled = ref.get(ENABLE, 2) != 0
        visible = 0 < ref.get(handle(i)+60, 2) < 32768
        special = ref.get(unit(16)+16, 2) > 255
        calls, _, _ = run(ref.code.symbols[address], handle(i))
        index = 19 if state == 3 else 8+i
        require(events('image_index') == ([] if state == 3 else [(16+i,)]), 'Index lookup')
        require(events('image_info') == [(index,)], 'Image selection')
        _, u, v, page, palette = texture(index)
        expect(p+78, u, 1)
        expect(p+79, v, 1)
        expect(p+66, page)
        expect(p+68, palette)
        require(calls.count('special_enemy') == int(visible), 'Draw gate order')
        draw = visible and enabled and not special
        require(events('draw_sprite') == ([(p,)] if draw else []), 'Draw decision')
        return calls

    # Exercise the actual group callers and run each registered object across frames.
    for split, mask in product((0, 1), (0, 1, 0x0f, 0x52, 0x80, 0xa5, 0xff)):
        reset(0)
        put(WORK+6, split)
        put(unit(16)+16, 25)
        for i in range(8):
            put(unit(16+i)+12, 0xc000 if mask & (1 << i) else 0)
            put(unit(16+i)+14, 0)
        calls, _, _ = run('display_groups', CTX)
        require(calls.count('create_enemy_display') == 8, 'Group creation')
        require(events('allocate_display') == [(callback, 0, PARENT, 0x31000 if split else 0x34000,
                                                0, 132)]*8, 'Group registration')
        for i in range(8):
            expect(DISPLAY+12+4*i, handle(i), 4)
            lo = 4 if split and i >= 4 else 0
            center = (205 if lo else 115) if split else 160
            slots = [s for s in range(lo, lo+(4 if split else 8)) if mask & (1 << s)]
            rank = sum(s < i for s in slots)
            x = center-8*len(slots)+16*rank
            delay = 3*rank
            require(events('setup_sprite')[i] == created(i, x, 16, delay), 'Group setup')
        for i in range(8):
            p = sprite(i)
            active = bool(mask & (1 << i))
            delay = ref.get(p+128, 2)
            frame(i)
            expect(p+130, 1 if active else 2)
            expect(p+70, ref.get(p+120, 2)-160)
            expect(p+72, -38)
            expect(p+76, 0)
            if active:
                for remaining in range(delay-1, -2, -1):
                    frame(i)
                    expect(p+128, remaining)
                    expect(p+76, 0)
                for step, height in enumerate((7, 11, 14, 16), 1):
                    frame(i)
                    expect(p+126, step)
                    expect(p+76, height)
                    expect(p+72, -38-height)
                    expect(p+130, 2 if height == 16 else 1)
            frame(i)
            expect(p+130, 2)
            run('mark_enemy_display', CTX, i+16)
            for y in (-80, -86, -87):
                put(p+72, y+6)
                frame(i)
                expect(p+72, y)
                expect(p+130, 2 if y < -86 else 3)
        run('refresh_groups', CTX)
        for i in range(8):
            expect(sprite(i)+130, 0)
            frame(i)
            expect(sprite(i)+126, 0)

    # Vary status and draw gates independently, including disabled and unusual states.
    p = sprite(0)
    for flags, present in product((0, 0x3fff, 0x4000, 0x8000, 0xc000, 0xffff), (0, 1)):
        put(p+130, 0)
        put(unit(16)+12, present)
        put(unit(16)+14, flags)
        frame(0)
        expect(p+130, 1 if present and flags < 0x4000 else 2)
    for state, active, record, enabled in product((0, 1, 2, 3, 4, -1), (-1, 0, 1, 32767),
                                                  (255, 256), (0, 1, -1)):
        put(p+130, state)
        put(p+128, 0)
        put(handle(0)+60, active)
        put(unit(16)+16, record)
        put(ENABLE, enabled)
        frame(0)
        if state in (4, -1):
            expect(p+130, state)
    expected = set(CHECKPOINT_614['enemy_display'][1])
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
