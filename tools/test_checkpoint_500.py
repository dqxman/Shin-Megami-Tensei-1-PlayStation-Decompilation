"""Paired guest execution of the 140 additions at checkpoint 500.

Load real linked bodies for the new sample and selected existing callees.
Use deterministic external services for UI, resources and uninstalled dependencies.
"""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import ADDITIONAL
from battle_cpu import BASE, PARTY, WORK, MASK, Machine
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions

CTX, DISPLAY, WINDOW, PANEL = 0x80170000, 0x80171000, 0x80173000, 0x80174000
OUTBUF, WORLD, MAP, TEXT = 0x80175000, 0x80176000, 0x80177000, 0x80180000
HELPERS = {
    'combat': 'count_live mask_status command selected_skill battle_flags get_effect set_effect sort_pairs',
    'growth': 'status set_status hp set_hp set_mp formation record_id learned marked eligible incapacitated',
    'inventory': 'present',
    'decisions': 'can_act',
    'encounters': 'two_groups flag set_flag clear_flag set_command party_effects mask_party_effects set_party_field_1294',
}
SERVICES = set("""
    zero reset_unit refresh_row refresh set_gear reset_commands max_mp maximum_hp dungeon_mode
    read_stat fall hp_delta field_position choose_column read_tile release suppressed get_meter gated_check
    adjust_alignment alignment_band special_enemy message_item show_group publish_command
    get_gear skill_affinity item_field count_from_row normal_count target_type count_skills filter_bag
    command_error group_effects enable_option random15 saved_command adjust_reservation
    copy_text expand_text close_text remove_window create_window toggle_help start_track show_single
    show_split current_track fade_track render_text render_alt draw_text text_width can_inflict
    insert_name unit_name
""".split())


def unit(i):
    return PARTY + 124*i


class Guest(Machine):
    step_limit = 1000000

    def external(self, pc, r):
        name = self.services[pc]
        a, b, c, d = r[4:8]
        self.log.append((name, a, b, c, d))
        if name == 'zero':
            require(PARTY <= a and a+b <= PARTY+5948, 'Zero range')
            self.m[a-BASE:a+b-BASE] = bytes(b)
            self.dirty.update(range(a, a+b))
        elif name == 'field_position':
            self.put(a+8, 10)
            self.put(a+12, 17)
        elif name == 'item_field':
            self.put(c, self.options['item_field'])
        elif name == 'choose_column':
            require(a == 0 and b < 16, 'Region selector')
            return 30+b
        elif name == 'read_stat':
            return 10*a+b
        elif name == 'create_window':
            return WINDOW
        return self.options.get(name, 0)


