"""Exercise both skill tables with the original code and linked C on each disc."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_586
from battle_cpu import BASE, PARTY, WORK, MASK
from build_matching import SKILL_HANDLERS, matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine

CTX, DISPLAY, MSG = 0x80170000, 0x80171000, 0x80179000
PAIR, SKILLS, POS = 0x801252d8, 0x800a9554, PARTY+0xbf0
EFFECTS, FLAGS, AREA_MODE = PARTY+0x128c, PARTY+0xe08, 0x800fae41
SUPPORT = {
    'combat': 'group_effects add_group_effects mp_to_max mask_status add_status_bits fill_hp fill_mp '
              'hp_percent hp_delta fall remove_from_formation clear_formation_mark deactivate '
              'battle_flags add_battle_flags dungeon_mode adjust_count living_enemies count_live '
              'reinforce copy_unit set_effect skill_base physical_base command selected_skill '
              'attack_stage defense_stage magic_stage can_inflict set_skill get_effect',
    'battle_groups': 'group_living ranked_slot enemy_side',
    'growth': 'level set_level threshold set_xp record_id remember special_enemy status set_status '
              'formation mp max_mp set_mp set_hp eligible incapacitated',
    'compendium': 'skill_effect skill_power',
    'decisions': 'phase_index full_hp alignment_band',
    'inventory': 'magic magic_attack intelligence luck defense attack full_mp normalize_base_stat '
                 'change_base_stat clamp_stat present',
    'encounters': 'slot_group two_groups random_byte rounded_div party_effects add_party_effects '
                  'mask_party_effects flag clear_flag set_command',
    'party_state': 'location_1',
    'hit_results': 'item_result',
    'hit_resolution': 'resolve_hit',
}
SERVICES = set("""
    random15 current_area message_item set_message_fields prepare_text prepare_message
    display_alt refresh_groups result_name
