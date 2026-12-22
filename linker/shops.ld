ENTRY(stock)
buy_value = 0x8004b1c4;
sell_value = 0x8004b228;
category = 0x8004b2c4;
unpack_six = 0x8004b37c;
item_field = 0x8004b3b8;
wearer_code = 0x8004c9e4;
present = 0x8004ca5c;
set_gear = 0x8004cdfc;
get_gear = 0x8004ce78;
human_count = 0x8004d764;
human_stats = 0x8004d854;
refresh = 0x8004db70;
row_scale = 0x8004dbd8;
refresh_row = 0x8004dc84;
sum_bonuses = 0x8004dcbc;
cap_bonuses = 0x8004dda8;
armor_totals = 0x8004de54;
owned_count = 0x8004e304;
change_count = 0x8004e364;
any_regular = 0x8004e3d0;
alignment = 0x8004e600;
add_six = 0x8004e7f8;
members = 0x800642a0;
equipped_count = 0x80064570;
flag = 0x8004c06c;
rounded = 0x8004e7a0;
limit_bonus = 0x8004dd88;
find_pos = 0x8004cbb0;
back_row = 0x8004cbec;
add_money = 0x8004c724;
message_total = 0x8004e914;
message_item = 0x8004e9d8;
party = 0x800b72ac;
stock_ptrs = 0x800a8214;
SECTIONS {
 .fn.stock 0x80300000 : { *(.fn.stock) }
 .fn.has_cash 0x80301000 : { *(.fn.has_cash) }
 .fn.cash 0x80302000 : { *(.fn.cash) }
 .fn.filter_owned 0x80303000 : { *(.fn.filter_owned) }
 .fn.swap_slot 0x80304000 : { *(.fn.swap_slot) }
 .fn.wearing_any 0x80305000 : { *(.fn.wearing_any) }
 .fn.line_total 0x80306000 : { *(.fn.line_total) }
 .fn.worn_needed 0x80307000 : { *(.fn.worn_needed) }
 .fn.default_qty 0x80308000 : { *(.fn.default_qty) }
 .fn.set_quote 0x80309000 : { *(.fn.set_quote) }
 .fn.commit_buy 0x8030a000 : { *(.fn.commit_buy) }
 .fn.commit_sell 0x8030b000 : { *(.fn.commit_sell) }
 .fn.has_goods 0x8030c000 : { *(.fn.has_goods) }
 .fn.special_list 0x8030d000 : { *(.fn.special_list) }
 .fn.fits 0x8030e000 : { *(.fn.fits) }
 .fn.slot_for 0x8030f000 : { *(.fn.slot_for) }
 .fn.affordable 0x80310000 : { *(.fn.affordable) }
 .fn.gear_mask 0x80311000 : { *(.fn.gear_mask) }
 .fn.ceiling 0x80312000 : { *(.fn.ceiling) }
 .fn.sell_limit 0x80313000 : { *(.fn.sell_limit) }
 .fn.worn_lock 0x80314000 : { *(.fn.worn_lock) }
 .fn.quantity 0x80315000 : { *(.fn.quantity) }
 .fn.set_mode 0x80316000 : { *(.fn.set_mode) }
 .fn.active_list 0x80317000 : { *(.fn.active_list) }
 .fn.chosen 0x80318000 : { *(.fn.chosen) }
 .fn.has_gear 0x80319000 : { *(.fn.has_gear) }
 .rodata : { *(.rodata*) }
}
