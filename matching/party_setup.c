/* Resident initialization, equipment defaults and flag lists. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { short id, key; } Pair;
typedef struct { u8 item[21]; } Loadouts;
u8 *party;
extern const Loadouts starting_equipment;
extern const u8 priorities[];
extern void zero(void *, int), reset_unit(u8 *, int), set_flag(unsigned);
extern void refresh_row(int), set_hp(int, int), set_mp(int, int);
extern int maximum_hp(int), max_mp(int);
extern void set_party_field_1294(int), reset_commands(void);
extern void save_location_1(int, int, int, int);
extern void refresh(int), set_gear(int, unsigned, int), sort_pairs(u16, u16, Pair *);

void initialize_party(void) {
    int i;
    zero(party, 5948);
    for (i = 0; i < 256; i++) {
        u8 *p = party;
        p += 2*i;
        p[0xc08] = i;
    }
    for (i = 0; i < 24; i++) {
        reset_unit(party + 124*i, i);
    }
    {
        int empty = -1;
        short *p = (short *)party;
        for (i = 5; i >= 0; i--)
            p[0xbf0/2 + i] = empty;
    }
    set_flag(255);
    for (i = 0; i < 6; i++) {
        refresh_row(i);
        set_hp(i, (short)maximum_hp(i));
        set_mp(i, (short)max_mp(i));
    }
    set_party_field_1294(5);
    reset_commands();
    save_location_1(0, 1, 0, 2);
}

void starting_gear(int slot) {
    Loadouts gear = starting_equipment;
    int row = slot - 1, i;
    if (row >= 0) {
        for (i = 0; i < 7; i++) {
            set_gear(slot, i, gear.item[row*7 + i]);
            refresh(slot);
        }
    }
}

int bit_e4e(unsigned index) {
    if (index >= 256)
        return 0;
    {
        u8 *p = party;
        p += index >> 3;
        return (p[0xe4e] >> (index & 7)) & 1;
    }
}

int list_flagged(int column, short *out) {
    Pair list[256];
    const u8 *table = priorities;
    int i, count = 0;
    for (i = 0; i < 256; i++) {
        if (bit_e4e(i)) {
            list[count].id = i;
            {
                int key = i;
                if (column)
                    key = table[3*i + column - 1];
                list[count].key = key;
            }
            count++;
        }
    }
    sort_pairs(0, (u16)count, list);
    for (i = 0; i < count; i++)
        out[i] = list[i].id;
    out[i] = -1;
    return count;
}

void write_name(int index, const u16 *name) {
    int i;
    int offset = 18*index;
    u8 *p = party;
    u16 *dest;
    p += 0xba8 + offset;
    dest = (u16 *)p;
    for (i = 0; i < 9; i++)
        *dest++ = *name++;
}