""".split())


def unit(i):
    return PARTY+124*i


class Code(dict):
    """Record visits at real function addresses, including indirect calls."""
    def get(self, address, default=None):
        if address in self.symbols:
            self.calls.append(self.symbols[address])
        return super().get(address, default)


class SkillMachine(PartyMachine):
    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected service {pc:08x}')
        name = self.hooks[pc]
        self.log.append((name, *r[4:7]))
        return self.options.get(name, 0)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [SkillMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    options = {}
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_586.items()}
    selected.update({u: names.split() for u, names in SUPPORT.items()})
    hooks = {units[u][1][n]: n for u in selected for n in units[u][1] if n in SERVICES}
    require(set(hooks.values()) == SERVICES, str(SERVICES - set(hooks.values())))
    for cpu in pair:
        cpu.hooks, cpu.options = hooks, options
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

    def dispatch(i, special=False, result=1, message=-1):
        name, table = (('special_skill', 'special_handlers') if special
                       else ('execute_skill', 'skill_handlers'))
        calls = run(name, PAIR, i)
        expected = SKILL_HANDLERS[table][i if special else i-31]
        require(calls[:2] == [name, expected], f'Wrong handler for {table} {i}')
        slots.add((table, i))
        expect(PAIR+8, message, 4)
        expect(PAIR+12, result, 4)
        return calls

    def setup(slot, hp=25, mp=6, flags=0):
        p = unit(slot)
        for off, value in ((12, 0xc000), (14, flags), (16, slot+40), (22, hp), (24, 120),
                           (26, mp), (28, 32), (82, 12), (90, 6), (94, 5)):
            put(p+off, value)
        for off, value in ((30, 10), (55, 12), (56, 10), (59, 8)):
            put(p+off, value, 1)

    def reset(actor=0, target=1, draw=3):
        for cpu in pair:
            for a, size in [(PARTY, 5948), (WORK, 288), (DISPLAY, 4300), (PAIR, 36)]:
                cpu.m[a-BASE:a-BASE+size] = bytes(size)
        options.update(random15=draw, current_area=0)
        put(0x800b72b0, MSG, 4)
        put(MSG+20, -1)
        put(CTX+52, DISPLAY, 4)
        put(0x801252c0, CTX, 4)
        put(DISPLAY+0x1014, 4)
        put(AREA_MODE, 1, 1)
        for i in range(6):
            put(POS+2*i, -1)
        setup(actor)
        setup(target)
        put(PAIR, actor, 4)
        put(PAIR+4, target, 4)
        put(PAIR+8, 555, 4)
        put(PAIR+12, 666, 4)
        put(PAIR+24, 17, 4)

    # The ordinary entry returns before clearing the packet for IDs below 31.
    for i in (-1, 0, 30):
        reset()
        require(run('execute_skill', PAIR, i) == ['execute_skill'], 'Lower bound')
        expect(PAIR+8, 555, 4)
        expect(PAIR+12, 666, 4)
    for i in (61, 62, 63):
        reset()
        dispatch(i)

    for mp, maximum, caster in product((0, 3, 4, 31, 32), (0, 32), (0, 31)):
        reset()
        put(unit(0)+26, caster)
        put(unit(1)+26, mp)
        put(unit(1)+28, maximum)
        dispatch(31, result=int(bool(maximum)))
        amount = mp//4 if maximum else 0
        expect(unit(0)+26, min(caster+amount, 32))
        expect(unit(1)+26, mp-amount)
        expect(MSG+20, 41 if maximum else -1)

    # Enemy changes increment both columns, then clamp against column one.
    bounds = {1: (-4, 8), 2: (-4, 4), 3: (-4, 8), 4: (0, 8)}
    for i, slot, value in product(range(32, 39), (0, 16, 20), range(-5, 10)):
        down = i < 35
        actor, target = (2, slot) if down else (slot, 2)
        reset(actor, target)
        put(WORK+6, 1)
        stat = i-(31 if down else 34)
        base = WORK+120+6*stat
        for column in range(3):
            put(base+2*column, value+int(column == 2))
        lo, hi = bounds[stat]
        new = value+(-1 if down else 1)
        clamped = max(lo, min(new, hi))
        fail = new != clamped
        dispatch(i, result=int(not fail), message=150 if fail else -1)
        expect(base, clamped if slot < 16 else value)
        expect(base+2, clamped if slot >= 16 else value)
        expect(base+4, clamped+int(not fail) if slot >= 16 else value+1)
        expect(MSG+20, target+40 if down else -1)

    for actor, i, active in product((0, 16, 20), (39, 40, 41), (False, True)):
        reset(actor)
        put(WORK+6, 1)
        addr = WORK+120+2*(0 if actor == 0 else 1 if actor == 16 else 2)
        bit = {39: 4, 40: 1, 41: 2}[i]
        put(addr, bit if active else 0)
        msg = 203+2*(i-39)+int(actor >= 16)
        dispatch(i, result=int(not active), message=150 if active else msg)
        expect(addr, bit)

    # Target luck 8, caster magic 10 and intelligence 12 give a base of 20.
    for i, hp, status, draw in product((42, 43, 44), (0, 25, 119, 120), (0, 0x4000), (0, 7, 8)):
        reset(draw=draw)
        setup(1, hp=hp, flags=status)
        success = not status and hp < 120
        dispatch(i, result=int(success))
        amount = 999 if i == 44 else (20 if i == 42 else 80)+(draw & 7)
        expect(unit(1)+22, min(120, hp+amount) if success else hp)
        require(len(events('random15')) == int(success and i != 44), 'Healing draw')
        expect(MSG+20, 41 if not status else -1)

    for i, status in product((47, 49, 50, 51), (0, 8, 10, 0x4008, 0x8008)):
        reset()
        put(SKILLS+6*i+4, 8)
        put(unit(1)+14, status)
        success = status in (8, 10)
        dispatch(i, result=int(success))
        expect(unit(1)+14, status & ~8 if success else status)

    for actor, i, mask in product((0, 16), (45, 46, 48, 54), range(16)):
        reset(actor, actor)
        put(SKILLS+6*47+4, 8)
        for j in range(4):
            slot = actor+j
            setup(slot, hp=25 if mask & (1 << j) else 120, mp=32,
                  flags=8 if mask & (1 << j) else 0)
            if actor == 0:
                put(POS+2*j, slot)
        setup(actor+4, flags=0x4008)
        if actor == 0:
            put(POS+8, 4)
        sacrificed = i == 54 and mask
        dispatch(i, result=int(bool(mask)), message=217+int(actor >= 16) if sacrificed else -1)
        for j in range(4):
            slot = actor+j
            hp = 25 if mask & (1 << j) else 120
            flags = 8 if hp < 120 else 0
            if i in (45, 46):
                hp = min(120, hp+(23 if i == 45 else 83))
            elif i == 48:
                flags = 0
            elif sacrificed:
                hp = 0 if slot == actor else 120
                if slot == actor:
                    flags |= 0x4000
            expect(unit(slot)+22, hp)
            expect(unit(slot)+14, flags)
            expect(unit(slot)+26, 0 if sacrificed and slot == actor else 32)
        expect(unit(actor+4)+22, 25)
        expect(unit(actor+4)+14, 0x4008)
        expect(PAIR+4, actor, 4)
    reset(4, 1)
    put(POS, 4)
    put(POS+2, 1)
    setup(4, hp=120, mp=32)
    setup(1, hp=120, mp=31)
    dispatch(54, message=217)
    expect(POS, -1)
    expect(unit(1)+26, 32)
    expect(unit(4)+14, 0x4000)

    for i, target, status, draw in product((52, 53), (1, 4, 16), (0, 0x4000, 0x8000, 0xc000),
                                            (0, 1, 32, 63, 64)):
        reset(0, target, draw)
        setup(target, hp=0, flags=status | 0x108)
        put(POS, target)
        valid = status == 0x4000 if i == 52 else bool(status)
        roll = valid and (i == 52 or bool(status & 0x8000))
        fail = roll and not draw % (32 if i == 52 else 64)
        msg = -1 if not valid else 149 if fail else 229+int(target >= 16)
        dispatch(i, result=int(valid), message=msg)
        require(len(events('random15')) == int(roll), 'Revival draw')
        expect(unit(target)+22, 0 if not valid or fail else 30 if i == 52 else 120)
        expect(unit(target)+14, (status | 0x108 | (0x8000 if fail else 0))
               if not valid or fail else 0x100)
        removed = i == 53 and target == 4 and fail
        expect(POS, -1 if removed else target)
        expect(unit(target)+12, 0 if removed else 0xc000)
    for record in (31, 32, 33, 34, 35, 139, 140):
        reset(0, 4, 0)
        put(POS, 4)
        put(unit(4)+16, record)
        put(unit(4)+14, 0x8000)
        dispatch(53, message=149)
        expect(POS, 4 if record in (32, 33, 34, 139) else -1)

    for mp, status in product((0, 27, 32), (0, 0x4000)):
        reset()
        setup(1, mp=mp, flags=status)
        success = not status and mp < 32
        dispatch(55, result=int(success))
        expect(unit(1)+26, min(32, mp+10) if success else mp)
        expect(MSG+20, 40 if success else -1)

    for mode, phase in product((0, 1), (0, 1, 15)):
        reset()
        put(AREA_MODE, mode, 1)
        put(PARTY+0x128e, phase << 4)
        dispatch(56, result=int(bool(mode and phase)))
        expect(EFFECTS, 256 if mode and phase else 0)

    # Exit clears flag 12 before checking flag 230. Return checks both first.
    for i, area, valid, unlock, lock in product((57, 58), (1, 13, 15, 16, 20, 57, 65),
                                               (False, True), (0, 1), (0, 1)):
        reset()
        options['current_area'] = area
        put(EFFECTS, 0x81)
        put(PARTY+0x12cc+20, 1 if valid else -1, 4)
        put(FLAGS+1, 16, 1)
        put(FLAGS+11, unlock << 4, 1)
        put(FLAGS+28, lock << 6, 1)
        put(FLAGS+31, 128, 1)
        allowed = ((i == 57 or valid) and area not in (16, 20, 57) and (area != 13 or i == 58)
                   and (area != 15 or unlock))
        success = allowed and not lock
        dispatch(i, result=int(success))
        expect(FLAGS+1, 0 if success or (i == 57 and allowed) else 16, 1)
        expect(FLAGS+31, 0 if success else 128, 1)
        expect(EFFECTS, 1 if success else 0x81)
    for i in (57, 58):
        reset()
        put(AREA_MODE, 0, 1)
        dispatch(i, result=0)
        require(not events('current_area'), 'Field mode')
    for blocked in (0, 1):
        reset()
        put(WORK, blocked << 8)
        dispatch(59, result=1-blocked)
        expect(WORK, 256 if blocked else 0x2000)
        put(EFFECTS, blocked << 7)
        dispatch(60, message=150 if blocked else -1)
        expect(EFFECTS, 128)

    # Three special indices share level drain. Exercise independent protection,
    # level, XP and stat expectations, including ties for the highest stat.
    for index, alignment, effects, level in product(range(3), (0, 120, 160), (0, 4, 8, 12), (1, 10)):
        reset(16, 0)
        put(unit(0)+98, alignment << 8)
        put(unit(0)+14, 0x1000)
        put(unit(0)+30, level, 1)
        put(EFFECTS, effects)
        stats = [12, 14, 22, 22, 15, 8]
        for j, value in enumerate(stats):
            put(unit(0)+48+j, value, 1)
        used = 4 if effects & 4 and alignment == 160 else 8 if effects & 8 and not alignment else 0
        drain = level > 1 and not used
        dispatch(index, True, message=312 if used else 281 if drain else -1)
        expect(EFFECTS, effects & ~used)
        expect(unit(0)+30, level-int(drain), 1)
        expect(unit(0), ref.get(0x800aca78+4*(level-2)) if drain else 0, 4)
        expect(WORK+212, 65535 if drain else 0)
        for j, value in enumerate(stats):
            expect(unit(0)+48+j, value-int(drain and j == 2), 1)
        require([e[0] for e in events('message_item')] == ({0: [], 4: [219], 8: [220]}[used]),
                'Level protection')

    for target, barrier, special, flags in product((1, 4, 16), (0, 4), (0, 1), (0, 0x2000)):
        reset(0, target)
        put(unit(16)+16, 256*special)
        put(unit(target)+14, flags)
        put(WORK+(120 if target < 16 else 122), barrier)
        msg = 340 if target < 16 else 339
        dispatch(0, True, message=msg if barrier else 281 if flags and target < 4 else -1)
        added = not barrier and not flags and (target < 4 or not special)
        expect(unit(target)+14, 0x1000 if added else flags)

    for target in (1, 16):
        reset(0, target)
        dispatch(3, True)
        expect(WORK+138+(2 if target >= 16 else 0), -1)
        for barrier, damage in product((0, 4), (1, 17, 130)):
            reset(0, target)
            put(WORK+(120 if target < 16 else 122), barrier)
            put(PAIR+24, damage, 4)
            dispatch(4, True, message=(340 if target < 16 else 339) if barrier else -1)
            expect(unit(0)+22, 25 if barrier else min(120, 25+damage))
    for i, actor in product((5, 6), (0, 16)):
        reset(actor, 1)
        bit = 8 if i == 5 else 16
        dispatch(i, True)
        expect(WORK+(120 if actor == 0 else 122), bit)
        dispatch(i, True, result=0, message=150)
    reset(16, 1)
    dispatch(7, True)
    expect(unit(16)+21, 9, 1)
    for others in (0, 1):
        reset(16, 1)
        if others:
            setup(17)
        dispatch(8, True)
        expect(unit(16)+12, 0)
        expect(unit(16)+14, 0x4000)
        expect(DISPLAY+0x1014, 3)
        expect(WORK, 0 if others else 0x200)

    # The caller passes slot bases 16 or 20, while group_living selects the
    # second group only for argument 1. Reinforce uses the actual source slot.
    for actor, split, first_count, draw in product((0, 16, 20), (0, 1), (1, 3, 4), (0, 1, 8, 15)):
        reset(actor, 1, draw)
        put(WORK+6, split)
        for j in range(first_count):
            setup(16+j)
        added = actor >= 16 and bool(draw & 7) and (not split or first_count < 4)
        dispatch(9, True, result=int(added), message=313 if added else 284)
        expect(DISPLAY+0x1014, 4+int(added))
        require(len(events('random15')) == int(actor >= 16), 'Ally draw')
        if added:
            base = 20 if split and actor == 20 else 16
            dest = 21 if base == 20 else 16+first_count
            if dest == actor:
                dest += 1
            expect(unit(dest)+16, base+40)
            expect(unit(dest)+22, 120)
            expect(unit(dest)+26, 32)
            expect(MSG+20, actor+40)
    reset(16, 1)
    for j in range(8):
        setup(16+j)
    dispatch(9, True, result=0, message=284)
    expect(DISPLAY+0x1014, 4)

    # Enter through the two existing OV0 callers with the real dispatchers linked.
    for skill in (31, 32, 42, 44, 47, 52, 55, 61):
        reset()
        put(unit(0)+21, 7, 1)
        put(unit(0)+102, skill, 1)
        put(SKILLS+6*skill+2, 128, 1)
        put(WORK+172, 1)
        put(0x8010d7c8, 1)
        calls = run('item_result', CTX, 0)
        require('execute_skill' in calls and SKILL_HANDLERS['skill_handlers'][skill-31] in calls,
                'Step 7 dispatch')
        expect(DISPLAY+4100, 10)
        if skill == 42:
            expect(unit(1)+22, 48)
        if skill == 61:
            require(events('prepare_message')[0][1] == 233, 'Caller message')
    for index, skill in enumerate((75, 76, 77, 81, 84, 85, 86, 115, 116, 117)):
        reset(16, 1, 255)
        put(unit(16)+21, 11, 1)
        put(unit(16)+102, skill, 1)
        put(SKILLS+6*skill+1, 10, 1)
        put(SKILLS+6*skill+4, 0)
        put(DISPLAY+4100, 5)
        put(DISPLAY+4102, 2)
        put(WORK+172, 1)
        calls = run('resolve_hit', CTX, 16)
        require('skill_base' in calls and 'special_skill' in calls and
                SKILL_HANDLERS['special_handlers'][index] in calls, 'Step 5 dispatch')
        expect(PAIR+24, 7 if index == 4 else 65535, 4)
        expect(DISPLAY+4100, 5 if index == 4 else 11)
        if index == 4:
            expect(unit(16)+22, 32)
            expect(DISPLAY+4102, 4)
        require(bool(events('refresh_groups')) == (skill in (116, 117)), 'Special group refresh')
    expected = {n for _, f in CHECKPOINT_586.values() for n in f}
    require(expected <= visited, f'Missing skill entries {expected - visited}')
    require(len(slots) == 43, 'Missing dispatch slots')

    require(ref.m == linked.m, 'Final memory')
    expected = {n for _, f in CHECKPOINT_586.values() for n in f}
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(slots)} slots, {len(visited & expected)} new entries')
if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
