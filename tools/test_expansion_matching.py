"""Exercise the 44 post-206 functions in the latest English matching objects."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, PARTY, WORK, CELLS, REGIONS, MASK, Machine
from build_matching import EXPANSION, HELPERS, matching_units, require
from compiler_id import OUT
from growth_index import COMMON as SUPPORT
from mips_elf import functions
from test_growth import Growth
from test_shops import Shop, MSG, PANEL
from verify import DEFAULT, load


def check(root):
    exe, data = load(root, 'en-v1.1')
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    units = matching_units()
    cases = Counter()

    def install(cpu, overlay):
        # Keep original data, external hooks and unselected support routines.
        for unit, (_, _, specs) in units.items():
            for region in (None, overlay):
                group = 'Main' if region is None else f'OV{region}'
                names = {n for n, (_, _, r) in specs.items() if r == region}
                if not names:
                    continue
                code = functions(directory / 'objects/base/sample' / group / (unit + '.o'))
                require(code.keys() == names, group + '/' + unit)
                for name, body in code.items():
                    start, end, _ = specs[name]
                    require(len(body) == end - start, name)
                    cpu.entries[name] = start
                    for i, (word,) in enumerate(iter_unpack('<I', body)):
                        cpu.code[start + 4*i] = word

        def run(name, *args, want=None, draws=None):
            value, log, _ = cpu.run(name, *args)
            require(want is None or value == want & MASK, f'{name}{args} got {value}, expected {want}')
            require(draws is None or log.count('draw') == draws, f'{name}{args} {log}')
            cases[name] += 1
            return log
        return run

    m = Shop(exe, data, None)
    run = install(m, 4)
    for i in range(256):
        m.put(PARTY + 0xc08 + 2*i, i | (512 if i in (0, 122, 176, 227, 228, 240) else 0), 2)
    for slot in range(4):
        p = PARTY + 124*slot
        m.put(p + 12, int(slot == 0), 2)
        for j in range(7):
            m.put(p + 32 + 2*j, -1, 2)
    m.put(PARTY + 34, 64, 2)
    run('filter_owned', 0x67f, PANEL, want=5)
    require([m.get(PANEL + 2*i, 2) for i in range(5)] == [512, 64, 634, 688, 739],
            'Filter lost the worn item or changed a loose count')
    run('filter_owned', 0x180, 0, want=2)
    for i, sex, band in product(range(176), range(2), range(3)):
        m.put(PARTY + 18, sex, 2)
        m.put(PARTY + 99, (0, 128, 255)[band], 1)
        flags = m.get(BASE + 0xa86b4 + 12*i, 1)
        run('fits', i, 0, want=bool(flags & (128 >> sex) and flags & (1 << band)))
    for i in range(40):
        stock = m.get(BASE + 0xa8214 + 4*i)
        run('has_gear', i, want=any(m.get(stock + 1 + j, 1) < 176 for j in range(m.get(stock, 1)+1)))
    for value in (0, 255, 999999, -1):
        run('message_item', value)
        run('message_total', value)
        require(m.get(MSG) == value & MASK and m.get(MSG + 22, 2) == value & 65535, 'Message')

    m = Growth(exe, data, None, [], SUPPORT)
    run = install(m, 0)
    for i, slot in enumerate((0, 1, 5, 3, -1, 2)):
        m.put(PARTY + 0xbf0 + 2*i, slot, 2)
        run('formation', i, want=slot)
    for i in range(24):
        m.put(PARTY + 124*i + 24, 50*i, 2)
        run('maximum_hp', i, want=50*i)
    for enemy in (0, 254, 255, 256, 293, -1):
        m.put(PARTY + 16*124 + 16, enemy, 2)
        run('special_enemy', want=enemy > 255)
    for slot, level, stat in product(range(4), (1, 15, 45, 99), (1, 10, 39, 40)):
        p = PARTY + 124*slot
        for off, value in ((30, level), (55, stat), (56, 10)):
            m.put(p + off, value, 1)
        n = min((0, 20, 12, 11)[slot], ((stat+1)//2 + level*2 + 10)//8)
        run('known_count', slot, want=n)
        run('learn', slot)
        row = m.get(BASE + 0xacc54 + 4*slot)
        spells = [m.get(row+j, 1) for j in range(n)]
        require([m.get(p+103+j, 1) for j in range(n+1)] == spells + [255], 'Spell list')
        for mask in (0, 16, 32, 240):
            hits = sum(bool(m.run('skill_flags', spell)[0] & mask) for spell in spells)
            run('count_skills', slot, mask, want=hits)
    for j, spell in enumerate((255, 72, 3)):
        m.put(PARTY + 4*124 + 103+j, spell, 1)
    for mask in (16, 32, 240, 255):
        run('count_skills', 4, mask, want=bool(m.run('skill_flags', 3)[0] & mask))
    # Preserve the original call trace. Check the compiled message write in test_checkpoint_330.
    m.code.pop(units['combat'][2]['battle_flags'][0])
    m.code.pop(units['growth'][2]['remember'][0])
    # Keep the defeat call trace here. Check the complete fall path in test_checkpoint_345.
    m.code.pop(units['combat'][2]['fall'][0])
    # Keep defeat's duplicate check visible to the existing call recorder.
    m.code.pop(units['battle_round'][2]['alignment_for_duplicate'][0])
    for slot in (-1, 2, 6, 16, 22):
        p = PARTY + max(slot, 0)*124
        for off, value in ((14, 0x81ff), (16, 185), (22, 200), (26, 100)):
            m.put(p + off, value, 2)
        m.put(PARTY + 0x133a + 4*185, 999, 2)
        log = run('defeat', slot)
        require([m.get(p + k, 2) for k in (14, 22, 26)] == [0xc100, 0, 0], 'Defeat state')
        require([k for k, args in log] == ['0x4ea64'] + (
            ['0x1241f4', '0x1221a4'] if slot >= 16 else ['0x4eb7c'] if slot >= 4 else []), 'Defeat calls')
        require(m.get(PARTY + 0x133a + 4*185, 2) == 999, 'Defeat cap')

    m = Machine(exe, data, None, [(0x4cccc, 0x4ccec, 'command', '')], [])
    run = install(m, 0)
    # The original region checks supply a controlled secondary value.
    # Test the linked world map separately in test_checkpoint_500.
    m.code.pop(units['world_map'][2]['region_value'][0])
    m.code.pop(units['world_map'][2]['field_region'][0])
    m.x, m.z, m.other = 8, 12, 0xab
    for i in range(256):
        addr = PARTY + 0xe08 + i//8
        m.put(addr, 0xa5, 1)
        run('set_flag', i)
        require(m.get(addr, 1) == 0xa5 | (1 << (i%8)), 'Set flag')
        run('clear_flag', i)
        require(m.get(addr, 1) == 0xa5 & ~(1 << (i%8)), 'Clear flag')
    m.put(PARTY + 0x128c, 0, 2)
    cell = 2*(m.z//4*32 + m.x//4)
    meter = PARTY + 0xe2a
    for special, kind in product((0, 1), (1, 10, 31)):
        m.put(PARTY + 0xe0d, special << 7, 1)
        m.put(CELLS + cell, kind << 8, 2)
        m.put(REGIONS + cell, 0x25b, 2)
        log = run('dungeon_region', m.x, m.z, WORK, WORK+4)
        row = 11 if special and kind in (10, 31) else 2
        require(m.get(WORK) == row and m.get(WORK+4) == m.other and ('secondary', 11) in log, 'Region')
    m.put(PARTY + 0xe0d, 0, 1)
    for skip, gate, kind, param in product((0, 1), (0, 1), (0, 1, 10, 16), (0, 7, 127)):
        m.put(PARTY + 0xe27, skip | gate << 7, 1)
        m.put(CELLS + cell, kind << 8 | param, 2)
        rate = m.get(BASE + 0xa2774 + kind, 1)
        scale = 10 + (param+5)//4
        delta = (rate+scale)//3 if rate and not gate else 0
        m.put(meter, 123, 2)
        run('step_delta', want=delta)
        require(m.get(meter, 2) == (123 if rate and not gate else 0), 'Step reset')
        m.put(meter, 123, 2)
        run('step_meter')
        require(m.get(meter, 2) == (123 if skip else 123+delta if rate and not gate else 0), 'Meter')
        for m.mod, m.draw in product((0, 1), (0, 8, 15, 255)):
            offset = scale * (m.draw & 15)
            run('low_four_check', rate, param, want=rate+offset >= 255, draws=1)
            run('gated_check', rate, param, want=not gate and rate+offset >= 255, draws=1-gate)
            adjusted = 3*rate//2 if m.mod else rate
            run('alternate_check', want=not gate and adjusted+offset >= 255, draws=1-gate)
            m.put(meter, 100, 2)
            run('meter_check', 1, want=not gate and m.draw*10 < (150 if m.mod else 100), draws=1-gate)
            run('meter_check', 0, want=not gate and 10+11*(m.draw & 15) >= 255, draws=1-gate)

    m.put(PARTY + 0xe27, 0, 1)
    for value, m.draw in product((899, 900, 2549, 2550), (0, 1, 15, 255)):
        m.put(meter, value, 2)
        run('meter_check', 0, want=value//10+11*(m.draw & 15) >= 255, draws=1)

    for groups, slot in product((0, 1), range(24)):
        m.put(WORK+6, groups, 2)
        g = int(slot >= 16) + int(slot >= 20 and groups)
        run('slot_group', slot, want=g)
        for name, off in (('attack_stage', 126), ('defense_stage', 132), ('magic_stage', 144)):
            for j in range(3):
                m.put(WORK+off+2*j, j-1, 2)
            run(name, slot, want=g-1)

    def scale_reward(n, base):
        return base*n if n < 8 else (base//8)*(n-7)

    for code, base in product(range(16), (0, 7, 8, 100, 792)):
        run('reward_scale', code, base, want=scale_reward(code, base))
    for i in range(294):
        rec = m.get(BASE + 0xb72a0) + 26*i
        size = m.get(rec+14, 1) >> 4
        for m.draw, offset in enumerate((-3, -2, -1, 0, 0, 1, 2, 3)):
            run('group_count', i, want=size-7 if size >= 8 else min(8, max(1, size+offset)),
                draws=int(size < 8))
        lv = m.get(rec+6, 1)
        xp, drop = divmod(m.get(rec+21, 1), 16)
        money, mag = divmod(m.get(rec+23, 1), 16)
        run('extra_code', i, want=mag)
        run('money_reward', i, want=scale_reward(money, lv*8))
        run('mag_reward', i, want=scale_reward(mag, lv*4) if i >= 185 else 0)
        for level in (1, lv, 99):
            gap = abs(level-lv)//4
            award = scale_reward(xp, lv*4)
            award = award << min(5, gap) if level < lv else award//max(1, gap)
            run('experience', level, i, want=max(1, award))
        for m.draw in (0, drop*drop//2, drop*drop//2+1, 255):
            win = drop and m.draw <= drop*drop//2
            run('item_roll', i, want=m.get(rec+22, 1) if win else -1, draws=int(bool(drop)))
            run('extra_roll', i, want=i < 185 and mag and m.draw <= mag*mag//2,
                draws=int(i < 185 and mag != 0))
    for name, off, cap in (('add_mag', 0xba4, 99999), ('add_money', 0xba0, 999999)):
        for delta in (-51, -50, 0, 10, cap):
            m.put(PARTY+off, 50)
            amount = min(cap, max(0, 50+delta))
            run(name, delta, want=amount if name == 'add_mag' else None)
            require(m.get(PARTY+off) == amount, name)
    for slot, delta in product((0, 15, 16, 23), (-200, -100, 1, 999)):
        p = PARTY + slot*124
        hp = max(0, 100+delta)
        if slot < 16:
            hp = min(hp, 999)
        for name, value in (('raw_hp_delta', 100+delta), ('hp_delta', hp), ('hp_to_max', min(700, hp))):
            m.put(p+22, 100, 2)
            m.put(p+24, 700, 2)
            run(name, slot, delta, want=value)
            require(m.get(p+22, 2) == value & 65535, name)
        for name, cap in (('mp_delta', 999), ('mp_to_max', 300)):
            m.put(p+22, 23, 2)
            m.put(p+26, 100, 2)
            m.put(p+28, 300, 2)
            run(name, slot, delta, want=23)
            require(m.get(p+26, 2) == min(cap, max(0, 100+delta)), name)
        for name, off in (('fill_hp', 22), ('fill_mp', 26)):
            m.put(p+off, 200+delta, 2)
            m.put(p+off+2, 300, 2)
            run(name, slot)
            require(m.get(p+off, 2) == max(300, 200+delta), name)
    run('can_inflict', 0, 0, want=0)
    for status, bit in product((0, 1, 0x8100, 0xffff), range(16)):
        m.put(PARTY+14, status, 2)
        mask = m.get(BASE + 0xacc08 + bit*2, 2)
        run('can_inflict', 0, 0x8000 >> bit, want=not (status & mask))
    for j, slot in enumerate((0, -1, -1, 7, -1, -1)):
        m.put(PARTY + 0xbf0 + 2*j, slot, 2)
    for phase, slot, cmd in product(range(16), (0, 7, 9, 16), (4, 7)):
        m.draw = 256 + phase
        m.put(PARTY + 0x128e, phase*16, 2)
        m.put(PARTY + 124*slot + 58, 13, 1)
        m.put(PARTY + 124*slot + 21, cmd, 1)
        bonus = min(phase, 16-phase)//2 if cmd == 7 else 0
        run('initiative', slot, want=26 + (7 if slot == 0 else 0) + phase + bonus, draws=1)

    expected = {n for u in EXPANSION for n in (*EXPANSION[u], *HELPERS[u])}
    require(set(cases) == expected and len(cases) == 44, str(set(cases) ^ expected))
    for unit, names in EXPANSION.items():
        print(unit, sum(cases[n] for n in (*names, *HELPERS[unit])))
    print(f'PASS - {sum(cases.values()):,} behavior cases across {len(cases)} additions.')


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT)
