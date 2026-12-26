"""Check enemy display creation and refresh against both original discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_612
from battle_cpu import BASE, STACK, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY

SUPPORT = {
    'growth': 'status',
    'inventory': 'present',
    'encounters': 'two_groups',
    'battle_display': 'display_groups refresh_groups mark_enemy_display',
}
SERVICES = {'fill', 'create_enemy_display'}


def handle(i):
    return 0x80180000 + 0x80*i


def sprite(i):
    # Deliberately unrelated ordering to verify the two pointer lookups.
    return 0x80181000 + 0x100*((5*i+3) % 8)


class DisplayMachine(PartyMachine):
    missing = None

    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected service {pc:08x}')
        name = self.hooks[pc]
        if name == 'fill':
            dst, value, size = r[4:7]
            require(STACK-128 <= dst <= STACK-16 and value == 0 and size == 16, 'Live array clear')
            self.log.append((name, dst, value, size))
            for i in range(size):
                self.put(dst+i, value, 1)
            return dst
        args = (*r[4:8], self.get(r[29]+16), self.get(r[29]+20))
        self.log.append((name, *args))
        return 0 if args[0] == self.missing else handle(args[0])


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [DisplayMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_612.items()}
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
        return calls, first[1]

    def events(name):
        return [e[1:] for e in ref.log if e[0] == name]

    put(CTX+52, DISPLAY, 4)
    for i in range(8):
        put(handle(i)+52, sprite(i), 4)

    def check_layout(split, mask, excluded, refresh, direct=False, missing=None):
        put(WORK+6, int(split))
        for cpu in pair:
            cpu.missing = missing
        expected_calls = [] if direct else ['refresh_groups' if refresh else 'display_groups', 'two_groups']
        callee = 'show_split' if split else 'show_single'
        expected_calls.append(callee)
        for i in range(8):
            # A zero excluded status represents an absent slot. Other cases
            # keep that slot present and exclude it through its status alone.
            active = bool(mask & (1 << i))
            present = active or bool(excluded)
            flags = (0x3fff if i & 1 else 0) | (0 if active else excluded)
            put(unit(16+i)+12, (1 if i & 2 else 0xc000) if present else 0)
            put(unit(16+i)+14, flags)
            expected_calls.append('status')
            if active or not excluded:
                expected_calls.append('present')
            if not refresh:
                put(DISPLAY+12+4*i, 0xdeadbeef, 4)
                for off in range(120, 132, 2):
                    put(sprite(i)+off, 0x5000+off+i)

        if direct:
            calls, writes = run(callee, CTX, refresh)
        else:
            calls, writes = run(expected_calls[0], CTX)
        require(calls == expected_calls, f'Call order {callee} {mask} {excluded}')
        require(len(events('fill')) == 1 and ref.log[0][0] == 'fill', 'Clear before creation')
        creates, stores = [], []
        banks = [(0, 4, 115), (4, 8, 205)] if split else [(0, 8, 160)]
        for begin, end, center in banks:
            occupied = [i for i in range(begin, end) if mask & (1 << i)]
            for i in range(begin, end):
                rank = sum(slot < i for slot in occupied)
                x = center + 8*(2*rank-len(occupied))
                delay = 3*rank
                entry = DISPLAY+12+4*i
                data = sprite(i)
                pointer = 0 if i == missing else handle(i)
                if refresh:
                    # The two functions use different store orders.
                    fields = [(130, 0), (128, delay), (120, x)] if split else [
                        (120, x), (130, 0), (128, delay)]
                    stores.extend((data+off, 2, value) for off, value in fields)
                    for off, value in fields:
                        expect(data+off, value)
                else:
                    creates.append((i, x, 16, delay, 14, 0x31000 if split else 0x34000))
                    stores.append((entry, 4, pointer))
                expect(entry, pointer, 4)
                for off in (122, 124, 126):
                    expect(data+off, 0x5000+off+i)
        require(events('create_enemy_display') == creates, f'Creation arguments {callee} {mask}')
        require(writes == stores, f'Ordered writes {callee} {mask}')

    # Create and immediately refresh using every live mask and exclusion method.
    for split, mask, excluded in product((False, True), range(256), (0, 0x4000, 0x8000, 0xc000)):
        check_layout(split, mask, excluded, 0)
        check_layout(split, mask, excluded, 1)

    for split in (False, True):
        for missing in range(8):
            check_layout(split, 0xa5, 0, 0, missing=missing)
        # Mark all objects before changing the live mask. Refresh must clear
        # their state, keep the handles and recalculate positions and delays.
        check_layout(split, 0xff, 0, 0)
        for i in range(8):
            _, writes = run('mark_enemy_display', CTX, 16+i)
            require(writes == [(sprite(i)+130, 2, 3)], 'Display mark')
        check_layout(split, 0x52, 0x4000, 1)
        for mode in (-32768, -1, 2, 32767):
            check_layout(split, mode & 255, 0x8000, mode, direct=True)

    expected = set(CHECKPOINT_612['group_display'][1])
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
