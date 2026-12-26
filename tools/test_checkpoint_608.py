"""Check the action description and all seven party item wrappers on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_608
from battle_cpu import BASE, PARTY, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY, PAIR, POS, EFFECTS

STEP, ANIM, CUE = DISPLAY+4100, DISPLAY+4124, DISPLAY+4128
X, VISUAL = 0x801252f4, 0x801252f6
SUPPORT = {
    'combat': 'command selected_skill count_live fall remove_from_formation clear_formation_mark mask_status',
    'growth': 'status eligible incapacitated',
    'inventory': 'get_gear item_field present',
    'encounters': 'two_groups party_effects add_party_effects',
    'battle_groups': 'enemy_side group_living fallback_group group_slot enemy_group set_ranking_mode',
    'turn_display': 'effects_setting',
    'action_flow': 'execute_action',
    'item_execution': 'execute_item',
    'item_effects': 'party_item_effect',
}
SERVICES = set("""
    unit_name insert_name item_text insert_item skill_text insert_skill skill_visual result_name
    prepare_message display_text action_count interrupt_action rank_party rank_enemies
""".split())


class ActionMachine(PartyMachine):
    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected service {pc:08x}')
        name = self.hooks[pc]
        self.log.append((name, *r[4:7]))
        if name in ('unit_name', 'skill_text', 'item_text'):
            return 0x80180000 + 32*r[4]
        return int(name == 'action_count')


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [ActionMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_608.items()}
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
    visited, slots = set(), set()

    def run(name, *args):
        for cpu in pair:
            cpu.code.calls = []
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Execution mismatch {name}{args}')
        calls = ref.code.calls
        require(calls == linked.code.calls, 'Call order')
        visited.update(calls)
        counts[name] += 1
        return calls

    def events(name):
        return [e[1:] for e in ref.log if e[0] == name]

    # Direct command calls can supply either side. Step zero computes it from actor and status.
    put(CTX+52, DISPLAY, 4)
    def describe(cmd, actor=0, choice=0, side=0, flags=0, setting=0, groups=3, target=0, step_zero=False):
        for slot, bit in ((16, 1), (20, 2)):
            put(unit(slot)+12, 0x8000 if groups & bit else 0)
            put(unit(slot)+14, 0)
        put(WORK+6, int(groups != 0))
        put(WORK+224+4*actor, 16+4*target, 4)
        put(PARTY+4904, setting)
        put(POS, actor)
        put(unit(actor)+14, flags)
        put(unit(actor)+21, cmd, 1)
        put(unit(actor)+102, choice, 1)
        put(unit(actor)+32, 3)
        put(unit(actor)+34, 48)
        for a in (ANIM, ANIM+2, CUE, VISUAL, X):
            put(a, 0x4444)
        put(STEP, 0)
        own = int(actor >= 16)
        if step_zero:
            side = own ^ int(bool(flags & 128))
            calls = run('execute_action', CTX, actor)
            require('describe_action' in calls, 'Step zero bypassed description')
            require(len(events('rank_party' if side else 'rank_enemies')) == 1, 'Ranking path')
        else:
            calls = run('describe_action', CTX, actor, side)

        anim = cue = 255
        visual = []
        message = {4: 361, 5: 360, 6: 233, 7: 145, 8: 124, 9: 371, 10: 331, 11: 145, 12: 356}[cmd]
        skill = cmd in (7, 11)
        if cmd in (4, 5, 10):
            gear = {4: 3, 5: 48, 10: 0}[cmd]
            if cmd != 10:
                anim = ref.get(0x80125050+2*gear, 1)
            cue = ref.get(0x80125051+2*gear, 1)
        if skill or cmd == 8:
            effect = choice
            if cmd == 8:
                table = units['inventory'][1]['other']
                effect = ref.get(table+4*(choice-176)+2, 1)
                require('item_field' in calls, 'Missing item lookup')
            elif choice >= 64:
                message = ref.get(0x80125124+2*(choice-64), 2)
            if 32 <= effect <= 55 or (cmd == 8 and choice < 189):
                side = own
            if effect >= 128:
                require(effect <= 153, 'Invalid item effect')
                addr = 0x801250f0+2*(effect-128)
                anim, cue = ref.get(addr, 1), ref.get(addr+1, 1)
            else:
                addr = 0x80124eec+3*effect
                cue = ref.get(addr+2, 1)
                if not (skill and choice < 64 and flags & 4):
                    anim = ref.get(addr+side, 1)
                    visual = [effect]
        center = skill and 32 <= choice <= 34 and groups == 3 and actor < 16
        if not groups or center:
            x = 160
        elif actor >= 16:
            x = 115 if actor < 20 else 205
        else:
            x = 205 if (groups == 2 or (groups == 3 and target)) else 115
        expect(X, x)
        expect(VISUAL, 255)
        expect(ANIM, 255 if setting == 1 else anim)
        expect(ANIM+2, 255)
        expect(CUE, cue)
        expect(STEP, 11 if cmd in (6, 9, 12) else 1)
        require([e[:2] for e in events('prepare_message')] == [(CTX, message)], f'Message {cmd}')
        require([e[0] for e in events('skill_visual')] == visual, 'Visual selection')
        require([e[0] for e in events('unit_name')] == [actor]*(1+(cmd == 12)), 'Actor name')
        require([e[0] for e in events('insert_name')] == [0x80180000+32*actor]*(1+(cmd == 12)), 'Name')
        for kind, active in (('item', cmd == 8), ('skill', skill and choice < 64)):
            require([e[0] for e in events(kind+'_text')] == [choice]*active, kind+' lookup')
            require([e[0] for e in events('insert_'+kind)] == [0x80180000+32*choice]*active, kind+' name')
        require(events('result_name') == ([(CTX, actor, 0)] if cmd == 6 else []), 'Result name')
        if cmd == 12:
            expect(POS, -1)
            expect(unit(actor)+14, flags & 0xf000)
        order = [e[0] for e in ref.log if e[0] in ('prepare_message', 'display_text')]
        require(order == ['display_text']*skill + ['prepare_message', 'display_text'], 'Display order')
        require(all(e[:2] == (CTX, 1) for e in events('display_text')), 'Display mode')

    for cmd, actor, flags in product(range(4, 13), (0, 15, 16, 19, 20, 23), (0, 128)):
        describe(cmd, actor, 214 if cmd == 8 else 33, flags=flags, step_zero=True)
    for cmd, choice, flags, side in product((7, 11), range(96), (0, 4), range(2)):
        describe(cmd, choice=choice, flags=flags, side=side)
    for groups, target, setting, choice in product(range(4), range(2), (0, 1, 2), (31, 32, 34, 35)):
        describe(7, choice=choice, groups=groups, target=target, setting=setting)
    for item, side, actor in product(range(176, 228), range(2), (0, 20)):
        describe(8, actor, item, side)

    # Exercise all low-byte combinations, preserving unrelated high bits.
    for i, item in enumerate((214, 218, 219, 220, 221, 222, 224)):
        for low in range(256):
            mask = 1 << i
            put(EFFECTS, 0xa500 | low)
            for offset in range(0, 28, 4):
                put(PAIR+offset, 1000+offset, 4)
            calls = run('execute_item', PAIR, item)
            expected = ['execute_item', 'item_field', f'party_item_{item}', 'party_item_effect', 'party_effects']
            if not low & mask:
                expected.append('add_party_effects')
            require(calls == expected, f'Wrapper dispatch {item}')
            expect(EFFECTS, 0xa500 | low | mask)
            expect(PAIR+8, 150 if low & mask else 303+i, 4)
            expect(PAIR+12, 1, 4)
            expect(PAIR+16, 16+i, 4)
            for offset in (0, 4, 20, 24):
                expect(PAIR+offset, 1000+offset, 4)
    expected = {n for _, f in CHECKPOINT_608.values() for n in f}
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(visited & expected)} new entries', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
