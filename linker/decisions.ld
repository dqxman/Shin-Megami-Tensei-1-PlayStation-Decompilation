ENTRY(choose_column)
party = 0x800b72ac;
work = 0x80125360;
records = 0x800b72a0;
store = 0x800b72b0;
skill_table = 0x800a9554;
families = 0x800a9a04;
targets = 0x8010d7c8;
counter = 0x801251d0;
resources = 0x800ad244;
chances = 0x800ad374;
points = 0x800ad390;
classes = 0x800aca1c;
draw = 0x8004e780;
flag = 0x8004c06c;
clear_flag = 0x8004c0b4;
adjust_alignment = 0x8004e648;
on_list = 0x8004b638;
live = 0x80122308;
give_money = 0x8004c724;
give_mag = 0x8004c790;
item_count = 0x8004e304;
adjust_item = 0x8004e364;
SECTIONS {
 .fn.choose_column 0x80300000 : { *(.fn.choose_column) }
 .fn.pattern 0x80301000 : { *(.fn.pattern) }
 .fn.choice 0x80302000 : { *(.fn.choice) }
 .fn.skill_at 0x80303000 : { *(.fn.skill_at) }
 .fn.target_type 0x80304000 : { *(.fn.target_type) }
 .fn.can_act 0x80305000 : { *(.fn.can_act) }
 .fn.full_hp 0x80306000 : { *(.fn.full_hp) }
 .fn.support_target 0x80307000 : { *(.fn.support_target) }
 .fn.enemy_commands 0x80308000 : { *(.fn.enemy_commands) }
 .fn.talk_profile 0x80309000 : { *(.fn.talk_profile) }
 .fn.group_base 0x8030a000 : { *(.fn.group_base) }
 .fn.first_active 0x8030b000 : { *(.fn.first_active) }
 .fn.score_a 0x8030c000 : { *(.fn.score_a) }
 .fn.score_b 0x8030d000 : { *(.fn.score_b) }
 .fn.change_a 0x8030e000 : { *(.fn.change_a) }
 .fn.change_b 0x8030f000 : { *(.fn.change_b) }
 .fn.change_selected 0x80310000 : { *(.fn.change_selected) }
 .fn.talk_resource 0x80311000 : { *(.fn.talk_resource) }
 .fn.alignment_band 0x80312000 : { *(.fn.alignment_band) }
 .fn.compatible 0x80313000 : { *(.fn.compatible) }
 .fn.find_in_roster 0x80314000 : { *(.fn.find_in_roster) }
 .fn.opening 0x80315000 : { *(.fn.opening) }
 .fn.roster_branch 0x80316000 : { *(.fn.roster_branch) }
 .fn.chance_branch 0x80317000 : { *(.fn.chance_branch) }
 .fn.level_branch 0x80318000 : { *(.fn.level_branch) }
 .fn.formation_branch 0x80319000 : { *(.fn.formation_branch) }
 .fn.gate_a 0x8031a000 : { *(.fn.gate_a) }
 .fn.gate_b 0x8031b000 : { *(.fn.gate_b) }
 .fn.gift_amount 0x8031c000 : { *(.fn.gift_amount) }
 .fn.request_amount 0x8031d000 : { *(.fn.request_amount) }
 .fn.receive_gift 0x8031e000 : { *(.fn.receive_gift) }
 .fn.choose_request 0x8031f000 : { *(.fn.choose_request) }
 .fn.pay_request 0x80320000 : { *(.fn.pay_request) }
 .fn.finish_talk 0x80321000 : { *(.fn.finish_talk) }
 .rodata : { *(.rodata*) }
}
