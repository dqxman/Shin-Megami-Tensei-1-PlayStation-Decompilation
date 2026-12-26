"""Checkpoint 525. Exercise both versions through original and linked turn code."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, unpack_from
import sys

from additional_units import CHECKPOINT_525
from battle_cpu import BASE, PARTY, WORK, MASK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine

CTX, DISPLAY = 0x80170000, 0x80171000
PANEL, ROWS = 0x80173000, 0x80174000
SPRITE, FRAMES = 0x80177000, 0x80178000
STAGE, STEP, INDEX = DISPLAY+4098, DISPLAY+4100, DISPLAY+4236
CURSOR, LAST = DISPLAY+4132, DISPLAY+4130
HITS, TARGETS, PAIR = 0x801252c8, 0x8010d7c8, 0x801252d8
POS = PARTY+0xbf0
SUPPORT = {
    'combat': 'command set_skill selected_skill battle_flags add_battle_flags battle_mode set_battle_mode '
              'sort_pairs turn_slot last_turn build_queue phase_value back_row find_position initiative '
              'count_live living_enemies mask_status rank_party',
    'decisions': 'pattern choice choose_column skill_at target_type can_act support_target full_hp enemy_commands',
    'inventory': 'present agility intelligence luck',
    'growth': 'status hp level record_id eligible incapacitated formation',
    'compendium': 'derive_stats',
    'encounters': 'init_enemy random_byte rounded_div two_groups flag set_command',
    'battle_groups': 'group_slot enemy_group group_living enemy_base enemy_side publish_party_commands '
                     'set_ranking_mode ranking_mode ranked_slot clear_battle_flags',
    'formation_update': 'apply_formation preview_formation',
    'battle_setup': 'round_recovery',
}
HOOKS = set("""
    random15 highest_party_stat highest_enemy_stat demon_text prepare_message display_text
    action_count describe_action action_effect play_cue create_action_sprite spawn_effect start_hit
    resolve_hit item_result skill_result consume_protection hp_delta set_message_fields display_alt
    mark_enemy_display defeat refresh_row hide_empty_groups
