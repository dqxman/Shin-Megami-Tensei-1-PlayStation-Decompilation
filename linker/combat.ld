ENTRY(sort_pairs)
party = 0x800b72ac;
work = 0x80125360;
records = 0x800b72a0;
moon = 0x80011450;
affinities = 0x800a9034;
conflicts = 0x800acc08;
factors = 0x80125250;
special = 0x80117cf0;
skills = 0x800a9554;
random15 = 0x8009c80c;
rounded_div = 0x8004e7a0;
slot_group = 0x80122158;
gear = 0x8004b3b8;
special_skill = 0x80050790;
attack_column = 0x80124c0c;
dungeon_mode = 0x80044114;
exit_blocked = 0x8002f5e0;
talk_target = 0x801245bc;
mark_slot = 0x8004c8f0;
deactivate = 0x8004cb04;
adjust_count = 0x80117f70;
clean_group = 0x8012232c;
clean_ui = 0x80117f2c;
current_slot = 0x80124594;
reinforce = 0x80123b1c;
free_slot = 0x8004e268;
copy_enemy = 0x8004bed8;
SECTIONS {
 .fn.sort_pairs 0x80300000 : { *(.fn.sort_pairs) }
 .fn.find_position 0x80301000 : { *(.fn.find_position) }
 .fn.back_row 0x80302000 : { *(.fn.back_row) }
 .fn.phase_value 0x80303000 : { *(.fn.phase_value) }
 .fn.initiative 0x80304000 : { *(.fn.initiative) }
 .fn.build_queue 0x80305000 : { *(.fn.build_queue) }
 .fn.turn_slot 0x80306000 : { *(.fn.turn_slot) }
 .fn.last_turn 0x80307000 : { *(.fn.last_turn) }
 .fn.count_live 0x80308000 : { *(.fn.count_live) }
 .fn.living_enemies 0x80309000 : { *(.fn.living_enemies) }
 .fn.random_opponent 0x8030a000 : { *(.fn.random_opponent) }
 .fn.rank_party 0x8030b000 : { *(.fn.rank_party) }
 .fn.passes_accuracy 0x8030c000 : { *(.fn.passes_accuracy) }
 .fn.escape_result 0x8030d000 : { *(.fn.escape_result) }
 .fn.affinity_nibble 0x8030e000 : { *(.fn.affinity_nibble) }
 .fn.resolve_affinity 0x8030f000 : { *(.fn.resolve_affinity) }
 .fn.scale_effect 0x80310000 : { *(.fn.scale_effect) }
 .fn.physical_base 0x80311000 : { *(.fn.physical_base) }
 .fn.skill_base 0x80312000 : { *(.fn.skill_base) }
 .fn.status_attempt 0x80313000 : { *(.fn.status_attempt) }
 .fn.can_inflict 0x80314000 : { *(.fn.can_inflict) }
 .fn.raw_hp_delta 0x80315000 : { *(.fn.raw_hp_delta) }
 .fn.hp_delta 0x80316000 : { *(.fn.hp_delta) }
 .fn.hp_to_max 0x80317000 : { *(.fn.hp_to_max) }
 .fn.mp_delta 0x80318000 : { *(.fn.mp_delta) }
 .fn.mp_to_max 0x80319000 : { *(.fn.mp_to_max) }
 .fn.reward_scale 0x8031a000 : { *(.fn.reward_scale) }
 .fn.experience 0x8031b000 : { *(.fn.experience) }
 .fn.money_reward 0x8031c000 : { *(.fn.money_reward) }
 .fn.mag_reward 0x8031d000 : { *(.fn.mag_reward) }
 .fn.item_roll 0x8031e000 : { *(.fn.item_roll) }
 .fn.extra_roll 0x8031f000 : { *(.fn.extra_roll) }
 .fn.add_money 0x80320000 : { *(.fn.add_money) }
 .fn.add_mag 0x80321000 : { *(.fn.add_mag) }
 .fn.talk_result 0x80322000 : { *(.fn.talk_result) }
 .rodata : { *(.rodata*) }
}
