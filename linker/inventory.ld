ENTRY(buy_value)
flag = 0x8004c06c;
rounded = 0x8004e7a0;
limit_bonus = 0x8004dd88;
find_pos = 0x8004cbb0;
back_row = 0x8004cbec;
formation = 0x8004c638;
status_mask = 0x8004c85c;
maximum_hp = 0x8004c92c;
full = 0x8004d300;
fill_hp = 0x8004d358;
restore_hp = 0x8004d3d0;
restore_mp = 0x8004d538;
affinity = 0x8004aaa0;
resolve = 0x8004d59c;
disabled = 0x8004c87c;
full_mp = 0x8004d32c;
heal = 0x8004d42c;
party = 0x800b72ac;
prices = 0x800a82b4;
gear = 0x800a86b4;
other = 0x800a8ef4;
triples = 0x800ac9f0;
gem_map = 0x800aca10;
check_ids = 0x800b72c0;
fill = 0x8009c7dc;
zero = 0x8009c6bc;
SECTIONS {
 .fn.buy_value 0x80300000 : { *(.fn.buy_value) }
 .fn.sell_value 0x80301000 : { *(.fn.sell_value) }
 .fn.category 0x80302000 : { *(.fn.category) }
 .fn.unpack_six 0x80303000 : { *(.fn.unpack_six) }
 .fn.item_field 0x80304000 : { *(.fn.item_field) }
 .fn.gem_result 0x80305000 : { *(.fn.gem_result) }
 .fn.gem_item 0x80306000 : { *(.fn.gem_item) }
 .fn.wearer_code 0x80307000 : { *(.fn.wearer_code) }
 .fn.present 0x80308000 : { *(.fn.present) }
 .fn.marked_items 0x80309000 : { *(.fn.marked_items) }
 .fn.set_gear 0x8030a000 : { *(.fn.set_gear) }
 .fn.get_gear 0x8030b000 : { *(.fn.get_gear) }
 .fn.attack 0x8030c000 : { *(.fn.attack) }
 .fn.accuracy 0x8030d000 : { *(.fn.accuracy) }
 .fn.magic_attack 0x8030e000 : { *(.fn.magic_attack) }
 .fn.magic_effect 0x8030f000 : { *(.fn.magic_effect) }
 .fn.evasion 0x80310000 : { *(.fn.evasion) }
 .fn.defense 0x80311000 : { *(.fn.defense) }
 .fn.strength 0x80312000 : { *(.fn.strength) }
 .fn.intelligence 0x80313000 : { *(.fn.intelligence) }
 .fn.magic 0x80314000 : { *(.fn.magic) }
 .fn.vitality 0x80315000 : { *(.fn.vitality) }
 .fn.agility 0x80316000 : { *(.fn.agility) }
 .fn.luck 0x80317000 : { *(.fn.luck) }
 .fn.human_count 0x80318000 : { *(.fn.human_count) }
 .fn.human_stats 0x80319000 : { *(.fn.human_stats) }
 .fn.refresh 0x8031a000 : { *(.fn.refresh) }
 .fn.row_scale 0x8031b000 : { *(.fn.row_scale) }
 .fn.refresh_row 0x8031c000 : { *(.fn.refresh_row) }
 .fn.sum_bonuses 0x8031d000 : { *(.fn.sum_bonuses) }
 .fn.cap_bonuses 0x8031e000 : { *(.fn.cap_bonuses) }
 .fn.armor_totals 0x8031f000 : { *(.fn.armor_totals) }
 .fn.bag_count 0x80320000 : { *(.fn.bag_count) }
 .fn.owned_count 0x80321000 : { *(.fn.owned_count) }
 .fn.change_count 0x80322000 : { *(.fn.change_count) }
 .fn.any_regular 0x80323000 : { *(.fn.any_regular) }
 .fn.gem_count 0x80324000 : { *(.fn.gem_count) }
 .fn.filter_bag 0x80325000 : { *(.fn.filter_bag) }
 .fn.alignment 0x80326000 : { *(.fn.alignment) }
 .fn.add_six 0x80327000 : { *(.fn.add_six) }
 .fn.sword_count 0x80328000 : { *(.fn.sword_count) }
 .fn.marked 0x80329000 : { *(.fn.marked) }
 .fn.first_bit 0x8032a000 : { *(.fn.first_bit) }
 .fn.members 0x8032b000 : { *(.fn.members) }
 .fn.equipped_count 0x8032c000 : { *(.fn.equipped_count) }
 .fn.magic_stone 0x8032d000 : { *(.fn.magic_stone) }
 .fn.bead 0x8032e000 : { *(.fn.bead) }
 .fn.thermos 0x8032f000 : { *(.fn.thermos) }
 .fn.can_wear 0x80330000 : { *(.fn.can_wear) }
 .fn.sex_check 0x80331000 : { *(.fn.sex_check) }
 .fn.align_check 0x80332000 : { *(.fn.align_check) }
 .rodata : { *(.rodata*) }
}
