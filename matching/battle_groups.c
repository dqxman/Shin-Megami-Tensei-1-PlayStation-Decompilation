/* OV0. Group numbers in this path are zero-based. */
typedef unsigned char u8;
typedef unsigned short u16;
extern u8 *work, *party;
extern int two_groups(void), count_live(int, int);
#define HALF(p, n) (*(short *)((p) + (n)))
#define BITS(p, n) (*(u16 *)((p) + (n)))
#define WORD(p, n) (*(int *)((p) + (n)))

int enemy_group(int slot) {
    if (two_groups() && slot >= 20)
        return 1;
    return 0;
}

int enemy_base(int group) {
    if (two_groups() && group == 1)
        return 20;
    return 16;
}

int group_living(int group) {
    int start = 16, count;
    if (two_groups()) {
        if (group == 1)
            start = 20;
        count = 4;
    } else {
        count = 8;
    }
    return count_live(start, count);
}

void set_group_slot(int index, int slot) {
    u8 *p = work;
    p += index * 4;
    WORD(p, 224) = slot;
}

int group_slot(int index) {
    u8 *p = work;
    p += index * 4;
    return WORD(p, 224);
}

int fallback_group(int index) {
    int group = enemy_group(group_slot((short)index));
    short result = group;
    if (!group_living((short)group))
        result = group ^ 1;
    return (short)result != 0;
}

int battle_position(int index) {
    u8 *p = party;
    p += 2 * index;
    return HALF(p, 0xbf0);
}

int enemy_side(int slot) {
    return slot >= 16;
}

int ranked_slot(int index) {
    u8 *p = work;
    p += 4 * (short)index;
    return HALF(p, 172);
}

int ranking_mode(void) {
    return WORD(work, 216);
}

void set_ranking_mode(int mode) {
    WORD(work, 216) = mode;
}

void clear_battle_flags(int mask) {
    BITS(work, 0) &= ~mask;
}

void add_battle_total(int amount) {
    BITS(work, 84) += amount;
}

int battle_total(void) {
    return HALF(work, 84);
}

void set_battle_entry(int index, int value) {
    u8 *p = work;
    p += 2 * index;
    HALF(p, 86) = value;
}

int battle_entry(int index) {
    u8 *p = work;
    p += 2 * index;
    return HALF(p, 86);
}

extern void mask_status(int, int);

void clear_battle_conditions(void) {
    int i;
    for (i = 0; i < 6; i++) {
        u8 *p = party;
        int slot;
        p += i * 2;
        slot = HALF(p, 0xbf0);
        if (slot >= 0) {
            u16 mask = slot < 4 ? 219 : 155;
            mask_status(slot, (u16)~mask);
        }
    }
}

extern int command(int);
extern void publish_command(int, int);

void publish_party_commands(u8 *context) {
    short i;
    for (i = 0; i < 16; i++)
        publish_command(i, (u16)command(i));
}
