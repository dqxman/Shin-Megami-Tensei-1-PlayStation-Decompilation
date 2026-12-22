ENTRY(level_of)
unpack_six = 0x8004b37c;
item_field = 0x8004b3b8;
present = 0x8004ca5c;
intelligence = 0x8004d040;
magic = 0x8004d06c;
human_stats = 0x8004d854;
refresh = 0x8004db70;
sum_bonuses = 0x8004dcbc;
cap_bonuses = 0x8004dda8;
armor_totals = 0x8004de54;
add_six = 0x8004e7f8;
flag = 0x8004c06c;
rounded = 0x8004e7a0;
limit_bonus = 0x8004dd88;
formation = 0x8004c638;
maximum_hp = 0x8004c92c;
skill_flags = 0x8004b0fc;
multipliers = 0x8004accc;
enemy_level = 0x8004addc;
scale_reward = 0x80123de0;
experience = 0x80123ef0;
money_reward = 0x80123fcc;
mag_reward = 0x80124008;
results = 0x8011a7f8;
special_enemy = 0x80122464;
zero = 0x8009c6bc;
remember = 0x8004ea64;
treasure = 0x801241f4;
mode = 0x801221a4;
fall = 0x8004eb7c;
key = 0x80018f40;
sound = 0x8003ffe4;
confirm = 0x800684e8;
texture = 0x8001df7c;
sprite = 0x8001d534;
panel = 0x8001d478;
caption = 0x80021dbc;
format_qty = 0x8009d4fc;
print_qty = 0x80022394;
party = 0x800b72ac;
work = 0x80125360;
xp_table = 0x800aca78;
defaults = 0x800b72b4;
max_spells = 0x800b72bc;
spell_rows = 0x800acc54;
SECTIONS {
 .fn.level_of 0x80300000 : { *(.fn.level_of) }
 .fn.threshold 0x80301000 : { *(.fn.threshold) }
 .fn.reset_unit 0x80302000 : { *(.fn.reset_unit) }
 .fn.status 0x80303000 : { *(.fn.status) }
 .fn.incapacitated 0x80304000 : { *(.fn.incapacitated) }
 .fn.set_status 0x80305000 : { *(.fn.set_status) }
 .fn.hp 0x80306000 : { *(.fn.hp) }
 .fn.set_hp 0x80307000 : { *(.fn.set_hp) }
 .fn.mp 0x80308000 : { *(.fn.mp) }
 .fn.set_mp 0x80309000 : { *(.fn.set_mp) }
 .fn.max_mp 0x8030a000 : { *(.fn.max_mp) }
 .fn.record_id 0x8030b000 : { *(.fn.record_id) }
 .fn.set_xp 0x8030c000 : { *(.fn.set_xp) }
 .fn.level 0x8030d000 : { *(.fn.level) }
 .fn.set_level 0x8030e000 : { *(.fn.set_level) }
 .fn.eligible 0x8030f000 : { *(.fn.eligible) }
 .fn.marked 0x80310000 : { *(.fn.marked) }
 .fn.known_count 0x80311000 : { *(.fn.known_count) }
 .fn.learn 0x80312000 : { *(.fn.learn) }
 .fn.learned 0x80313000 : { *(.fn.learned) }
 .fn.count_skills 0x80314000 : { *(.fn.count_skills) }
 .fn.defeat 0x80315000 : { *(.fn.defeat) }
 .fn.add_cash_reward 0x80316000 : { *(.fn.add_cash_reward) }
 .fn.cash_reward 0x80317000 : { *(.fn.cash_reward) }
 .fn.add_mag_reward 0x80318000 : { *(.fn.add_mag_reward) }
 .fn.mag_pending 0x80319000 : { *(.fn.mag_pending) }
 .fn.add_award 0x8031a000 : { *(.fn.add_award) }
 .fn.award 0x8031b000 : { *(.fn.award) }
 .fn.allocate 0x8031c000 : { *(.fn.allocate) }
 .rodata : { *(.rodata*) }
}
