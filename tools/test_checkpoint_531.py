"""Compare each hit phase, its shared packet and the outer dispatch on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_531
from battle_cpu import BASE, PARTY, WORK, MASK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine

CTX, DISPLAY, RECORDS = 0x80170000, 0x80171000, 0x80175000
STEP, PHASE, INDEX = DISPLAY+4100, DISPLAY+4102, DISPLAY+4236
PAIR, ONLY, EFFECT = 0x801252d8, 0x801252f8, WORK+212
DAMAGE, SKILLS, ITEMS = PAIR+24, 0x800a9554, 0x800a8ef4
AFFINITIES, TARGETS, PARTY_EFFECTS = 0x800a9034, 0x8010d7c8, PARTY+0x128c
SUPPORT = {
    'action_flow': 'execute_action',
    'battle_actions': 'attack_column block_action',
    'battle_display': 'reflect_effect',
    'battle_groups': 'enemy_side enemy_group ranked_slot ranking_mode',
    'battle_round': 'consume_protection',
    'combat': 'command selected_skill set_skill battle_mode find_position get_effect set_effect '
              'raw_hp_delta hp_delta scale_effect add_status_bits mask_status passes_accuracy physical_base '
              'attack_stage defense_stage group_effects resolve_affinity affinity_nibble magic_stage '
              'skill_base status_attempt can_inflict',
    'growth': 'record_id hp set_hp mp set_mp max_mp maximum_hp special_enemy status incapacitated '
              'remember set_status defeat formation',
    'compendium': 'skill_cost skill_power skill_effect skill_affinity affinity_row',
    'inventory': 'attack defense accuracy evasion get_gear intelligence magic_attack',
    'encounters': 'slot_group two_groups party_effects mask_party_effects random_byte rounded_div',
    'decisions': 'alignment_band',
    'party_state': 'set_party_effects',
}
SERVICES = set("""
    flash_group flash_position play_cue insert_amount insert_name prepare_message display_alt unit_name
    prepare_text item_field execute_skill execute_item set_message_fields message_item refresh_groups
    result_name random_opponent change_count random15 special_skill mark_enemy_display
