"""Rebuild the SMT I PSX English v1.1 sample, using JP as a cross-check."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import uuid
import zipfile

import compiler_id as cc
from compiler_probes import GROUPS, POINTERS, local_pointers
from inventory_index import INDEX as INVENTORY_INDEX

SOURCE = cc.ROOT / 'matching'
# These resident names already have linker symbols in the historical probes.
# Reuse the reviewed inventory ranges without changing the 177-probe experiment.
INVENTORY_ADDITIONS = (
    'gem_result', 'marked_items', 'refresh', 'row_scale', 'refresh_row',
    'sum_bonuses', 'cap_bonuses', 'armor_totals', 'bag_count', 'owned_count',
    'change_count', 'any_regular', 'gem_count', 'filter_bag', 'marked', 'members',
    'equipped_count', 'sword_count', 'human_stats', 'magic_stone', 'bead', 'thermos',
)

# Additional routines in existing subsystem indexes. COMMON also contains
# multi-function spans, so keep the individual helper boundaries explicit.
EXPANSION = {
    'shops': (
        'filter_owned', 'fits', 'has_gear',
    ),
    'growth': (
        'known_count', 'learn', 'count_skills', 'defeat',
    ),
    'encounters': (
        'dungeon_region', 'step_delta', 'step_meter', 'low_four_check',
        'gated_check', 'alternate_check', 'meter_check', 'group_count',
        'slot_group',
    ),
    'combat': (
        'reward_scale', 'experience', 'money_reward', 'mag_reward',
        'item_roll', 'extra_roll', 'add_money', 'add_mag',
        'raw_hp_delta', 'hp_delta', 'hp_to_max', 'mp_delta',
        'mp_to_max', 'can_inflict', 'initiative',
    ),
}
HELPERS = {
    'shops': {
        'message_total': (0x8004E914, 0x8004E920, None),
        'message_item': (0x8004E9D8, 0x8004E9E4, None),
    },
    'growth': {
        'formation': (0x8004C638, 0x8004C650, None),
        'maximum_hp': (0x8004C92C, 0x8004C94C, None),
        'special_enemy': (0x80122464, 0x8012248C, 0),
    },
    'encounters': {
        'set_flag': (0x8004C08C, 0x8004C0B4, None),
        'clear_flag': (0x8004C0B4, 0x8004C0E0, None),
    },
    'combat': {
        'extra_code': (0x8004AD6C, 0x8004AD8C, None),
        'fill_hp': (0x8004D358, 0x8004D394, None),
        'fill_mp': (0x8004D394, 0x8004D3D0, None),
        'attack_stage': (0x801248C8, 0x80124900, 0),
        'defense_stage': (0x80124A7C, 0x80124AB4, 0),
        'magic_stage': (0x80124B44, 0x80124B7C, 0),
    },
}

# New index entries and reviewed standalone functions after checkpoint 250.
INDEXED_280 = {
    'combat': ('sort_pairs', 'resolve_affinity', 'build_queue'),
    'decisions': ('gift_amount', 'request_amount', 'finish_talk', 'chance_branch', 'first_active'),
    'encounters': ('init_enemy', 'reset_round_fields'),
    'fusion': ('group_check', 'repeats', 'shift', 'classify', 'shift_amount'),
    'growth': ('allocate',),
}
HELPERS_280 = {
    'combat': {
        'battle_flags': (0x801221A4, 0x801221BC, 0),
        'set_battle_flags': (0x801221BC, 0x801221CC, 0),
        'add_battle_flags': (0x801221CC, 0x801221EC, 0),
        'set_battle_mode': (0x801221EC, 0x801221FC, 0),
        'battle_mode': (0x801221FC, 0x80122214, 0),
        'group_effects': (0x80124828, 0x80124860, 0),
        'add_group_effects': (0x80124860, 0x801248C8, 0),
        'command': (0x8004CCCC, 0x8004CCEC, None),
        'set_skill': (0x8004CCEC, 0x8004CD08, None),
        'selected_skill': (0x8004CD08, 0x8004CD28, None),
        'can_queue': (0x8004CA7C, 0x8004CAC0, None),
    },
    'encounters': {
        'set_command': (0x8004CCB0, 0x8004CCCC, None),
    },
    'decisions': {
        'set_talk_result': (0x80124800, 0x80124810, 0),
        'get_talk_result': (0x80124810, 0x80124828, 0),
    },
}

# Routines added after 280. Keep the earlier behavior suites independently enumerable.
INDEXED_300 = {
    'combat': (
        'passes_accuracy', 'rank_party', 'escape_result',
    ),
    'decisions': (
        'roster_branch', 'gate_a', 'gate_b', 'formation_branch',
        'level_branch', 'opening', 'support_target',
    ),
    'fusion': (
        'preview', 'order_three', 'one_element', 'two_elements',
        'human',
    ),
}
HELPERS_300 = {
    'combat': {
        'set_effect': (0x80122414, 0x80122424, 0),
        'get_effect': (0x80122424, 0x8012243C, 0),
    },
    'decisions': {
        'adjust_alignment': (0x8004E648, 0x8004E6E0, None),
        'phase_index': (0x8004C3A8, 0x8004C3C4, None),
        'on_list': (0x8004B638, 0x8004B674, None),
    },
}

# Last entries in the current subsystem indexes.
INDEXED_317 = {
    'combat': (
        'random_opponent', 'physical_base', 'skill_base', 'status_attempt',
        'talk_result',
    ),
    'decisions': (
        'enemy_commands', 'receive_gift', 'choose_request', 'pay_request',
    ),
    'fusion': (
        'pair', 'dark', 'family', 'triple',
        'ordinary_three', 'three_elements', 'inputs_allowed', 'output_allowed',
    ),
}

# Main negotiation helpers, split at verified return delay slots.
HELPERS_325 = {
    'decisions': {
        'set_kind': (0x8004EAA4, 0x8004EAB0, None),
        'get_kind': (0x8004EAB0, 0x8004EAC4, None),
        'set_amount': (0x8004EAC4, 0x8004EAD0, None),
        'get_amount': (0x8004EAD0, 0x8004EAE4, None),
        'request_cash': (0x8004AE54, 0x8004AE84, None),
        'request_mag': (0x8004AE84, 0x8004AEA4, None),
        'category': (0x8004B608, 0x8004B620, None),
        'has_mag': (0x8004C774, 0x8004C790, None),
    },
}

# Resident helpers used by growth, fusion, inventory and battle routines.
HELPERS_330 = {
    'growth': {
        'remember': (0x8004EA64, 0x8004EA70, None),
    },
    'fusion': {
        'first': (0x8004B620, 0x8004B638, None),
    },
    'inventory': {
        'full_mp': (0x8004D32C, 0x8004D358, None),
    },
    'combat': {
        'deactivate': (0x8004CB04, 0x8004CB20, None),
        'dungeon_mode': (0x80044114, 0x80044124, None),
    },
}

# Resident stat selectors and current-HP percentage adjustment.
HELPERS_335 = {
    'inventory': {
        'effective_stat': (0x8004D11C, 0x8004D1B8, None),
        'clamp_stat': (0x8004D1B8, 0x8004D1DC, None),
        'change_base_stat': (0x8004D1DC, 0x8004D2E0, None),
        'normalize_base_stat': (0x8004D2E0, 0x8004D300, None),
    },
    'combat': {
        'hp_percent': (0x8004D488, 0x8004D4E4, None),
    },
}

# Resident formation flags, party removal and demon roster capacity.
HELPERS_340 = {
    'combat': {
        'mark_in_formation': (0x8004CB40, 0x8004CB60, None),
        'clear_formation_mark': (0x8004CB60, 0x8004CB88, None),
        'remove_from_formation': (0x8004CC58, 0x8004CCB0, None),
        'roster_capacity': (0x8004EC1C, 0x8004EC7C, None),
        'free_slot': (0x8004E268, 0x8004E2C8, None),
    },
}

# Main formation changes and the full demon roster count.
HELPERS_345 = {
    'combat': {
        'formation_alignment': (0x8004EAE4, 0x8004EB38, None),
        'place_in_formation': (0x8004EB38, 0x8004EB7C, None),
        'fall': (0x8004EB7C, 0x8004EBAC, None),
        'dismiss_slot': (0x8004EBAC, 0x8004EC1C, None),
        'roster_count': (0x8004EC7C, 0x8004ECCC, None),
    },
}

# Main position, status and raw alignment fields.
HELPERS_350 = {
    'combat': {
        'write_position': (0x8004C650, 0x8004C664, None),
        'mask_status': (0x8004C8A0, 0x8004C8C8, None),
        'add_status_bits': (0x8004C8C8, 0x8004C8F0, None),
        'set_slot_alignment': (0x8004E6E0, 0x8004E6FC, None),
        'slot_alignment': (0x8004E6FC, 0x8004E71C, None),
    },
}

# Main party effects, field state and magnetite balance.
HELPERS_355 = {
    'encounters': {
        'mask_party_effects': (0x8004C6B0, 0x8004C6CC, None),
        'add_party_effects': (0x8004C6CC, 0x8004C6E8, None),
        'set_party_field_1294': (0x8004C6E8, 0x8004C6F4, None),
        'party_field_1294': (0x8004C6F4, 0x8004C708, None),
    },
    'combat': {
        'mag_balance': (0x8004C7D8, 0x8004C7EC, None),
    },
}

# Main record copy and OV0 negotiation cleanup and reinforcement.
HELPERS_360 = {
    'combat': {
        'copy_unit': (0x8004C7EC, 0x8004C85C, None),
        'adjust_count': (0x80117F70, 0x80117F98, 0),
        'clean_group': (0x8012232C, 0x80122370, 0),
        'clean_ui': (0x80117F2C, 0x80117F70, 0),
        'reinforce': (0x80123B1C, 0x80123BF0, 0),
    },
}

# English addresses with exclusive ends. OV0 is loaded into the shared slot.
ADDITIONS = {
    'encounters': {'party_effects': (0x8004C69C, 0x8004C6B0, None)},
    'decisions': {
        'set_channel': (0x8012463C, 0x8012464C, 0),
        'get_channel': (0x8012464C, 0x80124664, 0),
        'get_profile': (0x80124664, 0x8012467C, 0),
        'set_profile': (0x8012467C, 0x8012468C, 0),
        'set_score_a': (0x801246B4, 0x801246D8, 0),
        'set_score_b': (0x80124700, 0x80124724, 0),
    },
}
IMPORTS = {
    'growth': {'combat': ('fall',)},
    'decisions': {
        'growth': ('status', 'record_id', 'level', 'eligible'),
        'inventory': ('present', 'wearer_code'),
        'encounters': ('set_command', 'level_byte'),
        'combat': ('set_skill',),
        'shops': ('has_cash', 'message_item'),
        'compendium': ('drop_item',),
    },
    'combat': {
        'growth': ('eligible', 'status', 'formation', 'incapacitated', 'record_id', 'max_mp', 'set_status'),
        'decisions': ('adjust_alignment',),
        'inventory': ('agility', 'get_gear', 'item_field', 'present', 'accuracy',
                      'intelligence', 'luck', 'magic_effect', 'evasion',
                      'attack', 'defense', 'magic_attack'),
        'encounters': ('level_byte', 'random_byte', 'rounded_div', 'flag'),
        'compendium': ('experience_code', 'drop_code', 'money_code', 'mag_code', 'drop_item', 'affinity_row',
                       'skill_effect', 'skill_power'),
    },
    'encounters': {'growth': ('level',), 'compendium': ('derive_stats',)},
}


def matching_units():
    # Reuse the address map, keeping the 177-function compiler experiment reproducible.
    units = {}
    for unit, _, symbols, specs in cc.probes():
        indexed = (*EXPANSION.get(unit, ()), *INDEXED_280.get(unit, ()),
                   *INDEXED_300.get(unit, ()), *INDEXED_317.get(unit, ()))
        helpers = (*HELPERS.get(unit, {}).items(), *HELPERS_280.get(unit, {}).items(),
                   *HELPERS_300.get(unit, {}).items(), *HELPERS_325.get(unit, {}).items(),
                   *HELPERS_330.get(unit, {}).items(), *HELPERS_335.get(unit, {}).items(),
                   *HELPERS_340.get(unit, {}).items(),
                   *HELPERS_345.get(unit, {}).items(),
                   *HELPERS_350.get(unit, {}).items(),
                   *HELPERS_355.get(unit, {}).items(),
                   *HELPERS_360.get(unit, {}).items())
        if indexed or helpers:
            index, overlay, _ = GROUPS[unit]
            ranges = {n: (0x80000000 + a, 0x80000000 + b, overlay if a >= 0x110000 else None)
                      for a, b, n, _ in index.INDEX}
            for name in indexed:
                require(name not in specs and symbols[name] == ranges[name][0],
                        'Inconsistent indexed function ' + name)
                specs[name] = ranges[name]
            for name, spec in helpers:
                require(name not in specs and symbols.get(name, spec[0]) == spec[0],
                        'Inconsistent helper ' + name)
                symbols[name] = spec[0]
                specs[name] = spec
        if unit == 'inventory':
            ranges = {n: (0x80000000 + a, 0x80000000 + b, None)
                      for a, b, n, _ in INVENTORY_INDEX if a < 0x110000}
            for name in INVENTORY_ADDITIONS:
                require(name not in specs and symbols[name] == ranges[name][0],
                        'Duplicate or inconsistent inventory function ' + name)
                specs[name] = ranges[name]
        for name, spec in ADDITIONS.get(unit, {}).items():
            require(name not in specs and name not in symbols, 'Duplicate symbol ' + name)
            specs[name] = spec
            symbols[name] = spec[0]
        units[unit] = ((SOURCE / (unit + '.c')).read_text(encoding='utf8'), symbols, specs)
    for unit, providers in IMPORTS.items():
        for provider, names in providers.items():
            for name in names:
                address, _, region = units[provider][2][name]
                symbols = units[unit][1]
                require(region is None and symbols.get(name, address) == address, name)
                symbols[name] = address
    units['growth'][1]['fill'] = units['inventory'][1]['fill']
    units['decisions'][1]['skill_records'] = units['decisions'][1]['records']
    units['shops'][1]['message'] = 0x800B72B0
    units['growth'][1]['message'] = units['shops'][1]['message']
    units['fusion'][1]['race_starts'] = 0x800ACA44
    units['combat'][1]['dungeon_state'] = 0x800FAE41
    units['encounters'][1]['enemy_records'] = units['encounters'][1]['records']
    units['growth'][1].update(alloc_caption=0x800ADAF0, qty_format=0x800B7188)
    units['decisions'][1]['list_ids'] = 0x800ACA6C
    units['combat'][1]['magic_factors'] = 0x80125260
    # These callers and helpers share the OV0 slot.
    units['combat'][1]['special_enemy'] = units['growth'][2]['special_enemy'][0]
    units['combat'][1]['battle_context'] = 0x801252C0
    units['combat'][1]['two_groups'] = units['encounters'][2]['two_groups'][0]
    units['decisions'][1]['two_groups'] = units['encounters'][2]['two_groups'][0]
    from additional_units import ADDITIONAL, CHECKPOINT_505, CHECKPOINT_525, CHECKPOINT_531, CHECKPOINT_586, CHECKPOINT_600, CHECKPOINT_608, CHECKPOINT_610, CHECKPOINT_612, CHECKPOINT_614, CHECKPOINT_616, CHECKPOINT_619, CHECKPOINT_620, CHECKPOINT_623, CHECKPOINT_626, CHECKPOINT_628, CHECKPOINT_630, CHECKPOINT_632, CHECKPOINT_634, CHECKPOINT_637, CHECKPOINT_640, CHECKPOINT_641, CHECKPOINT_645, CHECKPOINT_648, CHECKPOINT_651, CHECKPOINT_655, CHECKPOINT_657, CHECKPOINT_658
    additions = ADDITIONAL | CHECKPOINT_505 | CHECKPOINT_525 | CHECKPOINT_531 | CHECKPOINT_586 | CHECKPOINT_600 | CHECKPOINT_608 | CHECKPOINT_610 | CHECKPOINT_612 | CHECKPOINT_614 | CHECKPOINT_616 | CHECKPOINT_619 | CHECKPOINT_620 | CHECKPOINT_623 | CHECKPOINT_626 | CHECKPOINT_628 | CHECKPOINT_630 | CHECKPOINT_632 | CHECKPOINT_634 | CHECKPOINT_637 | CHECKPOINT_640 | CHECKPOINT_641 | CHECKPOINT_645 | CHECKPOINT_648 | CHECKPOINT_651 | CHECKPOINT_655 | CHECKPOINT_657 | CHECKPOINT_658
    for name, (bindings, ranges) in additions.items():
        require(name not in units, 'Duplicate unit ' + name)
        symbols = {fn: spec[0] for fn, spec in ranges.items()}
        units[name] = ((SOURCE / (name + '.c')).read_text(encoding='utf8'), symbols, ranges)
    for name, (bindings, _) in additions.items():
        symbols = units[name][1]
        for symbol, address in bindings.items():
            require(symbol not in symbols, 'Duplicate symbol ' + symbol)
            if isinstance(address, tuple):
                provider, fn = address
                address = units[provider][2][fn][0]
            symbols[symbol] = address
    special = units['skill_dispatch'][2]['special_skill'][0]
    require(units['combat'][1]['special_skill'] == special, 'Special skill caller')
    units['combat'][1]['special_skill'] = special
    return units


def common_layout(unit, source):
    # The field pointer is loaded with LUI + LW even in the resident executable.
    return local_pointers(unit, source, {**POINTERS, 'encounters': 'party records map_info',
                                        'shops': 'party message', 'growth': 'party message',
                                        'decisions': 'party records store'})


def compare_previous(rows):
    """Compare identities and lengths, never use saved results to decide a match."""
    def key(row):
        return (row['unit'], row['function'], row['region'], row['address'], int(row['original_bytes']))

    with (SOURCE / 'previous.csv').open(encoding='utf8', newline='') as stream:
        previous = {key(r): r['result'] for r in csv.DictReader(stream)}
    require(len(previous) == 177 and list(previous.values()).count('exact') == 104,
            'Invalid previous sample')
    current = {key(r): r for r in rows}
    require(len(rows) == len(current) and previous.keys() <= current.keys(),
            'Original sample ranges changed or missing')
    lost = [k for k, old in previous.items() if old == 'exact' and current[k]['result'] != 'exact']
    require(not lost, f'Previous exact matches lost: {lost}')
    for k, r in current.items():
        r['previous'] = previous.get(k, 'added')
    prior = cc.summary([current[k] for k in previous])
    added = cc.summary([r for k, r in current.items() if k not in previous])
    print(f"Original sample: {prior['exact']}/177 exact, {prior['bytes']} bytes. "
          f"All 104 prior matches retained. Added: {added['exact']}/{added['probes']} exact.")


def require(ok, message):
    if not ok:
        raise ValueError(message)


# Address and element count for each table in the original Main or overlay layout.
# The compiler supplies the contents. Never fill case entries from the target.
TABLES = {
    ('archive_queue', 'process_archive'): ('.rdata', 0x80010398, 9, 4),
    ('controller_poll', 'poll_controllers'): ('.rdata', 0x80010368, 8, 4),
    ('display_dispatch', 'dispatch_display'): ('.rdata', 0x8001033C, 11, 4),
    ('display_allocator', 'allocate_display'): ('.rdata', 0x8001030C, 11, 4),
    # Four signed halfwords, with no code relocations.
    ('enemy_display', 'update_enemy_display'): ('.rdata', 0x80117CE8, 4, 2),
    # Eleven hit phases, ordered independently of the case bodies.
    ('hit_resolution', 'resolve_hit'): ('.rdata', 0x80117AB4, 11, 4),
    # Action stage and display effect selectors, contiguous in OV0.
    ('action_flow', 'execute_action'): ('.rdata', 0x801178CC, 12 + 16, 4),
    ('action_description', 'describe_action'): ('.rdata', 0x8011793C, 9, 4),
    ('action_helpers', 'skill_visual'): ('.rdata', 0x80117964, 84, 4),
    ('battle_menu', 'command_help'): ('.rdata', 0x80117874, 9, 4),
    ('battle_actions', 'action_count'): ('.rdata', 0x80117D30, 9, 4),
    ('battle_actions', 'command_available'): ('.rdata', 0x80117D58, 9, 4),
    ('battle_actions', 'attack_column'): ('.rdata', 0x80117D80, 9, 4),
    ('inventory', 'effective_stat'): ('.rdata', 0x800114A8, 6, 4),
    ('inventory', 'change_base_stat'): ('.rdata', 0x800114C0, 6, 4),
    ('decisions', 'receive_gift'): ('.rdata', 0x80011624, 5, 4),
    ('decisions', 'choose_request'): ('.rdata', 0x8001163C, 5, 4),
    ('decisions', 'pay_request'): ('.rdata', 0x80011654, 6, 4),
    ('combat', 'talk_result'): ('.rdata', 0x80117D00, 11, 4),
    ('fusion', 'pair'): ('.rdata', 0x80117B18, 5, 4),
    ('growth', 'known_count'): ('.sdata', 0x800B72BC, 4, 1),
    ('encounters', 'group_count'): ('.sdata', 0x800B72A4, 8, 1),
    ('encounters', 'relative_turn'): ('.rdata', 0x8001088C, 8, 4),
    # Three contiguous item_field switches in item ID order.
    ('inventory', 'item_field'): ('.rdata', 0x800113BC, 8 + 10 + 13, 4),
    ('inventory', 'set_gear'): ('.rdata', 0x80011468, 7, 4),
    ('inventory', 'get_gear'): ('.rdata', 0x80011488, 7, 4),
    ('growth', 'reset_unit'): ('.sdata', 0x800B72B4, 4, 2),
    ('inventory', 'sword_count'): ('.sdata', 0x800B72C0, 4, 1),
}


def place_tables(objects, units):
    """Relocate generated constants and jump tables in the selected Main and overlay profiles."""
    result = {}
    for obj in objects:
        if (obj['opt'], obj['aspsxVersion']) != (2, '2.81'):
            continue
        obj['placements'] = {}
        for fn in obj['functions']:
            key = obj['unit'], fn['name']
            if key not in TABLES:
                continue
            address, _, overlay = units[key[0]][2][key[1]]
            profile = ('common', 8) if overlay is None else ('extern', 0)
            if (obj['layout'], obj['gpSize']) != profile:
                continue
            section, destination, count, width = TABLES[key]
            data, = [s for s in obj['dataSections'] if s['name'] == section]
            begin, end = 4*fn['start'], 4*fn['end']
            refs = {r['target']['offset'] for r in obj['relocations']
                    if begin <= r['offset'] < end and r['target'].get('section') == section}
            require(refs, f'Missing table reference in {key}')
            offset = min(refs)
            size = count * width
            require(offset >= 0 and offset+size <= len(data['bytes']), f'Bad table size in {key}')
            for ref in refs:
                require(offset <= ref < offset+size, f'Bad table reference in {key}')
                obj['placements'][fn['name'], section, ref] = destination + ref-offset
            buf = bytearray(data['bytes'][offset:offset+size])
            dispatch = section == '.rdata' and width == 4
            slots = set()
            for rel in data['relocations']:
                pos = rel['offset']-offset
                if not 0 <= pos < size:
                    continue
                t = rel['target']
                require(dispatch and rel['kind'] == 'WORD32' and
                        rel['fieldMask'] == 0xffffffff and t.get('section') == '.text' and
                        begin <= t['offset'] < end and t['offset'] % 4 == 0 and
                        pos % 4 == 0 and pos not in slots, f'Invalid dispatch in {key}')
                struct.pack_into('<I', buf, pos, address + t['offset'] - begin)
                slots.add(pos)
            require(len(slots) == (count if dispatch else 0), f'Incomplete table in {key}')
            require(key not in result, f'Duplicate table in {key}')
            result[key] = bytes(buf)
    require(result.keys() == TABLES.keys(), 'Missing table owner')
    return result


# Resident function pointers, separate from compiler-generated switch tables.
# In order by special index and regular skill ID, respectively.
SKILL_HANDLERS = {
    'special_handlers': """
        level_drain level_drain level_drain special_lower_speed absorb_damage
        barrier_eight barrier_sixteen special_guard sacrifice_enemy call_ally
    """.split(),
    'skill_handlers': """
        drain_mp lower_attack lower_defense lower_speed raise_attack raise_defense
        raise_speed raise_magic special_barrier magic_barrier physical_barrier
        heal_light heal_strong heal_max group_heal_light group_heal_strong
        cure_47 group_cure cure_49 cure_50 cure_51 revive_partial revive_full
        sacrifice_restore give_mp phase_effect exit_area return_area escape_skill
        suppress_encounters skill_61 skill_62 skill_63
    """.split(),
}


def skill_targets(units, image):
    from additional_units import CHECKPOINT_586
    handlers = {n: spec[0] for u in CHECKPOINT_586
                for n, spec in units[u][2].items() if spec[2] is None}
    addresses = set()
    for key, names in SKILL_HANDLERS.items():
        address = units['skill_dispatch'][1][key]
        expected = b''.join(handlers[n].to_bytes(4, 'little') for n in names)
        actual = cc.original(image, (address, address+len(expected), None))
        require(actual == expected, 'Skill dispatch order differs for ' + key)
        addresses.update(handlers[n] for n in names)
    require(len(addresses) == 41 and sum(map(len, SKILL_HANDLERS.values())) == 43,
            'Skill pointer coverage')
    return {('Main', a) for a in addresses}


# Field 12 values 128..153 select the resident item handlers.
ITEM_HANDLERS = (
    'magic_stone', 'overcharge_hp', 'bead', 'restore_both', 'restore_and_cure',
    'item_revive_partial', 'item_revive_full', 'thermos',
    *(['raise_stat_item'] * 6), 'alignment_low_item', 'alignment_high_item',
    'party_item_214', 'party_item_218', 'party_item_219', 'party_item_220',
    'party_item_221', 'party_item_222', 'party_item_224',
    'defeat_first_enemy', 'random_item_effect', 'end_battle_item',
)


def item_targets(units, image):
    handlers = {n: spec[0] for u in ('inventory', 'item_execution', 'item_effects', 'item_wrappers')
                for n, spec in units[u][2].items() if spec[2] is None}
    slots = [handlers[n] for n in ITEM_HANDLERS]
    address = units['item_execution'][1]['item_handlers']
    expected = struct.pack('<26I', *slots)
    require(cc.original(image, (address, address+len(expected), None)) == expected,
            'Item dispatch order differs')
    require(len(set(slots)) == 21, 'Item pointer coverage')
    return {('Main', address) for address in slots}


def enemy_callback(units, image):
    # The allocator receives the update address in a0. Verify the LUI/ADDIU
    # pair and the allocator JAL within the matched OV0 creator on each disc.
    _, symbols, ranges = units['enemy_display']
    code = cc.original(image, ranges['create_enemy_display'])
    hi, lo, call = (struct.unpack_from('<I', code, i)[0] for i in (0x24, 0x40, 0x58))
    require(hi >> 16 == 0x3c04 and lo >> 16 == 0x2484, 'Callback address instructions')
    address = ((hi & 0xffff) << 16) + cc.signed(lo & 0xffff)
    start, _, overlay = ranges['update_enemy_display']
    require(address == start and overlay == 0, 'Enemy callback target')
    require(call >> 26 == 3 and (0x80000000 | (call & 0x03ffffff) << 2)
            == symbols['allocate_display'], 'Enemy callback registration')
    return 'OV0', address


def check_tables(tables, image, units):
    for key, buf in tables.items():
        _, start, _, _ = TABLES[key]
        overlay = units[key[0]][2][key[1]][2]
        require(buf == cc.original(image, (start, start+len(buf), overlay)),
                f'Compiler table differs from the disc in {key}')


def collect(root):
    en, _ = cc.analyze(*cc.load(root, 'en-v1.1'))
    jp, _ = cc.analyze(*cc.load(root, 'jp'))
    cc.prepare()
    units = matching_units()
    objects = cc.compile_candidates(units, common_layout)
    tables = place_tables(objects, units)
    check_tables(tables, en, units)
    check_tables(tables, jp, units)
    for image in (en, jp):
        skill_targets(units, image)
        item_targets(units, image)
        enemy_callback(units, image)
    print('Checked enemy callback registration on both discs.')
    print('Checked 26 resident item pointers on both discs.')
    print('Checked 43 resident skill pointers on both discs.')
    print(f'Checked {sum(map(len, tables.values()))} bytes of generated tables on both discs.')
    rows = cc.select(cc.compare(objects, units, en, jp))
    cc.validate(rows, units)
    compare_previous(rows)
    cases = cc.verify_leaf(objects, units, en)
    require(cases == 71509, 'Incomplete helper checks')
    print(f'{cases:,} helper cases passed', flush=True)
    by_profile = {}
    for obj in objects:
        key = (obj['unit'], obj['opt'], obj['gpSize'], obj['layout'], obj['aspsxVersion'])
        require(key not in by_profile, 'Duplicate compiler profile')
        by_profile[key] = obj
    for r in rows:
        unit, name = r['unit'], r['function']
        _, symbols, specs = units[unit]
        obj = by_profile[unit, r['opt'], r['G'], r['layout'], r['assembler']]
        fn, = [f for f in obj['functions'] if f['name'] == name]
        original = cc.original(en, specs[name])
        built = cc.link(obj, fn, specs[name][0], symbols)
        require(r['result'] == ('exact' if built == original else 'different'), name)
        r['target'] = original.hex()
        r['base'] = built.hex()
    print('Japanese reference shares', sum(r['jp_identical'] for r in rows),
          'of', len(rows), 'original ranges. Only English counts toward the report.')
    return rows


def verify_elf(data, expected):
    """Independently parse the ELF headers, text, names and function boundaries."""
    require(data[:7] == b'\x7fELF\x01\x01\x01', 'Invalid ELF32 LE header')
    require(struct.unpack_from('<HH', data, 16) == (1, 8), 'Expected MIPS ET_REL')
    table, = struct.unpack_from('<I', data, 32)
    require(struct.unpack_from('<HHH', data, 46) == (40, 5, 4), 'Section layout')
    require(len(data) == table + 200, 'Truncated or extended object')
    sh = [struct.unpack_from('<10I', data, table + 40*i) for i in range(5)]

    def section(i):
        off, length = sh[i][4:6]
        require(off + length <= table, 'Section exceeds file')
        return data[off:off+length]

    names = section(4)
    require([names[s[0]:].split(b'\0', 1)[0] for s in sh] ==
            [b'', b'.text', b'.symtab', b'.strtab', b'.shstrtab'], 'Section names')
    text, symbols, strings = section(1), section(2), section(3)
    require(len(symbols) == 16*(len(expected)+1), 'Symbol count')
    pos = 0
    for i, (name, code) in enumerate(expected, 1):
        idx, off, size, info, other, sec = struct.unpack_from('<IIIBBH', symbols, 16*i)
        require(strings[idx:].split(b'\0', 1)[0] == name.encode(), 'Symbol name')
        require((off, size, info, other, sec) == (pos, len(code), 18, 0, 1), name)
        require(text[off:off+size] == code, 'Object text differs for ' + name)
        pos += size
    require(pos == len(text), 'Unaccounted code')


def save_json(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf8', newline='\n')


def write_project(out, rows):
    result = subprocess.run([cc.node_runtime(), cc.ROOT/'tools/matching_report.cjs'],
                            input=json.dumps(rows).encode(), stdout=subprocess.PIPE,
                            cwd=cc.ROOT, check=True)
    package = json.loads(result.stdout)
    report, config = package['report'], package['config']
    m = report['measures']
    counts = cc.summary(rows)
    require(counts['unlinked'] == 0, 'Unresolved symbols')
    require((m['total_functions'], m['matched_functions'], int(m['matched_code']),
             int(m['total_code'])) == (len(rows), counts['exact'], counts['bytes'],
             sum(r['original_bytes'] for r in rows)), 'Report totals disagree')
    expected = {}
    for r in sorted(rows, key=lambda x: x['address']):
        expected.setdefault('sample/'+r['region']+'/'+r['unit'], []).append(r)
    require(len(expected) == len(config['units']) == len(report['units']), 'Unit count')
    for unit, rep in zip(config['units'], report['units']):
        name = unit['name']
        group = expected.pop(name)
        require(rep['name'] == name and rep['metadata'] == unit['metadata'], name)
        require([(f['name'], int(f['size']), f['fuzzy_match_percent']) for f in rep['functions']]
                == [(r['function'], r['original_bytes'], 100 if r['result']=='exact' else 0)
                    for r in group], 'Function results differ for '+name)
        src = Path(group[0]['layout']) / (group[0]['unit']+'.c')
        require(unit['metadata']['source_path'] == 'src/'+src.as_posix(), name)
        dest = out/'src'/src
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(cc.OUT/'compiler-src'/src, dest)
        for side in ['target', 'base']:
            path = unit[side+'_path']
            require(path == 'objects/'+side+'/'+name+'.o', 'Unexpected output path')
            obj = out/path
            obj.parent.mkdir(exist_ok=True, parents=True)
            obj.write_bytes(bytes.fromhex(package['objects'][path]))
            verify_elf(obj.read_bytes(), [(r['function'], bytes.fromhex(r[side])) for r in group])
    require(not expected, 'Missing unit')
    save_json(out/'objdiff.json', config)
    save_json(out/'progress'/'report.json', report)
    save_json(out/'progress'/'reports.json', package['manifest'])
    (out/'index.html').write_text(package['html'], encoding='utf8')
    with zipfile.ZipFile(out/'sample-progress.zip', 'x', zipfile.ZIP_DEFLATED) as z:
        for name in ['reports.json', 'report.json']:
            z.write(out/'progress'/name, name)
    with zipfile.ZipFile(out/'sample-progress.zip') as z:
        require(z.testzip() is None and z.namelist() == ['reports.json', 'report.json'],
                'Report archive verification failed')
    print(f"Checked {2*len(config['units'])} MIPS objects. Exact matches: "
          f"{counts['exact']}/{len(rows)} functions, {counts['bytes']}/{m['total_code']} bytes.")
    return report


def native_check(out, cli, report):
    subprocess.run([cli, 'report', 'generate', '-o', 'native.json'], cwd=out, check=True)
    other = json.loads((out/'native.json').read_bytes())
    def signatures(doc):
        return sorted((u['name'], f['name'], int(f['size']), f.get('fuzzy_match_percent',0)==100)
                      for u in doc['units'] for f in u.get('functions', []))
    require(signatures(other) == signatures(report), 'objdiff function results differ from exact bytes')
    for key in ('total_code', 'matched_code', 'total_functions', 'matched_functions'):
        require(int(other['measures'].get(key,0)) == int(report['measures'][key]),
                'objdiff disagrees on '+key)
    print('Native objdiff cross-check passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?', default=cc.DEFAULT, help='Folder with both discs')
    parser.add_argument('--objdiff', type=Path, help='Optional path to objdiff-cli for a second comparison')
    parser.add_argument('--no-open', action='store_true', help='Do not launch the dashboard')
    args = parser.parse_args()
    cc.OUT.mkdir(exist_ok=True)
    subprocess.run([cc.node_runtime(), cc.ROOT/'tools/test_matching.cjs'], cwd=cc.ROOT, check=True)
    print('Checking English v1.1 and Japanese discs, then compiling the sample.', flush=True)
    rows = collect(args.root)
    # Inherit build's permissions on Windows. Python 3.13+ restricts
    # mkdtemp to the owner, which can lock out the current restricted token.
    out = cc.OUT / ('matching-' + uuid.uuid4().hex[:12])
    out.mkdir(exist_ok=False)
    print('Local build directory:', out, flush=True)
    (out/'.gitignore').write_text('*\n', encoding='ascii')
    report = write_project(out, rows)
    cli = str(args.objdiff.resolve(strict=True)) if args.objdiff else shutil.which('objdiff-cli')
    if cli:
        native_check(out, cli, report)
    else:
        print('objdiff-cli unavailable. Using the strict byte report only.')
    pointer = cc.OUT/'last-matching.txt'
    tmp = out/'pointer.tmp'
    tmp.write_text(str(out)+'\n', encoding='utf8')
    os.replace(tmp, pointer)
    print('PASS - English v1.1 sample only. No files were published.')
    print('Dashboard:', out/'index.html')
    print('Local sample archive:', out/'sample-progress.zip')
    if os.name == 'nt' and not args.no_open:
        try:
            os.startfile(str(out/'index.html'))
        except OSError:
            print('Open the dashboard path above in your browser.')


if __name__ == '__main__':
    main()
