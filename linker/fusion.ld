ENTRY(alignment_band)
race = 0x8004abb0;
group = 0x8004ac04;
alignment = 0x8004adb4;
level = 0x8004addc;
category = 0x8004b608;
first = 0x8004b620;
flag = 0x8004c06c;
random_byte = 0x8004e780;
sort_keys = 0x800195fc;
state = 0x8011f7b8;
addresses = 0x80117bf4;
needs = 0x80117b74;
gates = 0x80117b94;
recipe2 = 0x80117bd0;
recipe3 = 0x80117bd8;
changes = 0x80117be4;
mates = 0x8011f35c;
pools = 0x80117b38;
transforms = 0x80117b2c;
law = 0x8011f308;
chaos = 0x8011f314;
SECTIONS {
 .fn.alignment_band 0x80300000 : { *(.fn.alignment_band) }
 .fn.preview 0x80301000 : { *(.fn.preview) }
 .fn.pair 0x80302000 : { *(.fn.pair) }
 .fn.human 0x80303000 : { *(.fn.human) }
 .fn.dark 0x80304000 : { *(.fn.dark) }
 .fn.family 0x80305000 : { *(.fn.family) }
 .fn.triple 0x80306000 : { *(.fn.triple) }
 .fn.ordinary_three 0x80307000 : { *(.fn.ordinary_three) }
 .fn.one_element 0x80308000 : { *(.fn.one_element) }
 .fn.two_elements 0x80309000 : { *(.fn.two_elements) }
 .fn.three_elements 0x8030a000 : { *(.fn.three_elements) }
 .fn.reject 0x8030b000 : { *(.fn.reject) }
 .fn.slime 0x8030c000 : { *(.fn.slime) }
 .fn.cerberus 0x8030d000 : { *(.fn.cerberus) }
 .fn.inputs_allowed 0x8030e000 : { *(.fn.inputs_allowed) }
 .fn.output_allowed 0x8030f000 : { *(.fn.output_allowed) }
 .fn.find_level 0x80310000 : { *(.fn.find_level) }
 .fn.capped 0x80311000 : { *(.fn.capped) }
 .fn.strict 0x80312000 : { *(.fn.strict) }
 .fn.order_three 0x80313000 : { *(.fn.order_three) }
 .fn.swap_ids 0x80314000 : { *(.fn.swap_ids) }
 .fn.recipe 0x80315000 : { *(.fn.recipe) }
 .fn.recipe_two 0x80316000 : { *(.fn.recipe_two) }
 .fn.recipe_three 0x80317000 : { *(.fn.recipe_three) }
 .fn.has_pascal 0x80318000 : { *(.fn.has_pascal) }
 .fn.all_undead 0x80319000 : { *(.fn.all_undead) }
 .fn.high_group 0x8031a000 : { *(.fn.high_group) }
 .fn.group_check 0x8031b000 : { *(.fn.group_check) }
 .fn.repeats 0x8031c000 : { *(.fn.repeats) }
 .fn.is_element 0x8031d000 : { *(.fn.is_element) }
 .fn.element_pair 0x8031e000 : { *(.fn.element_pair) }
 .fn.shift_amount 0x8031f000 : { *(.fn.shift_amount) }
 .fn.partners 0x80320000 : { *(.fn.partners) }
 .fn.shift 0x80321000 : { *(.fn.shift) }
 .fn.classify 0x80322000 : { *(.fn.classify) }
 .fn.table 0x80323000 : { *(.fn.table) }
 .rodata : { *(.rodata*) }
}
