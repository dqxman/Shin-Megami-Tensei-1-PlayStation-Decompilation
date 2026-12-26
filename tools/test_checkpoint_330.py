"""Exercise the five new resident functions and their callers on both disc versions."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

import combat_index
import growth_index
from battle_cpu import BASE, MASK, PARTY, WORK
from build_matching import HELPERS_330, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from test_combat import Combat
from test_fusion import Overlay
from test_growth import Growth
from test_inventory import Inventory, OUT as CONTEXT
from verify import DEFAULT, load


def check(root, version, directory):
    exe, data = load(root, version)
    units = matching_units()
    counts = Counter()

    def pair(unit, machine, callers, *args):
        # Several old harnesses intercepted these calls. Execute real words on
        # both sides, keeping their existing hooks only for other dependencies.
        ref, new = [machine(exe, data, None, *args) for _ in range(2)]
        objects = {}
        for name in (*HELPERS_330[unit], *callers):
            a, b, region = units[unit][2][name]
            group = 'Main' if region is None else f'OV{region}'
            if group not in objects:
                path = directory / 'objects/base/sample' / group / (unit + '.o')
                objects[group] = functions(path)
            body = objects[group][name]
            disc = ref.m[a-BASE:b-BASE]
            require(len(body) == b-a and body == disc, f'{unit}/{name}')
            for cpu, block in ((ref, disc), (new, body)):
                cpu.entries[name] = a
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[a+4*i] = word
        return ref, new

    def put(address, value, width=2):
        for cpu in ref, new:
            cpu.put(address, value, width)

    def run(name, *args, want=None, writes=None, **options):
        results = []
        for cpu in ref, new:
            cpu.stream = iter(())
            cpu.opt = options
            results.append(cpu.run(name, *args))
        require(results[0] == results[1], f'Disc and compiled results differ for {name}{args}')
        value, log, changes = results[1]
        if want is not None:
            require(value == want & MASK, f'{name}{args} got {value}, expected {want}')
        if writes is not None:
            require(changes == writes, f'{name}{args} unexpected writes {changes}')
        counts[name] += 1
        return log

    ref, new = pair('growth', Growth, ('defeat',), growth_index.INDEX, growth_index.COMMON)
    pointer = units['growth'][1]['message']
    message = ref.get(pointer)
    require(message == 0x8010d610, 'Message pointer')
    for dest in (message, 0x80153000):
        put(pointer, dest, 4)
        for ident in (-65537, -32768, -1, 0, 1, 185, 293, 32767, 32768, 65535, 0x12345678):
            run('remember', ident, writes={dest+20: ident & 255, dest+21: (ident >> 8) & 255})
    put(pointer, message, 4)
    for slot, ident in product((-1, 0, 3, 4, 15, 16, 23), (0, 113, 185, 254)):
        p = PARTY + 124*max(0, slot)
        for off, val in [(14, 0x81ff), (16, ident), (22, 56), (26, 15)]:
            put(p+off, val)
        for i in range(6):
            put(PARTY+0xbf0+2*i, -1)
        put(message+20, 0xffff)
        log = run('defeat', slot)
        require(not any(hook == '0x4ea64' for hook, _ in log), 'Unexpected remember hook')
        require(new.get(message+20, 2) == ident, 'Defeat record ID')
        require([new.get(p+k, 2) for k in (14, 22, 26)] == [0xc100, 0, 0], 'Defeat state')

    ref, new = pair('inventory', Inventory, ('thermos',))
    values = (-32768, -1, 0, 1, 29, 30, 31, 32767)
    for slot, mp, limit in product(range(24), values, values):
        p = PARTY + 124*slot
        put(p+26, mp)
        put(p+28, limit)
        run('full_mp', slot, want=int(mp >= limit), writes={})
    for i in range(6):
        put(PARTY+0xbf0+2*i, i if i < 4 else -1)
    for status, mp in product((0, 1, 0x4000, 0x8000), (0, 25, 28, 29, 30, 31)):
        for i in range(4):
            p = PARTY + 124*i
            put(p+14, status)
            put(p+26, mp)
            put(p+28, 30)
        put(CONTEXT+12, 1, 4)
        run('thermos', CONTEXT)
        active = not (status & 0xc000) and mp < 30
        require(new.get(CONTEXT+12) == int(active), 'Thermos use flag')
        for i in range(4):
            require(new.get(PARTY+124*i+26, 2) == (min(mp+5, 30) if active else mp), 'Thermos MP')

    ref, new = pair('combat', Combat, ('talk_result', 'escape_result'),
                    combat_index.INDEX, combat_index.COMMON)
    mode = units['combat'][1]['dungeon_state']
    for value in range(256):
        put(mode, value, 1)
        run('dungeon_mode', want=value, writes={})
    for slot, active in product(range(24), (0, 1, 0x8000, 0xffff)):
        p = PARTY + 124*slot
        put(p+12, active)
        run('deactivate', slot, writes={p+12: 0, p+13: 0})
    for slot in range(16, 24):
        for i in range(16, 24):
            put(PARTY+124*i+12, 1)
            put(PARTY+124*i+14, 0)
        put(WORK+0xa2, 5)
        put(WORK, 1)
        log = run('talk_result', talk_target=slot)
        require(('deactivate', slot) not in log, 'Unexpected deactivate hook')
        for i in range(16, 24):
            require(new.get(PARTY+124*i+12, 2) == int(i != slot), 'Wrong slot deactivated')
    put(PARTY+16*124+16, 113)
    put(WORK, 0)
    put(WORK+2, 0x8000)
    for value, blocked in product((0, 1, 128, 255), (0, 1)):
        put(mode, value, 1)
        log = run('escape_result', want=0x146 if value and blocked else 0x144, exit_blocked=blocked)
        require(log == (('exit_blocked',) if value else ()), 'Dungeon gate')

    ref, new = pair('fusion', Overlay, ('shift', 'find_level'))
    table = units['fusion'][1]['race_starts']
    boundaries = bytes(ref.m[table-BASE:table-BASE+37])
    require(boundaries[0] == 0 and boundaries[-1] == 255, 'Race endpoints')
    for race, first in enumerate(boundaries):
        run('first', race, want=first, writes={})
    for race, (lo, end) in enumerate(zip(boundaries, boundaries[1:])):
        require(lo < end, 'Empty race interval')
        run('find_level', 0, race, 0, want=end-1, writes={})
        run('find_level', 256, race, 0, want=-1, writes={})
        run('find_level', 256, race, 1, want=lo, writes={})
        for ident, delta in product(range(lo, end), (-2, -1, 0, 1)):
            run('shift', ident, delta, want=lo+(ident-lo+delta) % (end-lo), writes={})

    require({name for names in HELPERS_330.values() for name in names} <= counts.keys(),
            'Missing direct helper cases')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')
    return boundaries


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    en, jp = [check(root, v, directory) for v in ('en-v1.1', 'jp')]
    require(en == jp, 'Fusion race boundaries differ between versions')
    print('PASS 37 shared race boundary bytes outside code totals')
