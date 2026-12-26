/* Resident party state. Unknown flags keep their storage offsets. */
typedef unsigned char u8;
typedef unsigned short u16;
u8 *party;
#define HALF(off) (*(u16 *)(party + (off)))
#define WORD(off) (*(int *)(party + (off)))
extern int flag(unsigned), party_effects(void), dungeon_mode(void);
extern void mask_party_effects(int), zero(void *, int), update_phase(void);

int add_counter_127b(int index, int delta) {
    u8 *p = party;
    int value;
    p += index;
    value = p[0x127b];
    value += delta;
    if (value < 0)
        value = 0;
    else if (value > 255)
        value = 255;
    p = party;
    p += index;
    p[0x127b] = value;
    return value;
}

int counter_127b(int index) {
    u8 *p = party;
    p += index;
    return p[0x127b];
}

void set_counter_126f(int index, int value) {
    u8 *p = party;
    p += index;
    p[0x126f] = value;
}

int counter_126f(int index) {
    u8 *p = party;
    p += index;
    return p[0x126f];
}

void set_bit_e2c(unsigned index) {
    HALF(0xe2c) |= 1u << index;
}

int available_bits(unsigned index) {
    u16 mask = ~(1u << index);
    u16 bits = HALF(0xe2c);
    if (flag(47))
        bits &= 0xfffc;
    else
        bits |= 3;
    if (flag(158))
        bits &= 0x3180;
    return (u16)(bits & mask);
}

int bit_e6e(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    return (p[0xe6e] >> (index & 7)) & 1;
}

void set_bit_e6e(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    p[0xe6e] |= 1 << (index & 7);
}

int bit_e2e(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    return (p[0xe2e] >> (index & 7)) & 1;
}

void set_bit_e2e(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    p[0xe2e] |= 1 << (index & 7);
}

int bit_1296(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    return (p[0x1296] >> (index & 7)) & 1;
}

void set_bit_1296(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    p[0x1296] |= 1 << (index & 7);
}

void clear_bit_1296(unsigned index) {
    u8 *p = party;
    p += index >> 3;
    p[0x1296] &= ~(1 << (index & 7));
}

void reset_bits_1296(void) {
    short i;
    for (i = 0; i < 16; i++) {
        u8 *p = party;
        p += i;
        p[0x1296] = 0;
    }
}

void set_bit_e4e(unsigned index) {
    if (index < 256) {
        u8 *p = party;
        p += index >> 3;
        p[0xe4e] |= 1 << (index & 7);
    }
}

int phase_counter(void) {
    return HALF(0x128e);
}

void advance_phase(int delta) {
    HALF(0x1290) = HALF(0x128e);
    HALF(0x128e) = (HALF(0x128e) + delta) & 255;
    update_phase();
}

int changed_phase(void) {
    return !!((HALF(0x1290) ^ HALF(0x128e)) & 0xf0);
}

void set_party_effects(int value) {
    HALF(0x128c) = value;
}

int field_stage(void) {
    if (!flag(47))
        return 0;
    if (!flag(87))
        return 1;
    if (!flag(158))
        return 2;
    return 3;
}

void advance_two_steps(void) {
    advance_phase(2);
}

void advance_one_step(void) {
    advance_phase(1);
}

int expire_phase_effect(void) {
    int phase = phase_counter() & 0xf0;
    int step = phase_counter() & 255;
    if (!phase) {
        if (party_effects() & 0x100) {
            mask_party_effects(0xfeff);
            return 87;
        }
    } else if (step == 128 && (party_effects() & 0x40)) {
        mask_party_effects(0xffbf);
        return 88;
    }
    return 0;
}

u8 *play_clock(void) {
    return party + 0x1738;
}

void reset_clock(void) {
    zero(party + 0x1738, 4);
}

void tick_clock(void) {
    u8 *p = party + 0x1738;
    if (++p[3] >= 60) {
        p[3] = 0;
        p[2]++;
    }
    if (p[2] >= 60) {
        p[2] = 0;
        p[1]++;
    }
    if (p[1] >= 60) {
        p[1] = 0;
        p[0]++;
    }
    if (!p[3] && !p[2] && !p[1] && !p[0]) {
        p[3] = 59;
        p[2] = 59;
        p[1] = 59;
        p[0] = 255;
    }
}

void save_location_0(int a, int b, int c, int d) {
    zero(party + 0x12a8, 36);
    WORD(0x12ac) = dungeon_mode();
    WORD(0x12b0) = a;
    WORD(0x12b4) = b;
    WORD(0x12bc) = c;
    WORD(0x12b8) = d;
}

u8 *location_0(void) {
    return party + 0x12a8;
}

void save_location_1(int a, int b, int c, int d) {
    zero(party + 0x12cc, 36);
    WORD(0x12d0) = dungeon_mode();
    WORD(0x12d4) = a;
    WORD(0x12d8) = b;
    WORD(0x12e0) = c;
    WORD(0x12dc) = d;
}

u8 *location_1(void) {
    return party + 0x12cc;
}

void save_location_2(int a, int b, int c, int d) {
    zero(party + 0x12f0, 36);
    WORD(0x12f4) = dungeon_mode();
    WORD(0x12f8) = a;
    WORD(0x12fc) = b;
    WORD(0x1304) = c;
    WORD(0x1300) = d;
}

u8 *location_2(void) {
    return party + 0x12f0;
}
