"""Compare the OV0 visual selector and formation entry with both original discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_610
from battle_cpu import BASE, PARTY, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY, POS

VISUAL, NAME, MONEY = 0x801252f6, 0x8010d654, PARTY+0xba0
TARGETS, STEP = 0x8010d7c8, DISPLAY+4100
EFFECTS = {3: 0, 7: 1, 11: 2, 15: 3, 78: 4, 79: 5, 80: 8, 81: 7,
           82: 4, 83: 2, 85: 1, 86: 0}
SUPPORT = {
    'combat': 'place_in_formation formation_alignment slot_alignment mark_in_formation '
              'write_position add_money command selected_skill',
    'growth': 'level record_id status',
    'decisions': 'adjust_alignment alignment_band',
    'encounters': 'flag two_groups',
    'battle_groups': 'battle_position enemy_side ranked_slot set_ranking_mode',
    'compendium': 'demon_text skill_text item_text',
    'turn_display': 'unit_name human_name insert_name effects_setting',
    'action_description': 'describe_action',
    'action_flow': 'execute_action',
    'hit_results': 'item_result',
    'inventory': 'item_field',
    'skill_dispatch': 'execute_skill',
    'skill_field': 'skill_61',
}
SERVICES = set("""
    prepare_message display_text display_alt insert_skill insert_item
    action_count interrupt_action rank_enemies
""".split())


class HelperMachine(PartyMachine):
    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected service {pc:08x}')
        name = self.hooks[pc]
        self.log.append((name, *r[4:7]))
        return int(name == 'action_count')


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [HelperMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_610.items()}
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

    # Check every possible halfword, including values that bypass the jump table.
    # A default case must perform no write, even when the current effect is nonzero.
    for bits in range(65536):
        skill = bits if bits < 32768 else bits-65536
        put(VISUAL, 0x5555)
        calls, writes = run('skill_visual', skill)
        expected = [(VISUAL, 2, EFFECTS[skill])] if skill in EFFECTS else []
        require(writes == expected, f'Effect write for skill {skill}')
        expect(VISUAL, EFFECTS.get(skill, 0x5555))

    put(CTX+52, DISPLAY, 4)
    put(WORK+6, 0)
    put(PARTY+4904, 0)
    put(DISPLAY+4236, 0)
    put(WORK+172, 1)
    for cmd, skill, flags in product((7, 11), range(96), (0, 4)):
        put(unit(0)+21, cmd, 1)
        put(unit(0)+102, skill, 1)
        put(unit(0)+14, flags)
        put(VISUAL, 0x5555)
        calls, _ = run('describe_action', CTX, 0, 0)
        enabled = not (flags and skill < 64)
        require(calls.count('skill_visual') == int(enabled), 'Skill visual routing')
        expect(VISUAL, EFFECTS.get(skill, 255) if enabled else 255)

    for item in range(176, 228):
        put(unit(0)+21, 8, 1)
        put(unit(0)+102, item, 1)
        effect = ref.get(units['inventory'][1]['other']+4*(item-176)+2, 1)
        calls, _ = run('describe_action', CTX, 0, 0)
        require(calls.count('skill_visual') == int(effect < 128), 'Item visual routing')
        expect(VISUAL, EFFECTS.get(effect, 255))

    def enter(actor, slot, target, mask, free, level, money, alignment, locked, through_caller=False):
        positions = [i+4 if mask & (1 << i) else -1 for i in range(6)]
        for i, value in enumerate(positions):
            put(POS+2*i, value)
        put(TARGETS+2*actor, target)
        put(DISPLAY+4134+2*actor, slot)
        put(unit(slot)+12, 0x8000)
        put(unit(slot)+16, 40+slot)
        put(unit(slot)+30, level, 1)
        put(unit(slot)+98, alignment)
        put(unit(actor)+14, 0)
        put(PARTY+0xe08+251//8, locked << 3, 1)
        for i, value in enumerate((12, 65523)):
            put(unit(i)+98, value)
        put(MONEY, money, 4)
        put(NAME, 0xdeadbeef, 4)
        if through_caller:
            put(STEP, 7 if free else 0)
            put(unit(actor)+21, 7 if free else 6, 1)
            put(unit(actor)+102, 61, 1)
            calls, _ = run('execute_action', CTX, actor)
            require(calls.count('result_name') == 1, 'Formation entry routing')
            if free:
                require('item_result' in calls and 'skill_61' in calls, 'Step 7 skill dispatch')
            else:
                require('describe_action' in calls, 'Step zero description')
            expect(STEP, 10 if free else 11)
            require([e[:2] for e in events('prepare_message')] == [(CTX, 233)], 'Entry message')
        else:
            calls, _ = run('result_name', CTX, actor, free)

        # When all six positions are filled, the original replaces the requested one.
        chosen = target
        scans = 0
        if positions[target] != -1:
            scans = 6
            if -1 in positions:
                chosen = positions.index(-1)
                scans = chosen+1
        require(calls.count('battle_position') == 1+scans, 'Formation search')
        positions[chosen] = slot
        for i, value in enumerate(positions):
            expect(POS+2*i, value)
        expect(unit(slot)+12, 0xc000)
        delta = 0 if locked else {0: -25, 2: 25}.get(alignment, 0)
        expect(unit(0)+98, max(0, 12+delta))
        expect(unit(1)+98, min(65535, 65523+delta))
        expect(MONEY, money if free else max(0, money-32*level), 4)
        require(calls.count('level') == calls.count('add_money') == int(not free), 'Entry cost')
        name = (PARTY+0xba8+18*slot if slot < 4 else
                ref.get(units['compendium'][1]['names']+4*(40+slot)))
        expect(NAME, name, 4)
        require(calls.count('insert_name') == 1+int(through_caller and not free), 'Entry name')

    for mask, target, free in product(range(64), range(6), (0, 1)):
        enter(target, 15, target, mask, free, 37, 8000, mask % 4, mask & 1)
    for level, free, alignment, locked in product((0, 1, 99, 255), (0, 1, -1), (0, 1, 2), (0, 1)):
        for money in (0, max(0, 32*level-1), 32*level, 32*level+1, 999999):
            enter(0, 10, 4, 0x35, free, level, money, alignment, locked)
    for actor, slot, mask, free in product((0, 1, 3), (2, 12, 15), (0, 1, 31, 63), (0, 1)):
        enter(actor, slot, 0, mask, free, 27, 5000, 1, 0, through_caller=True)
    expected = set(CHECKPOINT_610['action_helpers'][1])
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