""".split())


def unit(i):
    return PARTY+124*i


class HitMachine(PartyMachine):
    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected call {pc:08x}')
        name = self.hooks[pc]
        a, b, c = r[4:7]
        self.log.append((name, a, b, c))
        if name == 'item_field':
            require(b in (7, 12), f'Unexpected field {b}')
            self.put(c, self.options['mapped'] if b == 12 else 0)
        if name in ('execute_skill', 'execute_item', 'special_skill'):
            require(a == PAIR, 'Packet address')
            self.put(a+8, self.options['message'])
            self.put(a+12, self.options['success'])
        if name == 'unit_name':
            return 0x80180000+32*a
        return self.options.get(name, 0)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [HitMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    options = {}
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_531.items()}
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

    def run(name, *args):
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Execution mismatch {name}{args}')
        counts[name] += 1

    def events(name):
        return [e[1:] for e in ref.log if e[0] == name]

    def messages(*ids):
        actual = [e[1] for e in events('prepare_message')]
        require(actual == list(ids), f'Messages {actual} expected {ids}')
        require(len(events('display_alt')) == len(ids) + len(events('prepare_text')), 'Display count')

    def reset(actor=0, target=16, command=4, skill=1, index=0):
        for cpu in pair:
            for a, size in [(PARTY, 5948), (WORK, 288), (DISPLAY, 4300), (PAIR, 36)]:
                cpu.m[a-BASE:a-BASE+size] = bytes(size)
        options.update(mapped=1, random15=255, random_opponent=target, message=-1, success=1)
        put(CTX+52, DISPLAY, 4)
        put(DISPLAY+4, 0x80182000, 4)
        put(DISPLAY+8, 0x80183000, 4)
        put(0x800b72a0, RECORDS, 4)
        put(0x800b72b0, 0x80179000, 4)
        put(0x80179000+20, -1)
        put(WORK+216, -1, 4)
        put(WORK+172+4*index, target)
        put(INDEX, index)
        put(STEP, 3)
        put(PHASE, 99)
        put(PAIR, actor, 4)
        put(PAIR+4, target, 4)
        put(PAIR+8, -1, 4)
        put(PAIR+12, 1, 4)
        put(0x801252ca, 99)
        for i in (actor, target):
            put(unit(i)+22, 50)
            put(unit(i)+24, 60)
            put(unit(i)+26, 9)
            put(unit(i)+55, 10, 1)
            put(unit(i)+82, 12)
            put(unit(i)+90, 6)
            put(unit(i)+94, 5)
            for j in range(2, 6):
                put(unit(i)+32+2*j, -1)
        put(unit(actor)+21, command, 1)
        put(unit(actor)+102, skill, 1)
        put(AFFINITIES, 0x88, 1)
        put(PARTY+0xbf0+4, target)
        put(TARGETS+actor*2, 3)
        put(WORK+6, 1)

    def skill_data(i, power=10, effect=0):
        put(SKILLS+i*6, 0, 1)
        put(SKILLS+i*6+1, power, 1)
        put(SKILLS+i*6+3, 4, 1)
        put(SKILLS+i*6+4, effect)

    # First target pays once. Sealing overrides the low-MP message even after a debit.
    skill_data(1)
    for actor, index, mp, sealed in product((0, 16), (0, 1), (3, 4, 9), (0, 4)):
        reset(actor, 1, 7, 1, index)
        put(unit(actor)+26, mp)
        put(unit(actor)+14, sealed)
        run('start_hit', CTX, actor)
        charge = actor < 16 and index == 0
        low = charge and mp < 4
        expect(unit(actor)+26, mp-4 if charge and not low else mp)
        expect(STEP, 11 if low or sealed else 5)
        expect(PHASE, 99 if low or sealed else 0)
        require(bool(events('prepare_text')) == bool(sealed), 'Sealing')
        messages(*([151] if low and not sealed else []))

    for index, mapped in product((0, 1), (0, 30, 31, 63, 64, 127, 128, 255)):
        reset(0, 16, 8, 202, index)
        options['mapped'] = mapped
        run('start_hit', CTX, 0)
        step = 8 if mapped >= 128 else 7 if 31 <= mapped <= 63 else 5
        expect(STEP, step)
        expect(PHASE, 0 if step == 5 else 99)
        require([x[:2] for x in events('change_count')] == ([(202, MASK)] if not index else []),
                'Inventory charge')

    # Accuracy with zero stat difference has threshold 6 * 3.
    for actor, mode, draw in product((0, 16), (0, 1), (17, 18)):
        reset(actor, 2)
        put(WORK+216, mode, 4)
        options['random15'] = draw
        run('start_hit', CTX, actor)
        hit = mode and draw >= 18
        expect(STEP, 5 if hit else 10)
        require(len(events('random_opponent')) == (not mode), 'Random target')
        require(len(events('random15')) == mode, 'Accuracy draw')
        messages(*([] if hit else [332+int(actor >= 16)]))

    # Classify the boundaries with the real ranked target and fresh packet.
    for cmd, skill in product((4, 5, 7, 8, 10, 11), (20, 21, 30, 31, 63, 64, 72, 73)):
        reset(2, 20, cmd, skill, 1)
        options['mapped'] = skill
        put(STEP, 5)
        put(PHASE, 0)
        put(PAIR, -1, 4)
        put(PAIR+4, -1, 4)
        put(DAMAGE, 500, 4)
        put(EFFECT, 0xffff)
        run('resolve_hit', CTX, 2)
        phase = 1 if cmd in (4, 5, 10) else 3 if 21 <= skill <= 30 or 64 <= skill <= 72 else 2
        expect(PHASE, phase)
        expect(ONLY, int(phase == 3))
        expect(STEP, 5)
        expect(PAIR, 2, 4)
        expect(PAIR+4, 20, 4)
        expect(PAIR+12, 1, 4)
        expect(DAMAGE, 0, 4)
        expect(EFFECT, 0)
        expect(0x801252ca, 0)

    # Defense quarters damage with a floor of one, except in mode 0xc000.
    # The displayed number precedes the overkill correction to the packet.
    for target, split, guard, mode, amount in product(
            (2, 16, 20), (0, 1), (0, 9), (0, 0xc000), (-30, -1, 0, 1, 3, 4, 49, 50, 51, 240)):
        reset(0, target)
        put(unit(target)+21, guard, 1)
        put(WORK+2, mode)
        put(WORK+6, split)
        put(DAMAGE, amount, 4)
        run('apply_damage', CTX)
        pending = max(1, amount//4) if guard and not mode else amount
        expect(DAMAGE, min(50, pending), 4)
        expect(unit(target)+22, min(60, max(0, 50-pending)))
        require(events('insert_amount')[0][0] == pending & MASK, 'Displayed damage')
        expect(DISPLAY+4128, 80 if target >= 16 else 79)
        if target >= 16:
            group = 0x80183000 if split and target >= 20 else 0x80182000
            require(events('flash_group')[0][:2] == (group, 0xffffff), 'Group highlight')
        else:
            require(events('flash_position')[0][:2] == (2, 0x404040), 'Party highlight')
        messages(335 if target >= 16 else 334)

    for target, special, effect in product((2, 16), (0, 1), (0, 4, 0x4000, 0x8000, 0xffff)):
        reset(0, target)
        put(unit(16)+16, 256*special)
        put(unit(target)+21, 9, 1)
        put(ONLY, 1)
        put(EFFECT, effect)
        put(DAMAGE, 17, 4)
        run('apply_damage', CTX)
        lethal = effect in (0x4000, 0x8000)
        immune = special and target == 16
        killed = lethal and not immune
        expect(unit(target)+22, 0 if killed else 50)
        expect(DAMAGE, 50 if killed else 17 if lethal else 0, 4)
        require(bool(events('play_cue')) == killed, 'Lethal effect cue')
        messages(*([334+int(target >= 16)] if killed else []))

    # Switch table order differs from bit order. Check all 32 side/message pairs.
    for side, bit in product((0, 1), range(16)):
        reset(0, 16 if side else 2)
        put(EFFECT, 1 << bit)
        row = 0 if bit == 15 else 15 if bit == 14 else 14-bit
        run('describe_status', CTX, 0)
        messages(ref.get(0x80125190+4*row+2*side, 2))

    # Use the compiled attack, stage scaling, defense, block, affinity and HP routines.
    # Power 12 gives 12*(4+3)/6-1 = 13 before affinity.
    for code in range(16):
        reset()
        put(AFFINITIES, code << 4, 1)
        for phase in (0, 1, 4, 5):
            run('execute_action', CTX, 0)
            expect(STEP, 5)
            expect(PHASE, phase)
        expect(DAMAGE, 13, 4)
        run('execute_action', CTX, 0)
        amount = (13*code//8 if code <= 8 else 13*(code-6)//2 if code <= 12
                  else 6 if code == 13 else 13)
        reflected = code in (13, 14)
        expect(DAMAGE, amount, 4)
        expect(PAIR+4, 0 if reflected else 16, 4)
        expect(PHASE, 9 if code in (0, 15) else 10)
        messages(*([367] if reflected else []))
        run('execute_action', CTX, 0)
        expect(PHASE, 7)
        expect(unit(0)+22, 50-amount if reflected else 50)
        expect(unit(16)+22, 63 if code == 15 else 50 if reflected else 50-amount)
        messages(339 if code in (0, 15) else 334 if reflected else 335)
        run('execute_action', CTX, 0)
        expect(STEP, 10)

    # A barrier redirects the unscaled hit. Zero power takes the no-damage path.
    for power, barrier in product((0, 12), (0, 2)):
        reset()
        put(unit(0)+82, power)
        put(WORK+122, barrier)
        for _ in range(3):
            run('execute_action', CTX, 0)
        expect(PHASE, 4 if power else 8)
        run('execute_action', CTX, 0)
        if not power:
            messages(337)
            expect(PHASE, 7)
        elif barrier:
            messages(367)
            expect(PAIR+4, 0, 4)
            expect(PHASE, 10)
        else:
            expect(PHASE, 5)

    # Enemy attack against a human, including the real protection and defeat handlers.
    for protected in (0, 8):
        reset(16, 1, 10)
        put(unit(1)+22, 7)
        put(PARTY_EFFECTS, protected)
        for phase in (0, 1, 4, 5, 10, 7):
            run('execute_action', CTX, 16)
            expect(PHASE, phase)
        expect(unit(1)+22, 0)
        expect(DAMAGE, 7, 4)
        run('execute_action', CTX, 16)
        expect(STEP, 9)
        run('execute_action', CTX, 16)
        expect(STEP, 10)
        expect(PARTY_EFFECTS, 0)
        expect(unit(1)+22, 7 if protected else 0)
        expect(unit(1)+26, 9 if protected else 0)
        expect(unit(1)+14, 0 if protected else 0x4000)
        messages(369 if protected else 341)

    # Real skill_base with a test skill mapped from a consumed item.
    # Magic attack 5, resistance 5+1, rounded 50/6 minus one gives 7.
    for cmd in (7, 8):
        reset(0, 16, cmd, 1 if cmd == 7 else 202)
        skill_data(1)
        for phase in (0, 2, 4, 5, 10, 7):
            run('execute_action', CTX, 0)
            expect(PHASE, phase)
            expect(unit(0)+102, 1 if cmd == 7 else 202, 1)
        expect(unit(16)+22, 43)
        expect(unit(0)+26, 5 if cmd == 7 else 9)

    for skill, success, msg in product((115, 116, 117), (0, 1), (-1, 333)):
        reset(0, 16, 7, skill)
        skill_data(skill)
        options.update(message=msg, success=success)
        put(STEP, 5)
        put(PHASE, 2)
        run('resolve_hit', CTX, 0)
        expect(DAMAGE, 65535, 4)
        expect(STEP, 11)
        require(events('special_skill')[0][:2] == (PAIR, skill-108), 'Special index')
        require(bool(events('refresh_groups')) == bool(success and skill >= 116), 'Group refresh')
        messages(*([] if msg == -1 else [msg]))

    # Status attempts use controlled skill data, affinity and random input.
    for code, roll in product((0, 8, 13, 14, 15), (0, 31)):
        reset(0, 16, 7, 21)
        skill_data(21, 10, 8)
        options['random15'] = roll
        put(AFFINITIES, code << 4, 1)
        for phase in (0, 3):
            run('execute_action', CTX, 0)
            expect(PHASE, phase)
        run('execute_action', CTX, 0)
        reflected = code in (13, 14)
        failed = code in (0, 15)
        expect(PAIR+4, 0 if reflected else 16, 4)
        expect(EFFECT, 0 if failed else 65535 if roll else 8)
        expect(PHASE, 9 if failed else 8 if roll else 10 if reflected else 4)
        messages(*([367] if reflected else []))
        if failed or roll:
            continue
        if not reflected:
            run('execute_action', CTX, 0)
            expect(PHASE, 10)
        run('execute_action', CTX, 0)
        expect(PHASE, 6)
        target = 0 if reflected else 16
        expect(unit(target)+14, 8)
        expect(unit(target)+22, 50)
        run('execute_action', CTX, 0)
        expect(PHASE, 7)
        messages(ref.get(0x80125190+4*11+2*(target == 16), 2))

    # Phase 10 treats protected enemy records differently for masked effects.
    for special, only, effect, damage in product((0, 1), (0, 1), (0, 8, 0x40, 0x4000, 0xffff), (9, 50)):
        reset()
        put(unit(16)+16, 256*special)
        put(ONLY, only)
        put(EFFECT, effect)
        put(DAMAGE, damage, 4)
        put(STEP, 5)
        put(PHASE, 10)
        run('resolve_hit', CTX, 0)
        hp = 50-damage if not only else 0 if effect == 0x4000 and not special else 50
        immune = special and effect in (0x40, 0x4000)
        added = effect not in (0, 0xffff) and not immune
        expect(unit(16)+22, hp)
        expect(unit(16)+14, effect if added else 0)
        expect(STEP, 10 if immune and not only and hp else 5)
        expect(PHASE, 9 if immune and only else 10 if immune and hp else 6 if added and hp else 7)

    for phase, hp, flags in product((0, 7, 10, 11, -1), (0, 50), (0, 0x4000, 0x8000)):
        reset()
        put(PHASE, phase)
        put(STEP, 5)
        put(unit(16)+22, hp)
        put(unit(16)+14, flags)
        run('resolve_hit', CTX, 0)
        if phase == 7:
            expect(STEP, 9 if not hp or flags else 10)
        elif phase == 0:
            expect(STEP, 10 if flags else 5)
        elif phase == 10:
            expect(STEP, 10 if not hp or flags else 5)
        else:
            expect(STEP, 5)
            expect(PHASE, phase)

    # Step 7 dispatches a mapped skill, step 8 an inventory action.
    for actor, skill, kind, success, msg in product((0, 16), (31, 32, 61), (1, 128, 130, 131),
                                                     (0, 1), (-1, 521, 65535)):
        reset(actor, 2, 7, skill)
        put(SKILLS+6*skill+2, kind, 1)
        put(0x800acd80+4*(skill-31), 0x8123)
        options.update(message=msg, success=success)
        run('item_result', CTX, actor)
        expect(STEP, 10)
        expect(PAIR+4, 2 if skill == 31 else 3 if kind in (128, 130) else 16-actor, 4)
        require(events('execute_skill')[0][:2] == (PAIR, skill), 'Skill call')
        if skill == 61:
            messages(233)
        elif success:
            messages(*([] if msg == 65535 else [msg if msg != -1 else 291+(actor == 16)]))
        else:
            require(bool(events('prepare_text')) == (msg == -1), 'Failure text')
            messages(*([] if msg == -1 else [msg]))

    for actor, item, kind, success, msg in product((0, 16), (190, 225), (1, 128, 130, 131),
                                                   (0, 1), (-1, 522, 65535)):
        reset(actor, 2, 8, item)
        put(ITEMS+4*(item-176)+3, kind, 1)
        put(unit(3)+16, 201)
        put(0x800ace6c+4, 321)
        options.update(message=msg, success=success, mapped=130)
        run('skill_result', CTX, actor)
        expect(STEP, 10)
        expect(PAIR+4, 3 if kind in (128, 130, 131) else 16-actor, 4)
        expect(0x80179000+20, 201 if kind != 1 else -1)
        require(events('execute_item')[0][:2] == (PAIR, item), 'Item call')
        require(bool(events('refresh_groups')) == bool(success and item == 225), 'Item refresh')
        if success:
            messages(*([] if msg == 65535 else [321 if msg == -1 else msg]))
        else:
            require(bool(events('prepare_text')) == (msg == -1), 'Item failure')
            messages(*([] if msg == -1 else [msg]))

    for mapped, step, service in ((32, 7, 'execute_skill'), (130, 8, 'execute_item')):
        reset(0, 2, 8, 190)
        options.update(mapped=mapped, message=322)
        run('execute_action', CTX, 0)
        expect(STEP, step)
        run('execute_action', CTX, 0)
        expect(STEP, 10)
        require(events(service)[0][:2] == (PAIR, 32 if step == 7 else 190), 'Step routing')
        messages(322)

    require(set(counts) == {'execute_action'} | {n for _, f in CHECKPOINT_531.values() for n in f},
            'Hit entry coverage')

    require(ref.m == linked.m, 'Final memory')
    for name, total in sorted(counts.items()):
        print(name, total)
    print(f'PASS {version} {sum(counts.values()):,} paired calls')
if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
