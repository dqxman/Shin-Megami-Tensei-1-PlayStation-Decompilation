ENTRY(select_movie)
atlus = 0x80011164;
opening1 = 0x80011174;
opening2 = 0x80011180;
game_over = 0x80011190;
terminal = 0x800111a0;
kongo = 0x800111b0;
ending = 0x800111c0;
play_stream = 0x800461a0;
SECTIONS {
    .text 0x80046ff0 : { *(.text .text.*) }
    .rodata 0x80048000 : { *(.rodata .rodata.* .sdata .sdata.*) }
}
