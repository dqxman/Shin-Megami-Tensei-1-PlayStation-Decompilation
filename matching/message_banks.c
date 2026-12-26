/* Resident text banks. The header and record offsets count halfwords. */
typedef unsigned char u8;
typedef unsigned short u16;
extern u16 *banks[];

void set_text_bank(int bank, u16 *data) {
    banks[bank] = data;
}

u16 *bank_entry(int bank, int index) {
    u16 *base = banks[bank];
    return base + base[0] + base[index + 1];
}

u16 *primary_text(int index) {
    return bank_entry(0, index);
}

void load_text_bank(int bank, u16 *data) {
    set_text_bank(bank, data);
}

u16 *lookup_text(int bank, int index) {
    return bank_entry(bank, index);
}

void load_bank_two(u16 *data) {
    set_text_bank(2, data);
}

u16 *bank_two_text(int index) {
    return bank_entry(2, index);
}

u16 *bank_two_extra(int index) {
    return bank_entry(2, index + 256);
}

u16 *battle_string(int index) {
    return bank_entry(1, index);
}

void load_bank_three(u16 *data) {
    set_text_bank(3, data);
}

u16 *bank_three_text(int row, int column) {
    u8 *base = (u8 *)banks[3];
    int index = base[row * 12 + column];
    u16 *header = (u16 *)(base + 492);
    return header + header[0] + header[index + 1];
}

u16 *battle_text_9(int index) {
    return battle_string(index + 9);
}

u16 *battle_text(int index) {
    return battle_string(index);
}

u16 *battle_text_28(int index) {
    return battle_string(index + 28);
}
