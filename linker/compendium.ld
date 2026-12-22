ENTRY(base_hp)
records = 0x800b72a0;
extras = 0x800a9a2c;
skills = 0x800a9554;
items = 0x800a51a8;
names = 0x800a3f20;
magic = 0x800a5b18;
races = 0x800a5e3c;
rounded_div = 0x8004e7a0;
choose_column = 0x8004aadc;
exchange = 0x8004b608;
SECTIONS {
 .fn.base_hp 0x80300000 : { *(.fn.base_hp) }
 .fn.base_mp 0x80301000 : { *(.fn.base_mp) }
 .fn.race_id 0x80302000 : { *(.fn.race_id) }
 .fn.exchange_group 0x80303000 : { *(.fn.exchange_group) }
 .fn.affinity_row 0x80304000 : { *(.fn.affinity_row) }
 .fn.attack_pattern 0x80305000 : { *(.fn.attack_pattern) }
 .fn.formation_code 0x80306000 : { *(.fn.formation_code) }
 .fn.record_low 0x80307000 : { *(.fn.record_low) }
 .fn.experience_code 0x80308000 : { *(.fn.experience_code) }
 .fn.drop_code 0x80309000 : { *(.fn.drop_code) }
 .fn.money_code 0x8030a000 : { *(.fn.money_code) }
 .fn.mag_code 0x8030b000 : { *(.fn.mag_code) }
 .fn.drop_item 0x8030c000 : { *(.fn.drop_item) }
 .fn.alignment_byte 0x8030d000 : { *(.fn.alignment_byte) }
 .fn.skill_affinity 0x8030e000 : { *(.fn.skill_affinity) }
 .fn.skill_flags 0x8030f000 : { *(.fn.skill_flags) }
 .fn.skill_cost 0x80310000 : { *(.fn.skill_cost) }
 .fn.skill_effect 0x80311000 : { *(.fn.skill_effect) }
 .fn.skill_power 0x80312000 : { *(.fn.skill_power) }
 .fn.item_text 0x80313000 : { *(.fn.item_text) }
 .fn.demon_text 0x80314000 : { *(.fn.demon_text) }
 .fn.skill_text 0x80315000 : { *(.fn.skill_text) }
 .fn.race_text 0x80316000 : { *(.fn.race_text) }
 .fn.derive_stats 0x80317000 : { *(.fn.derive_stats) }
 .fn.refresh_stats 0x80318000 : { *(.fn.refresh_stats) }
 .fn.count_from_row 0x80319000 : { *(.fn.count_from_row) }
 .fn.normal_count 0x8031a000 : { *(.fn.normal_count) }
 .rodata : { *(.rodata*) }
}