def check(root, version, folder):
    exe, data = load(root, version)
    ref, linked = [Guest(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(ranges) for u, (_, ranges) in ADDITIONAL.items()}
    new = {n for names in selected.values() for n in names}
    selected.update({u: names.split() for u, names in HELPERS.items()})
    services = {}
    for links, _ in ADDITIONAL.values():
        for name, target in links.items():
            if name in SERVICES:
                address = target if isinstance(target, int) else units[target[0]][2][target[1]][0]
                require(services.setdefault(address, name) == name, name)
    require(set(services.values()) == SERVICES, 'Missing services')
    options = dict(item_field=36, maximum_hp=210, max_mp=40, read_tile=16,
                   get_meter=471, gated_check=7, text_width=21)
    for cpu in ref, linked:
        cpu.services, cpu.options = services, options
    objects = {}
    for u, names in selected.items():
        for name in names:
            start, end, overlay = units[u][2][name]
            require(overlay in (None, 0), name)
            region = 'Main' if overlay is None else 'OV0'
            path = folder / 'objects/base/sample' / region / (u + '.o')
            if path not in objects:
                objects[path] = functions(path)
            body = objects[path][name]
            disc = ref.m[start-BASE:end-BASE]
            require(disc == body and len(body) == end-start, name)
            for cpu, block in ((ref, disc), (linked, body)):
                require(name not in cpu.entries and start not in services, name)
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    counts = Counter()

    def put(address, value, size=2):
        for cpu in ref, linked:
            cpu.put(address, value, size)

    def expect(address, value, size=2):
        actual = ref.get(address, size)
        require(actual == value & ((1 << (size*8))-1), f'{address:08x} got {actual}, expected {value}')

    def run(name, *args, result=None):
        first = ref.run(name, *args)
        require(first == linked.run(name, *args), f'Paired mismatch in {name}{args}')
        if result is not None:
            require(first[0] == result & MASK, f'{name}{args} returned {first[0]}, expected {result}')
        counts[name] += 1
        return first[0]

    def calls(name):
        return [row[1:] for row in ref.log if row[0] == name]

    def flag(n, on=True):
        p, mask = PARTY+0xe08+n//8, 1 << (n % 8)
        put(p, (ref.get(p, 1) & ~mask) | (mask if on else 0), 1)

    run('initialize_party')
    require(len(calls('reset_unit')) == 24 and len(calls('refresh_row')) == 6, 'Init calls')
    expect(PARTY+0x1294, 5)
    for i in range(256):
        expect(PARTY+0xc08+2*i, i)
    for i in range(6):
        expect(PARTY+0xbf0+2*i, -1)
        expect(unit(i)+22, 210)
    for i in range(4):
        run('starting_gear', i)
        require(len(calls('set_gear')) == (7 if i else 0), 'Loadout')
        for j in range(9):
            put(OUTBUF+2*j, 512*i+j)
        run('write_name', i, OUTBUF)
        for j in range(9):
            expect(PARTY+0xba8+18*i+2*j, 512*i+j)
    for i, x, delta in product(range(3), (0, 1, 127, 254, 255), (-256, -1, 0, 1, 256)):
        put(PARTY+0x127b+i, x, 1)
        value = min(255, max(0, x+delta))
        run('add_counter_127b', i, delta, result=value)
        run('counter_127b', i, result=value)
        run('set_counter_126f', i, x+delta)
        run('counter_126f', i, result=(x+delta) & 255)
    for key, limit in [('1296', 128), ('e2e', 256), ('e6e', 256), ('e4e', 256)]:
        for i in range(limit):
            run('bit_'+key, i, result=0)
            run('set_bit_'+key, i)
            run('bit_'+key, i, result=1)
            if key == '1296' and i % 3 == 0:
                run('clear_bit_1296', i)
                run('bit_1296', i, result=0)
    run('reset_bits_1296')
    for i in range(16):
        expect(PARTY+0x1296+i, 0, 1)
    for i in (256, 257, -1):
        run('set_bit_e4e', i)
        require(not ref.dirty, 'Range check')
        run('bit_e4e', i, result=0)
    for i in range(32):
        put(PARTY+0xe4e+i, 0, 1)
    ids = [0, 9, 14, 66, 187, 255]
    for i in ids:
        run('set_bit_e4e', i)
    for column in range(4):
        run('list_flagged', column, OUTBUF, result=len(ids))
        order = sorted(ids, key=lambda i: ref.get(0x800ac6bc+3*i+column-1, 1)) if column else ids
        for j, val in enumerate(order+[-1]):
            expect(OUTBUF+2*j, val)
    for i in range(256):
        key = i ^ 7
        put(PARTY+0xc08+2*i, key | ((key % 100) << 8))
    run('sort_party_items')
    for i in range(256):
        expect(PARTY+0xc08+2*i, i | ((i % 100) << 8))
    clock = PARTY+0x1738
    run('play_clock', result=clock)
    run('reset_clock')
    expect(clock, 0, 4)
    for a, b in [(0, 0x1000000), (0x3b000000, 0x10000), (0x3b3b0000, 256),
                 (0x3b3b3b00, 1), (0x3b3b3bff, 0x3b3b3bff)]:
        put(clock, a, 4)
        run('tick_clock')
        expect(clock, b, 4)
    for i, mode in product(range(3), range(2)):
        options['dungeon_mode'] = mode
        run(f'save_location_{i}', -2, 7, 29, 12)
        address = PARTY+0x12a8+i*36
        run(f'location_{i}', result=address)
        for j, v in enumerate([0, mode, -2, 7, 12, 29, 0, 0, 0]):
            expect(address+4*j, v, 4)
    for i in range(16):
        run('set_bit_e2c', i)
    for a, b in product(range(2), repeat=2):
        flag(47, a)
        flag(158, b)
        bits = (0xfffc if a else 65535) & (0x3180 if b else 65535)
        for i in range(16):
            run('available_bits', i, result=bits & ~(1 << i))
        run('field_mode_code', result=21 if a else 4)
        flag(236, b)
        run('flag_236_code', result=235 if b else 210)
        run('flag_236_label', result=94 if b else 92)
    for step in range(256):
        put(PARTY+0x128e, step)
        run('set_party_effects', 0x140)
        run('expire_phase_effect', result=87 if step < 16 else 88 if step == 128 else 0)
        expect(PARTY+0x128c, 64 if step < 16 else 256 if step == 128 else 320)
        run('advance_one_step')
        run('phase_counter', result=(step+1) & 255)
        run('changed_phase', result=(step % 16 == 15))
        run('advance_two_steps')
        run('phase_counter', result=(step+3) & 255)
    for mode in range(2):
        options['dungeon_mode'] = mode
        for n in (81, 75, 87):
            flag(n)
        for n in (85, 88, 82, 249):
            flag(n, False)
        put(PARTY+0x127c, 31, 1)
        put(PARTY+0x127d, 79, 1)
        put(PARTY+0x128e, 127)
        run('advance_phase', 1)
        run('update_phase')
        run('update_flag_249')
        for n in (85, 88, 249):
            expect_bit = int(n != 249 or not mode)
            require((ref.get(PARTY+0xe08+n//8, 1) >> (n % 8)) & 1 == expect_bit, f'Event {n}')

    # Four world stages, field lookup, sentinel termination and tile handling.
    run('reset_world')
    expect(0x800b723c, 0, 4)
    put(0x800b723c, WORLD, 4)
    put(WORLD+24, MAP, 4)
    for stage, offset in enumerate((0, 192, 192, 640)):
        for j, n in enumerate((47, 87, 158)):
            flag(n, stage > j)
        run('field_stage', result=stage)
        for i in range(16):
            put(MAP+offset+66, 42+stage | ((240+i) << 8))
            run('region_value', i, result=30+i)
            run('field_region', 10, 17, OUTBUF, OUTBUF+4)
            expect(OUTBUF, 42+stage, 4)
            expect(OUTBUF+4, 30+i, 4)
        for blocked in range(2):
            options['suppressed'] = blocked
            run('field_meter_check', result=0 if blocked else 7)
            require(calls('suppressed')[0][0] == 42+stage, 'Suppression input')
            require([c[:2] for c in calls('gated_check')] == ([] if blocked else [(471, 1)]),
                    'Field meter')
        for kind, ptr, width in [('point', 16, 4), ('exit', 12, 5)]:
            put(WORLD+ptr, MAP+2048, 4)
            for j, val in enumerate([1]*width + [5, 8 if stage else 136, 33, 198, 19][:width] + [255]):
                put(MAP+2048+j, val, 1)
            run('find_map_'+kind, 5, 8, OUTBUF)
            expect(OUTBUF+32, 1, 4)
            expect(OUTBUF+4, int(kind == 'exit'), 4)
            expect(OUTBUF+20, 33 if kind == 'point' else 19, 4)
            run('find_map_'+kind, 6, 8, OUTBUF)
            expect(OUTBUF+32, -1, 4)
    for direction in range(8):
        put(WORLD+64, direction, 4)
        put(WORLD+72, direction, 4)
        run('select_direction')
        put(WORLD+68, direction, 4)
        put(WORLD+80, 30, 4)
        put(WORLD+84, 40, 4)
        run('step_destination')
        for j, v in enumerate((30, 40)):
            delta = ref.get(0x80011150+2*direction+j, 1)
            expect(WORLD+88+4*j, v + ((delta ^ 128)-128), 4)
        put(WORLD+76, direction+20, 4)
        run('destination_tile', result=direction+20)
        for terrain in (16, 26):
            options['read_tile'] = terrain
            run('read_neighborhood', 9, 11)
            require([c[:2] for c in calls('read_tile')] ==
                    [(x, z) for z in range(10, 13) for x in range(8, 11)], 'Neighborhood')
            run('on_terrain_ten', result=(terrain == 26))
            run('side_tiles', 9, 11, OUTBUF, OUTBUF+4)
            for j in (0, 4):
                expect(OUTBUF+j, 11 if terrain == 26 else 1, 4)
            v = run('terrain_pair', 9, 11)
            run('destination_code', result=165+v)
    for n in (1, 0):
        run('release_world')
        require(len(calls('release')) == n, 'World cleanup')
        expect(0x800b723c, 0, 4)

    # Text pointers are halfword offsets. Bank three has a separate byte index.
    run('set_text_bank', 0, TEXT)
    run('load_text_bank', 1, TEXT+4096)
    run('load_bank_two', TEXT+8192)
    run('load_bank_three', TEXT+12288)
    for i in range(3):
        p = TEXT+4096*i
        put(p, 512)
        for j in range(384):
            put(p+2+2*j, j*3)
        for name in ('bank_entry', 'lookup_text'):
            run(name, i, 17, result=p+1126)
    for name, bank, delta in [('primary_text', 0, 0), ('bank_two_text', 2, 0),
                              ('bank_two_extra', 2, 256), ('battle_string', 1, 0),
                              ('battle_text_9', 1, 9), ('battle_text', 1, 0), ('battle_text_28', 1, 28)]:
        run(name, 6, result=TEXT+4096*bank+1024+6*(6+delta))
    header = TEXT+12288+492
    put(header-1, 11, 1)
    put(header, 50)
    put(header+24, 37)
    run('bank_three_text', 40, 11, result=header+174)

    # Formation choices, status effects and both directions of actor traversal.
    for i in range(16):
        put(unit(i)+12, 0x4000 if i >= 2 else 0)
        put(unit(i)+14, 0)
        put(unit(i)+22, 10)
    run('first_eligible_human', result=2)
    for split in range(2):
        put(WORK+6, split)
        flag(240, split)
        run('human_limit', result=3+split)
        for stat in range(6):
            run('highest_enemy_stat', stat, result=(200 if split else 160)+stat)
    pos = PARTY+0xbf0
    for i, value in enumerate((-1, 2, 3, 4, 5, -1)):
        put(pos+2*i, value)
        run('battle_position', i, result=value)
    run('highest_party_stat', 2, result=52)
    run('formation_size', result=4)
    put(unit(2)+14, 0x4000)
    run('preview_formation', result=1)
    run('apply_formation', result=1)
    for i, value in enumerate((4, 5, 3, -1, 2, -1)):
        expect(pos+2*i, value)
    run('apply_formation', result=0)
    run('check_survivors', result=1)
    for direction, start, stop, indices in [('next', -1, 6, [0, 1, 2]), ('previous', 6, -1, [2, 1, 0])]:
        put(OUTBUF+2, start)
        for index in indices+[stop]:
            run(direction+'_actor', OUTBUF, OUTBUF+2)
            expect(OUTBUF+2, index)
    put(unit(3)+14, 0x100)
    put(unit(4)+14, 0x800)
    for phase, n in enumerate((0, 1, 0, 2)):
        run('field_damage', phase, result=int(n > 0))
        require(len(calls('hp_delta')) == n, 'Damage tick')
    for i in (3, 4):
        put(unit(i)+22, 0)
    run('field_damage', 0, result=6)
    require(calls('fall')[0][0] == 4, 'Field fall')
    for i in range(6):
        put(unit(i)+14, 65535)
    run('clear_battle_conditions')
    for i in range(6):
        expect(unit(i)+14, 65535 if i < 2 else ~(219 if i < 4 else 155))
        put(unit(i)+14, 0)

    # All occupancy masks in the two enemy groups.
    put(CTX+52, DISPLAY, 4)
    put(DISPLAY+4, WINDOW, 4)
    put(DISPLAY+8, PANEL, 4)
    for split in range(2):
        put(WORK+6, split)
        for i in range(16, 24):
            run('enemy_group', i, result=int(split and i >= 20))
        for group in (0, 1):
            run('enemy_base', group, result=16+4*group*split)
        for refresh, name in enumerate(('display_groups', 'refresh_groups')):
            run(name, CTX)
            require(calls('show_split' if split else 'show_single')[0][:2] == (CTX, refresh),
                    'Group display')
    for i in range(24):
        run('enemy_side', i, result=int(i >= 16))
    for i in range(2):
        run('set_group_slot', i, 16+4*i)
        run('group_slot', i, result=16+4*i)
    for bits in range(256):
        for i in range(8):
            put(unit(i+16)+12, 1)
            put(unit(i+16)+14, 0 if bits & (1 << i) else 0x4000)
        alive = [bin(bits & mask).count('1') for mask in (15, 240)]
        put(WORK+6, 0)
        run('group_living', 0, result=sum(alive))
        put(WORK+6, 1)
        run('both_groups_alive', result=int(all(alive)))
        for i, n in enumerate(alive):
            run('group_living', i, result=n)
            run('fallback_group', i, result=i if n else 1-i)
        run('hide_empty_groups', CTX)
        require([item[:2] for item in calls('show_group')] ==
                [(p, 0) for p, n in zip((WINDOW, PANEL), alive) if not n], 'Visibility calls')
    for i, value in enumerate((0, -1, 32767, -32768)):
        put(WORK+172+4*i, value)
        run('ranked_slot', i, result=value)
        run('set_ranking_mode', value)
        run('ranking_mode', result=value)
        run('set_battle_entry', i, value)
        run('battle_entry', i, result=value)
        put(WORK+84, 32767)
        run('add_battle_total', value)
        run('battle_total', result=((32767+value+32768) & 65535)-32768)
    put(WORK, 65535)
    run('clear_battle_flags', 0x5580)
    expect(WORK, 0xaa7f)
    for i in range(16):
        put(unit(i)+21, i+1, 1)
    run('publish_party_commands')
    require([c[:2] for c in calls('publish_command')] == [(i, i+1) for i in range(16)],
            'Command order')
    for i in range(4, 16):
        put(unit(i)+16, 200+i)
    for key in range(203, 217):
        run('alignment_for_duplicate', key)
        require([c[:2] for c in calls('adjust_alignment')] ==
                ([(0, 25)] if 204 <= key <= 215 else []), 'Duplicate check')
    for i in range(256):
        put(unit(4)+103, i, 1)
        run('usable_skill', 4, 0, result=i if 64 <= i <= 105 else -1)
        run('usable_skill_count', 4, result=int(64 <= i <= 105))
    run('usable_skill_count', 1, result=-1)
    for effects, band, effect, item in [(2, 2, 0, 218), (8, 0, 0, 220), (32, 1, 16384, 222),
                                       (2, 1, 0, 0), (32, 2, 1, 0)]:
        options['alignment_band'] = band
        put(WORK+212, effect)
        run('set_party_effects', effects)
        run('consume_protection', 16, result=0)
        run('consume_protection', 1, result=int(bool(item)))
        expect(PARTY+0x128c, 0 if item else effects)
        require([c[0] for c in calls('message_item')] == ([item] if item else []), 'Protection')
    for i, special, track in ((290, 0, 12), (290, 1, 19), (291, 1, 27)):
        put(unit(16)+16, i)
        options['special_enemy'] = special
        run('enemy_music', result=track)

    # Compare every action arm and the default. Use controlled equipment and skill data.
    for available in (0, 1):
        options.update(get_gear=3 if available else -1, skill_affinity=2, count_from_row=6,
                       normal_count=2, target_type=33, count_skills=available, filter_bag=available,
                       command_error=0 if available else 211)
        put(unit(4)+103, 64 if available else 255, 1)
        put(unit(4)+102, 71, 1)
        for action in range(3, 14):
            put(unit(4)+21, action, 1)
            error = {} if available else {4: 354, 5: 354, 6: 211, 7: 143, 8: 115, 11: 357}
            run('command_available', 4, action, OUTBUF, result=int(action not in error))
            expect(OUTBUF, error.get(action, -1), 4)
            if available:
                run('attack_column', 4, result=[0, 36, 36, 65535, 2, 2, 65535, 0, 2, 65535, 0][action-3])
                run('action_count', 4, result=[0, 6, 6, -1, 6, 6, -1, 2, 6, -1, 0][action-3])
    put(unit(4)+14, 4)
    run('command_available', 4, 7, OUTBUF, result=0)
    expect(OUTBUF, 144, 4)
    put(unit(4)+14, 0)
    for action, flags, effects, result, message in [
            (4, 2, 0, 1, 366), (7, 1, 0, 1, 366), (7, 0, 1, 1, 366),
            (11, 4, 0, 1, -1), (8, 8, 0, 1, -1), (8, 16, 0, 0, -1), (10, 0, 0, 0, -1)]:
        options['group_effects'] = flags
        put(unit(4)+21, action, 1)
        put(OUTBUF, 4, 4)
        put(OUTBUF+4, 2, 4)
        put(OUTBUF+24, 55, 4)
        put(WORK+212, 3)
        run('set_party_effects', effects)
        run('block_action', OUTBUF, result=result)
        expect(OUTBUF+8, message, 4)
        cancel = result and message == -1
        expect(OUTBUF+24, 0 if cancel else 55, 4)
        expect(WORK+212, 0 if cancel else 3)
        expect(PARTY+0x128c, 0)

    # Exercise only valid indices in the three five-command menus.
    help_ids = [754, 755, 82, 759, 681, 756, 757, 758, 760]
    for slot, address, actions in [(0, 0x801251d4, [4, 5, 6, 8, 9]),
                                   (2, 0x801251e0, [4, 5, 7, 8, 9]),
                                   (4, 0x801251ec, [10, 11, 7, 12, 9])]:
        put(DISPLAY+4132, slot)
        run('command_list', slot, result=address)
        run('enable_commands', WINDOW, slot)
        require([c[:3] for c in calls('enable_option')] == [(WINDOW, i, 1) for i in range(5)],
                'Menu options')
        for i, action in enumerate(actions):
            run('menu_command', slot, i, result=action)
            run('select_command', CTX, slot, action)
            expect(DISPLAY+1624, i)
            run('command_help', CTX, i)
            expect(DISPLAY+3890, help_ids[action-4])
        run('select_command', CTX, slot, -1)
        expect(DISPLAY+1624, 0)
        for draw, saved, gear in product((0, 1), (4, 5), (-1, 3)):
            options.update(random15=draw, saved_command=saved, get_gear=gear)
            run('auto_command', slot)
            run('group_slot', slot, result=16+4*draw)
            expect(unit(slot)+21, 10 if slot >= 4 else 9 if gear < 0 else saved, 1)
        for action, skill in ((6, 0), (7, 61), (7, 60), (8, 5)):
            put(unit(slot)+21, action, 1)
            put(unit(slot)+102, skill, 1)
            for off in (4166, 4198):
                put(DISPLAY+off+slot*2, 15)
            run('undo_command', CTX)
            require(len(calls('adjust_reservation')) == int(action == 8), 'Cancel item')
            for off, name in [(4166, 'reserved_slot'), (4198, 'reserved_position')]:
                cleared = action == 6 or skill == 61
                expect(DISPLAY+off+slot*2, -1 if cleared else 15)
                put(DISPLAY+off+slot*2, 14)
                run(name, 14, CTX, result=1)
                run(name, 13, CTX, result=0)
                put(DISPLAY+off+slot*2, -1)
    put(WINDOW+52, PANEL, 4)
    put(DISPLAY+12+4*7, WINDOW, 4)
    run('mark_enemy_display', CTX, 23)
    expect(PANEL+130, 3)
    run('create_help_window', CTX)
    expect(DISPLAY+3884, WINDOW, 4)
    run('set_help_message', CTX, 123)
    expect(DISPLAY+3890, 123)
    for enabled, width in product(range(2), (0, 20, 21, 42)):
        put(DISPLAY+3888, enabled)
        options['text_width'] = width
        run('draw_command_help', CTX)
        expect(WINDOW+60, enabled)
        if enabled:
            expect(PANEL+606, 17 if width < 21 else 29)
    run('remove_help_window', CTX)
    require(calls('remove_window')[0][0] == WINDOW, 'Window removal')
    put(DISPLAY+4092, WINDOW, 4)
    run('prepare_text', CTX, TEXT)
    require(calls('copy_text')[0][:2] == (TEXT, DISPLAY+3988), 'Text buffer')
    run('prepare_message', CTX, 77)
    require(calls('expand_text')[0][:2] == (77, DISPLAY+3988), 'Message buffer')
    for flags in (0, 0x200, 0x4000, 0x4200):
        put(WORK, flags)
        for name in ('display_text', 'display_alt', 'route_battle_text'):
            run(name, CTX, 7)
            normal = flags & 0x4000 or name == 'display_text' or (name == 'route_battle_text' and flags)
            event = calls('render_text' if normal else 'render_alt')
            require(event[0][:3] == (WINDOW, DISPLAY+3988, 2 if flags & 0x4000 else 7), name)
            expect(CTX, 0x80121744, 4)
    run('end_message')
    require(len(calls('close_text')) == 1, 'Text close')
    put(WORK, 0)
    for effect, allow, mp, target in product((0, 1, 4, 65535), (0, 1), (0, 20), (2, 16)):
        options.update(can_inflict=allow, max_mp=mp)
        put(0x801252d8, 1, 4)
        put(0x801252dc, target, 4)
        put(WORK+212, effect)
        run('reflect_effect', CTX)
        expect(0x801252dc, 1, 4)
        require(calls('expand_text')[0][0] == (367 if target >= 16 else 366), 'Reflect message')
        expect(WORK+212, effect if not effect or allow and (mp or not effect & 4) else 65535)
    for mode, previous in product((0, 1), (-1, 5)):
        options['current_track'] = previous
        run('reset_battle_audio', mode)
        run('begin_battle_audio')
        expect(0x801252a0, previous)
        require(len(calls('fade_track')) == 1+(previous >= 0), 'Fades')
        require(len(calls('start_track')) == mode, 'Audio begin')
    for delay in (19, 20, 21):
        put(DISPLAY+4238, 0)
        put(0x801252a8+16, delay)
        run('delay_battle_audio', CTX)
        require(len(calls('start_track')) == int(delay == 20), 'Audio delay')
        expect(0x801252a8+16, min(delay+1, 21))
        run('select_battle_audio', CTX)
        require(len(calls('start_track')) == int(delay != 20), 'Audio selection')
    for n in (1, 0):
        run('release_battle_work')
        require(len(calls('release')) == n, 'Battle cleanup')
        expect(0x80125360, 0, 4)

    require(len(new) == 140 and new == counts.keys(), str(sorted(new ^ counts.keys())))
    require(ref.m == linked.m, 'Final memory mismatch')
    print(f'PASS {version} {sum(counts.values()):,} paired calls across {len(counts)} new entries')


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
