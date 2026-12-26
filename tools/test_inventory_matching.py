"""Exercise the 22 resident inventory additions in the latest matching build."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
from struct import iter_unpack

from battle_cpu import BASE, PARTY
from build_matching import HELPERS_330, HELPERS_335, INVENTORY_ADDITIONS, require
from compiler_id import OUT as BUILD
from inventory_index import INDEX, SYM
from mips_elf import functions
from test_inventory import Inventory, OUT
from verify import DEFAULT, load


def check(root):
    # Use the same test-only machine and external hooks as the Clang suite.
    # Unselected callees and data stay at their verified English disc addresses.
    cpu = Inventory(*load(root, 'en-v1.1'), None)
    directory = Path((BUILD / 'last-matching.txt').read_text(encoding='utf8').strip())
    code = functions(directory / 'objects/base/sample/Main/inventory.o')
    ranges = {name: (a, b) for a, b, name, _ in INDEX}
    helpers = (*HELPERS_330['inventory'].items(), *HELPERS_335['inventory'].items())
    for name, (start, end, overlay) in helpers:
        require(overlay is None and name not in ranges and name in code, name)
        ranges[name] = start - BASE, end - BASE
    require(set(INVENTORY_ADDITIONS) <= code.keys(), 'Missing inventory symbols')
    for name, body in code.items():
        start, end = ranges[name]
        require(len(body) == end - start, name)
        for j, (word,) in enumerate(iter_unpack('<I', body)):
            cpu.code[BASE + start + 4*j] = word

    counts = Counter()

    def run(name, *args, want=None):
        result, log, writes = cpu.run(name, *args)
        require(not log and (want is None or result == want), f'{name}{args}: {result} vs {want}')
        counts[name] += 1
        return writes

    def read(addr, size):
        return cpu.m[addr-BASE:addr-BASE+size]

    recipes = [read(BASE + SYM['triples'] + 4*i, 4) for i in range(8)]
    for gems in product(range(228, 240), repeat=3):
        expected = next((p[3] for p in recipes if set(gems) <= set(p[:3])), 255)
        run('gem_result', *gems, want=expected)

    for occupancy in range(16):
        for i in range(4):
            cpu.put(PARTY + 124*i + 12, (occupancy >> i) & 1, 2)
        for first in range(5):
            for end in range(first, 5):
                ids = [i for i in range(first, end) if occupancy & (1 << i)]
                writes = run('members', OUT, first, end, want=len(ids))
                require(set(writes) == set(range(OUT, OUT+2*len(ids))), 'Member write bounds')
                require([cpu.get(OUT+2*j, 2) for j in range(len(ids))] == ids, 'Member order')

    # All four members currently present. Give each the same sword.
    for i in range(4):
        cpu.put(PARTY + 124*i + 32, 25, 2)
    bag = PARTY + 0xc08
    order = [(17*i + 43) % 256 for i in range(256)]
    for i, item in enumerate(order):
        cpu.put(bag + 2*i, item, 2)
    run('any_regular', want=0)
    for i, item in enumerate(order):
        count = bag + 2*i + 1
        for delta, expected in [(17, 17), (82, 99), (1, 99), (-110, 0)]:
            writes = run('change_count', item, delta, want=expected)
            require(writes == {count: expected}, 'Quantity write')
            run('bag_count', item, want=expected)
        cpu.put(count, 2, 1)
        run('any_regular', want=int(item < 240))
        run('gem_count', want=int(228 <= item <= 238))
        cpu.put(count, 0, 1)
    for item in [0, 25, 63, 228, 239, 240, 255]:
        cpu.put(bag + 2*order.index(item) + 1, 3, 1)
    run('owned_count', 25, want=7)
    run('owned_count', 63, want=3)
    for mask, ids in [(1, {0, 25, 63}), (128, {228, 239}), (256, {240, 255}), (0, set())]:
        expected = bytes(v for item in order if item in ids for v in (item, 3))
        require(not run('filter_bag', mask, 0, want=len(ids)), 'Count-only filter wrote data')
        writes = run('filter_bag', mask, OUT, want=len(ids))
        require(writes == dict(enumerate(expected, OUT)), 'Filtered entries or order')

    rng = Random(200)
    gear = BASE + SYM['gear']
    slots = [(0, 64), (64, 80), (96, 120), (120, 144), (144, 160), (160, 176), (80, 96)]
    for k in range(96):
        ids = [rng.randrange(a, b) if k and rng.randrange(4) else -1 for a, b in slots]
        base = [rng.randint(1, 40) for _ in range(6)]
        cpu.put(PARTY + 11, k % 3, 1)
        cpu.put(PARTY + 30, 20, 1)
        for j, v in enumerate(base):
            cpu.put(PARTY + 48 + j, v, 1)
        for j, item in enumerate(ids):
            cpu.put(PARTY + 32 + 2*j, item, 2)
        flags = [cpu.get(gear+12*x+8, 2) if x >= 0 else 0 for x in ids]
        marked = [x if f & 256 else -1 for x, f in zip(ids[:6], flags)]
        run('marked_items', 0, OUT, want=int(any(x >= 0 for x in marked)))
        require(list(iter_unpack('<h', read(OUT, 16))) == [(x,) for x in marked + [-1, -1]],
                'Marked slots')
        run('marked', 0, want=int(any(f & 0x700 for f in flags[:6])))
        run('armor_totals', PARTY+32, OUT, OUT+4)
        for offset in (1, 2):
            expected = sum(cpu.get(gear+12*x+offset, 1) for x in ids[2:6] if x >= 0)
            require(cpu.get(OUT+4*(offset-1)) == expected, 'Armor total')
        bonus = [0]*6
        for item in ids:
            if item >= 0:
                packed = read(gear+12*item+4, 3)
                values = [v for x in packed for v in (x >> 4, x & 15)]
                bonus = [a+b for a, b in zip(bonus, values)]
        run('sum_bonuses', PARTY+32, PARTY+60)
        require(list(read(PARTY+60, 6)) == bonus, 'Bonus sum')
        effective = [min(40, a+b) for a, b in zip(base, bonus)]
        run('cap_bonuses', PARTY)
        require(list(read(PARTY+60, 6)) == [v-a for v, a in zip(effective, base)], 'Bonus cap')
        run('refresh', 0)
        require(list(read(PARTY+54, 6)) == effective, 'Effective stats')
        offsets = (84, 88, 90, 92)
        front = [cpu.get(PARTY+x, 2) for x in offsets]
        row = k % 2
        expected = [v*m//8 for v, m in zip(front, (7, 7, 9, 9))] if row else front
        run('row_scale', 0, row)
        require([cpu.get(PARTY+x, 2) for x in offsets] == expected, 'Row scaling')
        for j in range(6):
            cpu.put(PARTY + 0xbf0 + 2*j, 0 if j == 3*row else -1, 2)
        run('refresh_row', 0)
        require([cpu.get(PARTY+x, 2) for x in offsets] == expected, 'Formation refresh')
    # All subsets of the four special swords. Count distinct IDs, not quantities.
    for mask in range(16):
        for j, item in enumerate((25, 29, 56, 42)):
            cpu.put(bag + 2*order.index(item) + 1, 9 if mask & (1 << j) else 0, 1)
        run('sword_count', want=mask.bit_count())

    # Sparse parties, all seven equipment slots, optional list of wearers.
    for occupancy in range(16):
        for i in range(4):
            unit = PARTY + 124*i
            cpu.put(unit + 12, (occupancy >> i) & 1, 2)
            for j, (first, _) in enumerate(slots):
                cpu.put(unit + 32 + 2*j, first + (i % 2), 2)
        for item in [0, 64, 80, 96, 120, 144, 160, 240]:
            ids = [i for i in (0, 2) if item < 176 and occupancy & (1 << i)]
            require(not run('equipped_count', 0, item, want=len(ids)), 'Count-only gear write')
            writes = run('equipped_count', OUT, item, want=len(ids))
            expected = bytes(v for i in ids for v in (i, 0))
            require(writes == dict(enumerate(expected, OUT)), 'Wearer list')

    check_human_stats(cpu, run, gear)
    check_consumables(cpu, run)

    require(set(counts) == set(INVENTORY_ADDITIONS), 'Coverage')
    print(f'PASS - {sum(counts.values()):,} behavior cases across {len(counts)} additions.')


def check_human_stats(cpu, run, gear):
    def rounded(value, divisor):
        # The resident helper compares the remainder with floor(divisor / 2).
        q, r = divmod(value, divisor)
        return q + (r >= divisor // 2)

    def field(item, offset):
        return cpu.get(gear + 12*item + offset, 1) if item >= 0 else 0

    levels = [(1, [1]*6), (20, [15, 8, 21, 10, 12, 3]), (99, [40]*6), (255, [40]*6)]
    guns = [(-1, -1), (64, 80), (64, -1), (78, -1), (79, -1), (78, 95)]
    for kind, (level, stats), sword, (gun, ammo) in product(range(3), levels, [-1, 17], guns):
        cpu.put(PARTY+11, kind, 1)
        cpu.put(PARTY+30, level, 1)
        for j, stat in enumerate(stats):
            cpu.put(PARTY+54+j, stat, 1)
        armor = [96, 120, 144, 160] if sword >= 0 else [-1]*4
        for j, item in enumerate([sword, gun, *armor, ammo]):
            cpu.put(PARTY+32+2*j, item, 2)
        for offset in range(78, 98, 2):
            cpu.put(PARTY+offset, -1, 2)
        run('human_stats', PARTY)
        strength, intel, magic, vit, agi, luck = stats
        divisor, base = (5, 12) if kind == 1 else (4, 14)
        hp = rounded(rounded(strength, 2)+vit, divisor)*(level+1)+base
        mp = rounded(rounded(magic, 2)+intel, 8)*(level+4)+4 if kind else 0
        aim = rounded(strength, 4)+agi+rounded(luck, 4)
        power = field(gun, 1)+field(ammo, 1)
        accuracy = aim+field(gun, 2)
        if ammo < 0:
            if gun in (78, 79):
                accuracy = accuracy*7//8
            else:
                power = accuracy = 0
        expected = [
            min(hp, 999), min(mp, 999), 0, 0,
            strength+field(sword, 1) if sword >= 0 else 0,
            aim+field(sword, 2) if sword >= 0 else 0, power, accuracy,
            sum(field(x, 1) for x in armor)+rounded(vit+agi, 2),
            sum(field(x, 2) for x in armor)+agi+rounded(intel, 4)+rounded(luck, 4),
            magic+rounded(intel, 8), intel+rounded(magic, 8),
        ]
        actual = [cpu.get(PARTY+x, 2) for x in (24, 28, *range(78, 98, 2))]
        require(actual == expected, f'human_stats {actual} vs {expected}')


def check_consumables(cpu, run):
    for j, slot in enumerate((0, 1, -1, 3, -1, -1)):
        cpu.put(PARTY+0xbf0+2*j, slot, 2)
    cases = product([0, 1, 0x4000, 0x8000], [1, 96, 99, 103], [0, 28, 30],
                    ['magic_stone', 'bead', 'thermos'])
    for status, hp, mp, name in cases:
        for i in (0, 1, 3):
            unit = PARTY + 124*i
            for offset, value in [(14, status), (22, hp), (24, 99), (26, mp), (28, 30)]:
                cpu.put(unit+offset, value, 2)
        cpu.put(OUT+4, 1)
        cpu.put(OUT+12, 1)
        run(name, OUT)
        active = not (status & 0xc000) and (mp < 30 if name == 'thermos' else hp < 99)
        require(cpu.get(OUT+12) == int(active), name + ' use flag')
        for i in (0, 1, 3):
            unit = PARTY + 124*i
            health = hp
            if active and i == 1 and name != 'thermos':
                health = min(99, hp+24) if name == 'magic_stone' else 99
            mana = min(30, mp+5) if active and name == 'thermos' else mp
            require(cpu.get(unit+22, 2) == health and cpu.get(unit+26, 2) == mana, name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=DEFAULT)
    check(parser.parse_args().root)
