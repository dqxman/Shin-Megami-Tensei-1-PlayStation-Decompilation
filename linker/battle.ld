ENTRY(battle_start)
battle_context = 0x800b7404;
battle_start_label = 0x800108fc;
update_field_motion = 0x8003102c;
update_field_objects = 0x80029398;
debug_print = 0x800923b4;
SECTIONS {
    .text 0x8003022c : ALIGN(4) SUBALIGN(4) { *(.text .text.*) }
}
