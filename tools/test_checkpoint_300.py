"""Run the 20 post-280 MIPS functions with the English and Japanese disc data."""
from collections import Counter
from itertools import product, permutations
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, MASK, PARTY, WORK
from build_matching import INDEXED_300, HELPERS_300, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from test_combat import Combat
from test_decisions import CTX, JUMPS, Decisions
from test_fusion import Overlay, MIX, cases
from verify import DEFAULT, load


def check(root, version):
    exe, data = load(root, version)
    units = matching_units()
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    counts = Counter()

    def install(cpu, overlay):
        # Keep the harness's original dependencies outside the selected object ranges.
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
                    require(end-start == len(body) and body == cpu.m[start-BASE:end-BASE], name)
                    cpu.entries[name] = start
                    for i, (word,) in enumerate(iter_unpack('<I', body)):
                        cpu.code[start + 4*i] = word
        return cpu

    def run(name, *args, rolls=(), want=None, **opts):
        m.stream, m.opt = iter(rolls), opts
        value, log, _ = m.run(name, *args)
        draws = tuple(x[1] for x in log if x[0] == 'draw')
        require(draws == rolls, f'{name}{args} draws {draws}, expected {rolls}')
        require(want is None or value == want & MASK, f'{name}{args} got {value}, expected {want}')
        counts[name] += 1

    m = install(Combat(exe, data, None, [], []), 0)
    enemy = PARTY + 16*124
    for mask in (0, 1, 0x4000, 0x8100, 0xffff, 0x12345):
        run('set_effect', mask)
        require(m.get(WORK+0xd4, 2) == mask & 65535, 'Effect width')
        run('get_effect', want=mask & 65535)

    for j, slot in enumerate((1, 0, 6, 8, -1, 7)):
        m.put(PARTY+0xbf0+2*j, slot, 2)
        if slot >= 0:
            m.put(PARTY+124*slot+14, 0x8000 if slot == 6 else 0, 2)
    for mode, rolls in product((0, -1, 1, 0x8000), ((0, 0, 0, 0), (9, 20, 23, 27), (255, 0, 0, 255))):
        m.put(WORK+0xd8, mode)
        run('rank_party', rolls=rolls if mode == 1 else ())
        order = [] if mode in (0, -1) else [1, 0, 8, 7]
        if mode == 1:
            scores = dict(zip(order, (*rolls[:2], *(x*3//4 for x in rolls[2:]))))
            order.sort(key=lambda i: -scores[i])
        require([m.get(WORK+0xac+4*j, 2) for j in range(len(order)+1)] == order+[65535], 'Rank order')

    for i in range(24):
        p = PARTY + 124*i
        m.put(p+12, int(i in (0, 16)), 2)
        m.put(p+14, 0, 2)
        m.put(p+58, 12, 1)
        m.put(p+59, 8, 1)
    for j in range(6):
        m.put(PARTY+0xbf0+2*j, -1 if j else 0, 2)
    for ident, flag, mode, dungeon, blocked, speed, second in product(
            (113, 270), (0, 256), (0, 0x8000), (0, 1), (0, 1), (5, 15, 16), (0, 9)):
        m.put(enemy+16, ident, 2)
        m.put(PARTY+58, speed, 1)
        m.put(WORK, flag, 2)
        m.put(WORK+2, mode, 2)
        rolls = ()
        if ident > 255 or flag:
            result = 0x145
        elif dungeon and blocked:
            result = 0x146
        elif mode:
            result = 0x144
        else:
            rolls = (3,) if speed > 15 else (3, second)
            result = 0x144 if speed > 15 or not second else 0x145
        # The matched mode reader now reads guest RAM directly.
        m.put(units['combat'][1]['dungeon_state'], dungeon, 1)
        run('escape_result', rolls=rolls, want=result, exit_blocked=blocked)

    for off, value in ((84, 40), (88, 45), (96, 31)):
        m.put(PARTY+off, value, 2)
    m.put(enemy+55, 25, 1)
    for mode, status, action, evade in product((0, -1, 1), (0, 16), (4, 5, 7, 8, 10, 11), (0, 40, 56, 130)):
        m.put(WORK+0xd8, mode)
        m.put(enemy+14, status, 2)
        m.put(PARTY+21, action, 1)
        m.put(enemy+92, evade, 2)
        gap = 25+2-31 if action in (7, 11) else evade-(40 if action in (4, 10) else 45)
        if mode != 1 or status or action == 8 or gap < -24:
            run('passes_accuracy', 0, 16, want=mode != 0)
        else:
            q = (gap+26)//4
            threshold = q*((q+1)//2)
            for roll in sorted({0, 255, max(0, min(255, threshold-1)), min(255, threshold)}):
                run('passes_accuracy', 0, 16, rolls=(roll,), want=roll >= threshold)

    m = install(Decisions(exe, data, None, [], []), 0)
    m.put(WORK+0x9e, 0, 2)
    m.put(CTX+16, JUMPS)
    m.put(CTX+100, 3)
    for i in range(8):
        m.put(JUMPS+2*i, 1000+i, 2)

    def branch(name, arg, dest, rolls=()):
        m.put(CTX+96, arg)
        m.put(CTX+136, 0)
        run(name, CTX, rolls=rolls)
        expected = 0 if dest is None else (1000+dest)*65537
        require(m.get(CTX+136) == expected, f'{name} selector {arg}, expected jump {dest}')

    for i in range(256):
        m.put(PARTY+0x128e, i, 2)
        run('phase_index', want=i//16)
        run('on_list', i, want=i in m.m[0xaca6c:0xaca78])
    for lock, value, delta in product((0, 1), (0, 10, 28672, 36864, 65535), (-25, 0, 100)):
        m.put(PARTY+0xe27, lock << 3, 1)
        m.put(PARTY+98, value, 2)
        expected = value if lock else min(65535, max(0, value+delta))
        run('adjust_alignment', 0, delta, want=int(expected >= 28672)+int(expected >= 36864))
        require(m.get(PARTY+98, 2) == expected, 'Alignment clamp')
    m.put(enemy+16, 113, 2)
    for match, lock, phase in product((-1, 4, 9, 15), (0, 1), range(16)):
        for i in range(4, 16):
            m.put(PARTY+124*i+12, int(i == match), 2)
            m.put(PARTY+124*i+16, 113, 2)
        m.put(PARTY+0x128e, phase*16, 2)
        m.put(PARTY+0xe27, lock << 3, 1)
        m.put(PARTY+98, 20, 2)
        m.put(PARTY+124+98, 900, 2)
        branch('roster_branch', 2, 3 if match >= 0 else None)
        expected = [0, 875] if match >= 0 and not lock else [20, 900]
        require([m.get(PARTY+124*i+98, 2) for i in (0, 1)] == expected, 'Roster penalty')
    for channel, selector, score, roll in product(range(2), range(3), range(32), range(8)):
        m.put(WORK+0xa4+4*channel, score, 2)
        base = ((6, 10, 14), (7, 13, 16))[channel][selector]
        threshold = base + roll%(8 if selector == 2 else 4)
        take = score <= threshold if channel else score < threshold
        branch(('gate_a', 'gate_b')[channel], selector, 3 if take else None, (roll,))
    for n, split, state in product(range(9), (0, 1), (0, 1, 0x70)):
        for i in range(8):
            m.put(enemy+124*i+12, int(i < n), 2)
            m.put(enemy+124*i+14, 0, 2)
        m.put(WORK+6, split, 2)
        m.put(PARTY+124+12, int(state != 1), 2)
        m.put(PARTY+124+14, state, 2)
        for selector, take in enumerate((state != 0, n >= (4 if split else 8), n == 1)):
            branch('formation_branch', selector, 3 if take else None)
    m.put(enemy+30, 2, 1)
    for ident, kind, level, profile, alignment in product(
            (113, 255, 256), (10, 11, 21), (1, 2, 7, 8), (0, 0x42, 0x50), (0, 255)):
        m.put(PARTY+30, level, 1)
        m.put(PARTY+98, 0, 2)
        m.put(enemy+98, alignment << 8, 2)
        m.put(enemy+16, ident, 2)
        m.put(enemy+18, kind, 2)
        m.put(WORK+0xa0, profile, 2)
        m.put(PARTY+0xe24, 8, 1)
        branch('opening', 2, 2 if ident >= 256 or kind < 11 else None)
        increase = profile < 80 and (level < 2 or alignment == 255)
        require(m.get(WORK+0xa0, 2) == profile+80*increase and not m.get(PARTY+0xe24, 1), 'Profile')
        for selector, take in enumerate((level < 2, level < 2, level < 8, kind == 21, False)):
            branch('level_branch', selector, 3 if take else None)
    for a, b in product((0, 4, 0x10, 0x8000), (0, 1, 4, 0x4000)):
        for i in range(8):
            p = enemy+124*i
            m.put(p+12, int(i < 3), 2)
            m.put(p+14, (a, b, 1)[i] if i < 3 else 0, 2)
            m.put(p+22, 100 if i == 0 else 50, 2)
            m.put(p+24, 100, 2)
        run('support_target', 42, want=18 if b & 0xc000 else 17)
        run('support_target', 47, want=16 if 0 < a < 0x4000 else 17 if 0 < b < 0x4000 else 18)

    # pair and triple still execute original instructions. Compare both the visible
    # result and all guest writes, including the input permutation, plus the RNG log.
    original = Overlay(exe, data, None)
    compiled = install(Overlay(exe, data, None), 2)

    def fusion(name, ids, args, bits=127, roll=98):
        outputs = []
        for cpu in (original, compiled):
            cpu.setup(ids, bits, roll)
            value, log, writes = cpu.run(name, *args)
            outputs.append((value if name == 'preview' else None, log, writes))
        require(outputs[0] == outputs[1], f'{name} {ids}, flags {bits}, roll {roll}')
        counts[name] += 1
        return compiled.get(MIX+16)

    records = compiled.get(BASE+0xb72a0)

    def key(ident):
        if ident < 0:
            return 10900
        record = records + ident*26
        return 100*compiled.get(record+6, 1) + abs(compiled.get(record, 1)-39)

    for ids in ((100, 113, 110), (1, -1, 113), (62, 63, 64), (113, 113, 1)):
        for perm in permutations(ids):
            fusion('order_three', perm, (MIX,))
            expected = [i & MASK for i in sorted(perm, key=key)]
            require([compiled.get(MIX+4*j) for j in range(3)] == expected, 'Fusion order')
    for element, other in product(range(62, 70), (6, 111, 113, 190)):
        for perm in permutations((element, other, 98)):
            fusion('one_element', perm, (MIX,))
        for second in range(element+1, 70):
            for perm in permutations((element, second, other)):
                fusion('two_elements', perm, (MIX,))
    for human, other, roll in product((175, 179), (41, 113, 150), range(32)):
        race = 23 if human == 175 else 24
        fusion('human', (human, other), (race, MIX), roll=roll)
    examples = {0: 12, 2: 255, 3: 34, 4: 245, 6: 236, 8: 245, 10: 139}
    for j, (ids, bits, roll) in enumerate(cases(True)):
        args = (*ids, -1, MIX) if len(ids) == 2 else (*ids, MIX)
        result = fusion('preview', ids, args, bits, roll)
        if j in examples:
            require(result == examples[j], f'Preview {ids}, got {result}')

    names = {n for u, ns in INDEXED_300.items() for n in (*ns, *HELPERS_300.get(u, ()))}
    require(set(counts) == names and len(names) == 20, str(set(counts) ^ names))
    for u, ns in INDEXED_300.items():
        print(u, sum(counts[n] for n in (*ns, *HELPERS_300.get(u, ()))))
    print(f'PASS - {version} {sum(counts.values()):,} behavior cases across {len(counts)} additions.')


if __name__ == '__main__':
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version)