""".split())


def unit(i):
    return PARTY+124*i


class TurnMachine(PartyMachine):
    def external(self, pc, r):
        if pc == 0x8009c6bc:
            a, n = r[4:6]
            require(unit(16) <= a <= unit(23) and n == 124, 'Enemy clear')
            self.m[a-BASE:a-BASE+n] = bytes(n)
            self.dirty.update(range(a, a+n))
            return 0
        if pc not in self.hooks:
            raise ValueError(f'Unmapped target {pc:08x}')
        name = self.hooks[pc]
        args = tuple(r[4:8])
        if name == 'random15':
            require(self.draw_index < len(self.draws), 'Unexpected random draw')
            value = self.draws[self.draw_index]
            self.draw_index += 1
            self.log.append((name, value))
            return value
        if name == 'spawn_effect':
            args += tuple(self.get(r[29]+16+4*i) for i in range(5))
        self.log.append((name, *args))
        if name == 'demon_text':
            return 0x80180000+32*args[0]
        if name == 'create_action_sprite':
            return SPRITE
        if name.startswith('highest_'):
            return self.options[name][args[0]-4]
        return self.options.get(name, 0)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [TurnMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    options = {'action_count': 1}
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_525.items()}
    selected.update({u: names.split() for u, names in SUPPORT.items()})
    hooks = {units[u][1][n]: n for u, (bindings, _) in CHECKPOINT_525.items()
             for n in bindings if n in HOOKS}
    require(set(hooks.values()) == HOOKS, 'Incomplete turn services')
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

    def run(name, *args, result=None, draws=()):
        for cpu in pair:
            cpu.draws, cpu.draw_index = draws, 0
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Execution mismatch {name}{args}')
        (actual, log, changes), trace = first
        require(result is None or actual == result & MASK, f'{name}{args} returned {actual}')
        require(ref.draw_index == len(draws), f'{name} used {ref.draw_index} of {len(draws)} draws')
        counts[name] += 1
        return trace

    def events(name):
        return [e[1:] for e in ref.log if e[0] == name]

    def reset():
        for cpu in pair:
            for a, size in [(PARTY, 5948), (WORK, 288), (DISPLAY, 4300), (ROWS, 7200)]:
                cpu.m[a-BASE:a-BASE+size] = bytes(size)
        for i in range(6):
            put(POS+2*i, -1)
        for a, p in [(CTX+52, DISPLAY), (0x800b7400, PANEL), (PANEL+52, ROWS),
                     (SPRITE+52, FRAMES), (DISPLAY, SPRITE)]:
            put(a, p, 4)
        put(0x801251d0, 0)
        put(HITS, 0)
        put(0x801252f6, 255)
        put(DISPLAY+4128, 255)
        put(DISPLAY+4124, 255)

    reset()
    run('reset_commands')
    for i in range(16):
        cmd = 4 if i < 4 else 10
        expect(unit(i)+21, cmd, 1)
        run('saved_command', i, result=cmd)
        for value in (-128, -1, 0, 7, 127):
            run('publish_command', i, value)
            run('saved_command', i, result=value)
            expect(unit(i)+21, cmd, 1)
    for i, actor in enumerate((0, 4, -1, 6, 1, 12)):
        put(POS+2*i, actor)
        if actor >= 0:
            run('actor_position', actor, result=i)
        run('mark_actor', i, 8+i)
        expect(ROWS+1188*i+212, 8+i, 1)
        run('clear_actor', i)
        expect(ROWS+1188*i+212, 0, 1)
        run('mark_actor', i, 1)
        run('position_effect', i, i*4, 19, 3)
        require(events('spawn_effect') == [(17+96*(i%3), 152+36*(i//3), 96, 36, 3, 55, 4*i, 5, 19)],
                'Effect placement')
    run('clear_actors')
    for i in range(6):
        expect(ROWS+1188*i+212, 0, 1)
    run('actor_position', 9, result=-1)
    for mask in range(16):
        for i in range(4):
            put(unit(i)+12, 1)
            put(unit(i)+14, 0 if mask & (1 << i) else 0x2000)
        run('human_survives', result=int(bool(mask)))
    for i in range(-1, 24):
        if i >= 0:
            put(unit(i)+16, 70+i)
        ptr = PARTY+0xba8+18*max(0,i) if i < 4 else 0x80180000+32*(70+i)
        if 0 <= i < 4:
            run('human_name', i, result=ptr)
        run('unit_name', i, result=ptr)
        run('insert_name', ptr)
        expect(0x8010d654, ptr, 4)
    for v in (-1, 0, 1, 32767):
        put(PARTY+4904, v)
        run('effects_setting', result=v)
    run('set_sprite_frames', SPRITE, 1, 4)
    expect(FRAMES+834, 0x0401)
    put(FRAMES+833, 4, 1)
    run('sprite_state', SPRITE, result=4)

    # Verify initiative using every moon index, both signs, ties and the strict cutoff.
    for index, delta in product(range(16), (-30, -1, 0, 1, 30)):
        put(PARTY+0x128e, 16*index)
        options['highest_party_stat'] = (40+delta, 15)
        options['highest_enemy_stat'] = (40, 14)
        phase = min(index, 16-index)
        diff = delta+phase-(8-phase)
        for roll in range(64) if diff else [0]:
            win = 0x8000 if diff > 0 else 0xc000
            run('opening_advantage', result=win if roll < abs(diff) else 0,
                draws=[roll+64] if diff else [])

    # Ranking includes one or both groups, empty groups, ties, random and HP keys.
    reset()
    require(unpack_from('<3H', ref.m, 0x125248) == (65535, 0xf070, 0xc000), 'Priority masks')
    for bits in range(256):
        for j in range(8):
            put(unit(16+j)+12, 1)
            put(unit(16+j)+14, 0 if bits & (1 << j) else 0x4000)
        for split, group in ((0, 0), (1, 0), (1, 1)):
            put(WORK+6, split)
            put(WORK+224, 16+4*group, 4)
            put(WORK+216, 0x8000, 4)
            run('rank_enemies', 0)
            if split and not bits & (15 << (4*group)):
                group ^= 1
            order = [16+j for j in range(8) if (bits >> j) & 1 and (not split or j//4 == group)]
            for j, target in enumerate(order+[-1]):
                expect(WORK+172+4*j, target)
    put(WORK+6, 0)
    for mode in (-1, 0):
        put(WORK+216, mode, 4)
        run('rank_enemies', 0)
        expect(WORK+172, -1)
    put(WORK+216, 1, 4)
    states = [0, 0x1000, 2, 0x8000, 0, 0x4000, 0x10, 0]
    for j, state in enumerate(states):
        put(unit(16+j)+14, state)
        put(unit(16+j)+22, (8-j)*5)
    for actor, smart in product((0, 4), (False, True)):
        put(unit(actor)+55, 35 if smart else 0, 1)
        draws = [0] if actor == 0 else [0, 0]
        keys = []
        for j, state in enumerate(states):
            if state & 0xc000:
                continue
            if smart:
                score = (8-j)*5 + (19980 if state & 0xf070 else 9990 if state else 0)
            else:
                score = (j+1) % 4
                draws.extend([220-j, score])
            keys.append((score, 16+j))
        run('rank_enemies', actor, draws=draws)
        for i, (score, target) in enumerate(sorted(keys)):
            expect(WORK+172+4*i, target)
            expect(WORK+174+4*i, score)
        expect(WORK+172+4*len(keys), -1)

    # Real enemy data and both compiled command stores, including the saved byte.
    reset()
    for enemy in range(294):
        slot = 16+enemy%8
        run('init_enemy', slot, enemy)
        expect(unit(slot)+16, enemy)
        expect(unit(slot)+20, 0x0a0a)
        run('saved_command', slot, result=10)

    # Status interruptions. Bit 7 bypasses both rolls. Bit 1 takes priority.
    reset()
    for state, first in product((0, 1, 2, 3, 0x83), range(40)):
        put(unit(16)+14, state)
        put(unit(16)+21, 10, 1)
        put(STEP, 0)
        draws, msg = [], 0
        if not state & 128:
            if state & 2:
                draws.append(first)
                if first < 10:
                    msg = 371
            if state & 1 and not msg:
                roll = 39-first if draws else first
                draws.append(roll)
                if roll < 20:
                    msg = 370
        run('interrupt_action', CTX, 16, draws=draws, result=int(bool(msg)))
        expect(STEP, 11 if msg else 0)
        expect(unit(16)+21, 9 if msg == 371 else 10, 1)
        require([x[1] for x in events('prepare_message')] == ([msg] if msg else []), 'Interrupt text')

    # Exercise each action state and all 16 entries of the nested effect table.
    reset()
    put(POS, 0)
    put(unit(0)+12, 1)
    put(unit(16)+12, 1)
    for actor, confused in product((0, 16), (0, 128)):
        put(unit(actor)+14, confused)
        for i in range(16, 24):
            if actor != i:
                put(unit(i)+14, 0 if i == 16 else 0x4000)
        put(STEP, 0)
        options['action_count'] = 0x8000
        run('execute_action', CTX, actor, result=0)
        side = (actor == 16) ^ bool(confused)
        require(events('describe_action')[0][:3] == (CTX, actor, int(side)), 'Target side')
        expect(WORK+172, 0 if side else 16)
        expect(WORK+176, -1)
        put(unit(actor)+14, 0)
    put(TARGETS, 0)
    for effect in [2, 191, *range(192, 208), 255]:
        put(STEP, 1)
        put(DISPLAY+4124, effect)
        put(DISPLAY+4128, 73)
        run('execute_action', CTX, 0, result=0)
        expect(STEP, 2 if effect < 192 else 3)
        require(events('play_cue')[0][0] == 73, 'Cue ID')
        if effect < 192:
            expect(DISPLAY, SPRITE, 4)
            expect(FRAMES+834, 0x0401)
            require(events('create_action_sprite')[0][0] == effect+492, 'Sprite ID')
        effect_calls = events('spawn_effect')
        expected = {192:(1,1), 193:(6,5), 194:(1,5), 195:(6,3), 207:(6,1)}.get(effect, (0,0))
        require([row[4] for row in effect_calls] == [expected[1]]*expected[0], 'Effect switch')
    for step in (2, 3, 4, 5, 6, 7, 8, 11, -1, 12):
        put(STEP, step)
        put(FRAMES+833, 4, 1)
        run('execute_action', CTX, 0, result=int(step == 11))
        expected = {2:'start_hit', 3:'start_hit', 4:'start_hit', 5:'resolve_hit',
                    7:'item_result', 8:'skill_result'}.get(step)
        require([e[0] for e in ref.log] == ([expected] if expected else []), 'Action dispatch')
    put(STEP, 2)
    put(FRAMES+833, 3, 1)
    run('execute_action', CTX, 0, result=0)
    require(not ref.log, 'Wait for sprite')
    for target, protected in product((0, 5, 16), (0, 1)):
        put(STEP, 9)
        put(PAIR+4, target, 4)
        put(PAIR+24, 17, 4)
        put(unit(target)+14, 0xc001)
        options['consume_protection'] = protected
        run('execute_action', CTX, 0, result=0)
        expect(STEP, 10)
        if protected:
            expect(unit(target)+14, 1)
            require(events('hp_delta')[0][:2] == (target, 17), 'Restored HP')
        else:
            require(events('defeat')[0][0] == target, 'Defeat slot')
        msg = 369 if protected else 344 if target == 16 else 341
        require(events('prepare_message')[0][1] == msg, 'Result message')
        put(unit(target)+14, 0)
    for action, limit, end in product((4, 10), (1, 2, 0x8000), (0, 1)):
        put(STEP, 10)
        put(unit(0)+21, action, 1)
        put(WORK+216, limit, 4)
        put(WORK+176, -1 if end else 17)
        put(INDEX, 0)
        put(HITS, 0)
        run('execute_action', CTX, 0, result=0)
        wrap = action == 4 and limit != 0x8000
        expect(INDEX, 0 if wrap and end else 1)
        expect(HITS, 1)
        expect(STEP, 11 if limit == 1 or end and not wrap else 3)

    # Use two controlled enemy records and the game's real choice thresholds.
    # Pattern 4 picks the first skill above 127. Pattern 0 always attacks.
    reset()
    records = ref.get(0x800b72a0)
    for i in (0, 16, 17):
        put(unit(i)+12, 1)
        put(unit(i)+22, 100)
        put(unit(i)+24, 100)
        put(unit(i)+58, 20 if i == 16 else 10, 1)
    put(POS, 0)
    put(unit(0)+21, 4, 1)
    put(unit(17)+16, 1)
    put(records+17, 4, 1)
    put(records+26+17, 0, 1)
    for roll, skill, state, injury, command, target in [
            (127, 1, 0, False, 10, -1), (128, 1, 0, False, 7, -1),
            (255, 1, 4, False, 10, -1), (255, 65, 0, False, 11, -1),
            (255, 106, 0, False, 10, -1), (255, 42, 0, False, 10, -1),
            (255, 42, 0, True, 7, 17), (255, 47, 0, False, 10, -1),
            (255, 47, 2, False, 7, 16)]:
        put(records+18, skill, 1)
        put(unit(16)+14, state)
        put(unit(17)+22, 50 if injury else 100)
        put(TARGETS+32, -1)
        put(STAGE, 0)
        run('run_turns', CTX, draws=[roll, 0, 0, 1, 0, 1, 0])
        expect(unit(0)+20, 4, 1)
        expect(unit(16)+21, command, 1)
        expect(unit(17)+21, 10, 1)
        expect(TARGETS+32, target)
        expect(STAGE, 2)
        expect(STEP, 0)
        expect(CURSOR, 0)
        expect(LAST, 2)
        for j, slot in enumerate((16, 0, 17, -1)):
            expect(WORK+12+4*j, slot)

    # Action description and hit handlers are external. Resume at completion to
    # test both the skip path and finishing a round through the real recovery code.
    put(unit(16)+14, 0)
    options['action_count'] = 0x8000
    run('run_turns', CTX)
    require(events('describe_action')[0][:3] == (CTX, 16, 1), 'Enemy action')
    expect(WORK+172, 0)
    put(STEP, 11)
    run('run_turns', CTX)
    expect(STAGE, 3)
    run('run_turns', CTX)
    expect(STAGE, 1)
    expect(CURSOR, 1)
    put(unit(0)+14, 8)
    run('run_turns', CTX)
    expect(STAGE, 3)
    run('run_turns', CTX)
    expect(CURSOR, 2)
    expect(STAGE, 1)
    run('run_turns', CTX)
    expect(STAGE, 2)
    put(STEP, 11)
    run('run_turns', CTX)
    expect(STAGE, 3)
    put(WORK, 128)
    put(WORK+2, 0x8000)
    put(WORK+120, 7)
    run('run_turns', CTX, draws=[255]*36)
    expect(WORK, 0)
    expect(WORK+2, 0)
    expect(WORK+120, 4)
    expect(unit(0)+14, 0)
    expect(CURSOR, 0)
    expect(DISPLAY+4096, 5)

    for enemy, human, flag254, flags, expected in [
            (0, 1, 0, 0, 13), (1, 0, 0, 0, 14), (1, 0, 1, 0, 13),
            (1, 1, 0, 0x200, 13), (1, 1, 0, 0x4000, 12)]:
        put(STAGE, 3)
        put(CURSOR, 0)
        put(LAST, 0)
        put(WORK, flags)
        put(unit(0)+14, 0 if human else 0x4000)
        for i in (16, 17):
            put(unit(i)+14, 0 if enemy else 0x4000)
        put(PARTY+0xe08+31, flag254 << 6, 1)
        put(DISPLAY+4240, 1)
        put(CTX, 0, 4)
        run('run_turns', CTX, draws=[255]*36 if expected == 12 else [])
        expect(DISPLAY+4096, expected)
        if not enemy:
            expect(0x801252a8, 3)
        if not human:
            expect(0x801252a8, 2)
            expect(WORK, 0x2000)
        if flags != 0x200:
            expect(CTX, 0x80118788, 4)
    require(counts.pop('init_enemy') == 294, 'Enemy setup coverage')
    print('PASS 294 linked enemy initializations')

    require(ref.m == linked.m, 'Final memory')
    require(set(counts) == {n for _, f in CHECKPOINT_525.values() for n in f}, 'Entry coverage')
    for name, total in sorted(counts.items()):
        print(name, total)
    print(f'PASS {version} {sum(counts.values()):,} paired calls across {len(counts)} new entry points')


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
