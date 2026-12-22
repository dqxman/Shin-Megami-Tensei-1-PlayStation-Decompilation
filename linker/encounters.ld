ENTRY(relative_turn)
field = 0x800b7404;
party = 0x800b72ac;
records = 0x800b72a0;
map_info = 0x800b6f44;
work = 0x80125360;
enemies = 0x800a91d4;
rates = 0x800a2774;
offsets = 0x800b72a4;
divisor = 0x80011460;
random15 = 0x8009c80c;
tile = 0x8002ca84;
behind_check = 0x8002f4a0;
dungeon_position = 0x8002f734;
field_position = 0x80017164;
field_region = 0x800458a8;
secondary = 0x8004af48;
clear_memory = 0x8009c6bc;
slot_a = 0x8004ccb0;
slot_b = 0x8006b91c;
finish_stats = 0x8004b9b8;
SECTIONS {
 .fn.relative_turn 0x80300000 : { *(.fn.relative_turn) }
 .fn.take_battle_request 0x80301000 : { *(.fn.take_battle_request) }
 .fn.tile_allows_check 0x80302000 : { *(.fn.tile_allows_check) }
 .fn.flag 0x80303000 : { *(.fn.flag) }
 .fn.area_type 0x80304000 : { *(.fn.area_type) }
 .fn.area_parameter 0x80305000 : { *(.fn.area_parameter) }
 .fn.dungeon_region 0x80306000 : { *(.fn.dungeon_region) }
 .fn.area_rate 0x80307000 : { *(.fn.area_rate) }
 .fn.random_byte 0x80308000 : { *(.fn.random_byte) }
 .fn.rounded_div 0x80309000 : { *(.fn.rounded_div) }
 .fn.set_meter 0x8030a000 : { *(.fn.set_meter) }
 .fn.add_meter 0x8030b000 : { *(.fn.add_meter) }
 .fn.get_meter 0x8030c000 : { *(.fn.get_meter) }
 .fn.level_byte 0x8030d000 : { *(.fn.level_byte) }
 .fn.contains_lower 0x8030e000 : { *(.fn.contains_lower) }
 .fn.suppressed 0x8030f000 : { *(.fn.suppressed) }
 .fn.meter_delta 0x80310000 : { *(.fn.meter_delta) }
 .fn.step_delta 0x80311000 : { *(.fn.step_delta) }
 .fn.step_meter 0x80312000 : { *(.fn.step_meter) }
 .fn.low_four_check 0x80313000 : { *(.fn.low_four_check) }
 .fn.gated_check 0x80314000 : { *(.fn.gated_check) }
 .fn.alternate_check 0x80315000 : { *(.fn.alternate_check) }
 .fn.meter_check 0x80316000 : { *(.fn.meter_check) }
 .fn.pick_enemy 0x80317000 : { *(.fn.pick_enemy) }
 .fn.size_code 0x80318000 : { *(.fn.size_code) }
 .fn.group_count 0x80319000 : { *(.fn.group_count) }
 .fn.init_enemy 0x8031a000 : { *(.fn.init_enemy) }
 .fn.reset_round_fields 0x8031b000 : { *(.fn.reset_round_fields) }
 .fn.two_groups 0x8031c000 : { *(.fn.two_groups) }
 .fn.slot_group 0x8031d000 : { *(.fn.slot_group) }
 .rodata : { *(.rodata*) }
}
