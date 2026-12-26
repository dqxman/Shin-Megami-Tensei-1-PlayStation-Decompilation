"""Check the 30 post-250 functions with both discs' data and the latest MIPS objects."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, MASK, PARTY, WORK, Machine
from build_matching import INDEXED_280, HELPERS_280, matching_units, require
from compiler_id import OUT
from growth_index import COMMON as SUPPORT
from mips_elf import functions
from test_checkpoint_586 import Code
from test_fusion import MIX, Overlay
from test_growth import CTX, TASK, Growth
from verify import DEFAULT, load


def check(root, version):
    exe, data = load(root, version)
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    units = matching_units()
    counts = Counter()

    def install(cpu, overlay):
        for unit, (_, _, specs) in units.items():
            for region in (None, overlay):
                names = {n for n, (_, _, r) in specs.items() if r == region}
                if not names:
                    continue
                group = 'Main' if region is None else f'OV{region}'
                code = functions(directory / 'objects/base/sample' / group / (unit + '.o'))
                require(code.keys() == names, group + '/' + unit)
                for name, body in code.items():
                    start, end, _ = specs[name]
                    # Check against this disc's loaded code before installing compiled words.
                    require(end-start == len(body) and body == cpu.m[start-BASE:end-BASE], name)
                    cpu.entries[name] = start
                    for i, (word,) in enumerate(iter_unpack('<I', body)):
                        cpu.code[start + 4*i] = word

        def run(name, *args, want=None, draws=None):
            value, log, _ = cpu.run(name, *args)
            require(want is None or value == want & MASK, f'{name}{args} got {value}, expected {want}')
            require(draws is None or log.count('draw') == draws, f'{name}{args} draw count')
            counts[name] += 1
            return log
        return run

    m = Machine(exe, data, None, [], [])
    run = install(m, 0)
    # Preserve this test's call-time snapshot. The 525 suite also runs the linked pair.
    m.code.pop(units['turn_records'][2]['publish_command'][0])
    records = m.get(BASE + 0xb72a0)
    for enemy in range(294):
        slot = 16 + enemy % 8
        p = PARTY + 124*slot
        src = records + 26*enemy
        m.m[p-BASE:p-BASE+124] = bytes([0xcd])*124
        log = run('init_enemy', slot, enemy)
        require(m.get(p+11, 1) == slot and m.get(p+12, 2) == 0x8000 and m.get(p+16, 2) == enemy,
                'Enemy identity')
        require(m.get(p+21, 1) == 10 and m.get(p+30, 1) == m.get(src+6, 1), 'Command or level')
        require([m.get(p+j, 2) for j in (22, 24, 26, 28)] ==
                [m.get(src+j, 2) for j in (2, 2, 4, 4)], 'Initial HP and MP')
        require(all(m.get(p+48+j, 1) == m.get(p+54+j, 1) == m.get(src+7+j, 1) for j in range(6)),
                'Base and effective stats')
        require(all(m.get(p+103+j, 1) == m.get(src+18+j, 1) for j in range(3)), 'Enemy skills')
        require((0x6b91c, slot, 10, m.get(src+13, 1) << 8) in log, 'Slot hook')
    for value in (0, 1, 0x80, 0xaa, 0xff):
        before = bytearray([value]*160)
        m.m[WORK-BASE:WORK-BASE+160] = before
        run('reset_round_fields')
        before[0] &= 0x7f
        before[4:6] = bytes(2)
        before[120:156] = bytes(36)
        require(m.m[WORK-BASE:WORK-BASE+160] == before, 'Round reset changed adjacent fields')
    for i, value in product(range(24), (0, 10, 127, 128, 255)):
        run('set_command', i, value)
        run('command', i, want=(value ^ 128)-128)
        run('set_skill', i, value)
        run('selected_skill', i, want=value)
    for on, status in product((0, 1), (0, 1, 0x10, 0x80, 0x100, 0x8000, 0xffff)):
        m.put(PARTY+12, on, 2)
        m.put(PARTY+14, status, 2)
        run('can_queue', 0, want=on and not (status & 0xf070))
    for flags, mode in product((0, 0x2000, 0xffff), (0, 0x8000, 0xc000)):
        run('set_battle_flags', flags)
        run('add_battle_flags', 8)
        run('battle_flags', want=flags | 8)
        run('set_battle_mode', mode)
        run('battle_mode', want=mode)
    for split, slot in product((0, 1), (0, 15, 16, 19, 20, 23)):
        m.put(WORK+6, split, 2)
        for j in range(3):
            m.put(WORK+120+2*j, j+1, 2)
        run('add_group_effects', slot, 0x8000)
        g = int(slot >= 16) + int(slot >= 20 and split)
        run('group_effects', slot, want=g+1-32768)
        for j in range(3):
            require(m.get(WORK+120+2*j, 2) == j+1 + 32768*(bool(g) == bool(j)), 'Effect scope')
    keys = [12, -1, 3, -1, -32768, 32767, 0]
    for start in range(len(keys)):
        for end in range(start, len(keys)+1):
            for j, key in enumerate(keys):
                m.put(WORK+4*j, j | (key << 16))
            run('sort_pairs', start, end, WORK)
            order = list(range(len(keys)))
            order[start:end] = sorted(order[start:end], key=keys.__getitem__)
            require([m.get(WORK+4*j) for j in range(len(keys))] ==
                    [j | ((keys[j] & 65535) << 16) for j in order], 'Stable subrange sort')
    m.draw = 3
    for j, slot in enumerate((0, -1, 1, 2, -1, -1)):
        m.put(PARTY+0xbf0+2*j, slot, 2)
    for i in range(24):
        p = PARTY + 124*i
        m.put(p+12, int(i in (0, 1, 2, 16, 20)), 2)
        m.put(p+14, 0x4000 if i == 1 else 0, 2)
        m.put(p+21, 4, 1)
        m.put(p+58, 10, 1)
    for flags, mode in product((0, 0x2000), (0, 0x8000, 0xc000)):
        m.put(WORK, flags, 2)
        m.put(WORK+2, mode, 2)
        front = [] if flags or mode == 0xc000 else [0, 2]
        enemy = [] if mode == 0x8000 else [16, 20]
        run('build_queue', draws=len(front)+2*len(enemy))
        order = front+enemy
        require([m.get(WORK+12+4*j, 2) for j in range(len(order)+1)] == order+[65535], 'Queue order')
        require([m.get(WORK+14+4*j, 2) for j in range(len(order))] ==
                [(-28 if i == 0 else -23) & 65535 for i in order], 'Queue keys')
    for j in range(4):
        m.put(PARTY+36+2*j, -1, 2)
    for col in range(16):
        run('resolve_affinity', 0, col, want=8)
        m.put(PARTY+16*124+16, 113, 2)
        row = m.get(records+26*113+15, 1)
        entry = m.get(BASE+0xa9034+8*row+col//2, 1)
        run('resolve_affinity', 16, col, want=(entry >> (0 if col%2 else 4)) & 15)

    for group, split in ((0, 0), (0, 1), (1, 1)):
        m.put(WORK+0x9e, group, 2)
        m.put(WORK+6, split, 2)
        base = 16+4*group
        for active in range(16, 25):
            for slot in range(16, 24):
                m.put(PARTY+124*slot+12, int(slot == active), 2)
            run('first_active', want=active if base <= active < base+(4 if split else 8) else base)
    for base, m.draw, twice in product((0, 1, 99), range(16), (0, 1)):
        run('gift_amount', base, want=max(1, 10*base+m.draw), draws=1)
        m.put(PARTY+0xe25, 4*twice, 1)
        run('request_amount', base, want=(1+base*(4+m.draw%4))*(1+twice), draws=1)
        require(not m.get(PARTY+0xe25, 1), 'Consumed request flag')
    m.put(WORK+0x9e, 0, 2)
    for result, extra, score in product((-1, 0, 1, 2, 3), (0, 1), (0, 1, 31)):
        run('set_talk_result', result)
        run('get_talk_result', want=result)
        m.put(PARTY+0xe25, extra*2, 1)
        m.put(PARTY+0xe24, 16, 1)
        for off in (0xa4, 0xa8):
            m.put(WORK+off, score, 2)
        run('finish_talk', result)
        code = 2 if extra and result in (1, 2) else result
        require(m.get(WORK+0xa2, 2) == code & 65535 and not m.get(PARTY+0xe24, 1), 'Talk result')
        require(m.get(PARTY+0xe25, 1) == 2*extra*(result not in (1, 2)), 'Talk flag')
        for k in (1, 2):
            require(m.get(WORK+0xa0+4*k, 2) == max(0, score-2*(code == k)), 'Talk score')
    m.put(CTX+16, TASK)
    m.put(CTX+100, 3)
    m.put(TASK+6, 0x3456, 2)
    for k in range(6):
        threshold = 128 >> k
        m.put(CTX+96, k)
        for m.draw in (0, threshold-1, threshold, 255):
            m.put(CTX+136, 0)
            run('chance_branch', CTX, draws=1)
            require(m.get(CTX+136) == (0x34563456 if m.draw < threshold else 0), 'Chance threshold')

    m = Growth(exe, data, None, [], SUPPORT)
    run = install(m, 0)
    # Track the linked image lookup directly. It replaces Growth's texture hook.
    m.code = Code(m.code)
    m.code.symbols = {m.entries['image_info']: 'texture'}
    m.put(TASK+52, CTX)
    for slot in range(4):
        p = PARTY + 124*slot
        m.put(p+30, 17, 1)
        for i in range(7):
            m.put(p+32+2*i, -1, 2)
        for cursor, key, value in product(range(6), (-1, 4, 5, 6, 7, 13, 14), (5, 6, 40)):
            points = 1 if cursor%2 else 2
            for off, v in ((14, points), (16, slot), (18, cursor), (56, slot%2), (0x6c4, 3)):
                m.put(CTX+off, v, 2)
            for j in range(6):
                m.put(CTX+20+2*j, 5, 2)
                m.put(CTX+32+4*j, p+48+j)
                m.put(p+48+j, value if j == cursor else 5, 1)
            m.pressed = key
            m.code.calls = []
            log = run('allocate', TASK)
            delta = int(key in (5, 13) and value < 40) - int(key in (7, 14) and value > 5)
            require(m.get(CTX+14, 2) == points-delta and m.get(p+48+cursor, 1) == value+delta, 'Stat')
            require(m.get(CTX+18, 2) == (cursor+(key == 6)-(key == 4))%6, 'Cursor')
            require(m.get(CTX+0x6c4, 2) == (4 if delta == points else 3), 'Completion')
            draw = delta != points
            require(m.code.calls == (['texture'] if draw else []), 'Draw or confirm')
            # Check the actual cursor sprite produced from image record 90 on both discs.
            sprites = [args[2:8] for call, args in log if call == '0x1d534']
            require(sprites == ([[22, 12, 1, 176, 0x80808080, 0x7809]] if draw else []),
                    'Cursor image or palette')
            require(all(m.get(p+off, 2) == m.get(p+off+2, 2) for off in (22, 26)), 'Refill')
        m.pressed = -1
        m.put(CTX+14, 1, 2)
        for j in range(6):
            m.put(p+48+j, 40, 1)
        run('allocate', TASK)
        require(m.get(CTX+0x6c4, 2) == 4, 'All stats capped')

    m = Overlay(exe, data, None)
    run = install(m, 2)
    records = m.get(BASE+0xb72a0)
    shifts = m.get(BASE+0x117bf8)
    # Four packed bytes per race. The next table begins after race 22.
    shift_end = m.get(BASE+0x117bfc)
    require(shift_end-shifts == 23*4, 'Element shift table extent')
    for ident in range(255):
        race = m.get(records+26*ident, 1)
        group = m.get(BASE+0xaca1c+race, 1)
        m.setup((-1, ident, -1), 127, 0)
        run('group_check', MIX, want=group in (23, 24))
        m.put(MIX+16, ident)
        for n in (0, 1, 2, 3, 4):
            run('repeats', MIX, n, want=n >= 2)
        for n, kind in ((2, 2), (3, 2), (2, 5), (3, 6), (2, 0)):
            m.put(MIX+12, kind, 2)
            run('classify', n, MIX)
            keep = kind in (5, 6) or (n == 2 and 2 <= kind <= 4)
            expected = kind if keep else 7 if race >= 25 else int(race == 10)
            require(m.get(MIX+12, 2) == expected, 'Fusion class')
        low, end = (m.get(BASE+0xaca44+race+j, 1) for j in (0, 1))
        if low <= ident < end:
            for step in (-1, 0, 1):
                run('shift', ident, step, want=low+(ident-low+step)%(end-low))
        if shifts+race*4 >= shift_end:
            continue
        for k in range(8):
            packed = m.get(shifts+race*4+k//2, 1)
            index = (packed >> (0 if k%2 else 4)) & 15
            run('shift_amount', 62+k, ident, want=(0, 1, -1, -2)[index])

    expected = {n for u, names in INDEXED_280.items() for n in (*names, *HELPERS_280.get(u, ()))}
    require(set(counts) == expected and len(counts) == 30, str(set(counts) ^ expected))
    for u, names in INDEXED_280.items():
        print(u, sum(counts[n] for n in (*names, *HELPERS_280.get(u, ()))))
    print(f'PASS - {version} {sum(counts.values()):,} behavior cases across {len(counts)} additions.')


if __name__ == '__main__':
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version)
