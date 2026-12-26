/* Resident formation maintenance and field status updates. */
typedef unsigned char u8;
typedef unsigned short u16;
u8 *party;
extern int formation(int), eligible(int), status(int), present(int), flag(unsigned);
extern void refresh_row(int), fall(int), set_status(int, int);
extern int hp_delta(int, int), hp(int);
#define POSITION(i) (*(short *)(party + 0xbf0 + 2 * (i)))
#define NEXT(i) (*(short *)(party + 0xbfc + 2 * (i)))

/* Only valid stat selectors 0..5 are used by these two callers. */
extern int read_stat(int, int), two_groups(void);

int highest_party_stat(int stat) {
    int i, best = 0;
    for (i = 0; i < 6; i++) {
        u8 *p = party;
        int slot;
        p += i * 2;
        slot = *(short *)(p + 0xbf0);
        if (slot >= 0) {
            int value = (u16)read_stat(slot, stat);
            if (best < value)
                best = value;
        }
    }
    return best;
}

int highest_enemy_stat(int stat) {
    int best = read_stat(16, stat);
    if (two_groups()) {
        int value = (u16)read_stat(20, stat);
        if (best < value)
            best = value;
    }
    return best;
}

int first_eligible_human(void) {
    int i;
    for (i = 0; i < 4; i++)
        if (eligible(i))
            return i;
    return 0;
}

int human_limit(void) {
    int limit = 3;
    if (flag(240))
        limit = 4;
    return limit;
}

int formation_size(void) {
    int i, n = 0;
    for (i = 0; i < 6; i++)
        if (POSITION(i) >= 0)
            n++;
    return n;
}

int preview_formation(void) {
    int i;
    short *old = (short *)party;
    short *next;
    for (i = 0; i < 6; i++)
        old[0xbfc/2 + i] = old[0xbf0/2 + i];
    next = (short *)(party + 0xbfc);
    for (i = 0; i < 3; i++) {
        int front = next[i], back = next[i + 3];
        if (front < 0) {
            if (back >= 0) {
                next[i] = back;
                next[i + 3] = -1;
            }
        } else if (back >= 0 && (status(front) & 0xe000) && !(status(back) & 0xe000)) {
            next[i] = back;
            next[i + 3] = front;
        }
    }
    for (i = 0; i < 6; i++)
        if (NEXT(i) != POSITION(i))
            return 1;
    return 0;
}

int apply_formation(void) {
    int changed = preview_formation(), i;
    if (changed) {
        for (i = 0; i < 6; i++) {
            u8 *p = party;
            int slot;
            p += i * 2;
            slot = *(short *)(p + 0xbf0) = *(short *)(p + 0xbfc);
            if (slot < 0)
                continue;
            if (slot < 4)
                refresh_row(slot);
        }
    }
    return changed;
}

int check_survivors(void) {
    int i, n = 0;
    for (i = 0; i < 6; i++) {
        int slot = (short)formation(i);
        if (slot >= 4 && (status(slot) & 0xc000))
            fall(slot);
    }
    apply_formation();
    for (i = 0; i < 4; i++)
        if (present(i) && !(status(i) & 0xe000))
            return 1;
    for (i = 0; i < 4; i++)
        if (present(i))
            n++;
    return !n;
}

int field_damage(int phase) {
    int result = 0;
    int i;
    phase &= 255;
    for (i = 0; i < 6; i++) {
        int slot = formation(i);
        if (slot >= 0) {
            int state = status(slot);
            if (state & 0xc000)
                continue;
            if (((state & 0x1100) && (phase & 1)) ||
                ((state & 0x800) && (phase & 3) == 3)) {
                hp_delta(slot, -1);
                result |= 1;
            }
            if ((short)hp(slot) <= 0) {
                set_status(slot, (status(slot) & 0x8100) | 0x4000);
                if (slot >= 4) {
                    fall(slot);
                    result |= 2;
                } else {
                    result |= 4;
                }
            }
        }
    }
    return (short)result;
}

typedef struct { short count, key; } Pair;
extern void sort_pairs(u16, u16, Pair *);

void sort_party_items(void) {
    Pair list[256];
    u8 *bag = party + 0xc08;
    int i;
    for (i = 0; i < 256; i++) {
        list[i].count = bag[2*i + 1];
        list[i].key = bag[2*i];
    }
    sort_pairs(0, 256, list);
    bag = party + 0xc08;
    for (i = 0; i < 256; i++) {
        bag[2*i] = list[i].key;
        bag[2*i + 1] = list[i].count;
    }
}
