/* Human progression and the accumulation step of the OV0 results path. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define W(p, n) (*(int *)((p) + (n)))
#define S(p, n) (*(short *)((p) + (n)))
#define U(p, n) (*(u16 *)((p) + (n)))
#define UNIT(i) (party + 124 * (i))
extern u8 *party, *work;
extern const int xp_table[];
extern const u16 defaults[];
extern int present(int);
extern void zero(void *, int);

int level_of(int xp) {
    int i;
    for (i = 1; i < 100; i++)
        if (xp < xp_table[i])
            return i;
    return 99;
}

int threshold(int level) {
    return xp_table[level - 1];
}

void reset_unit(u8 *p, int slot) {
    int j;
    zero(p, 124);
    for (j = 0; j < 12; j++)
        p[48 + j] = 5;
    for (j = 0; j < 7; j++)
        S(p, 32 + j * 2) = -1;
    p[30] = 1;
    p[11] = slot;
    if (slot < 4) {
        S(p, 18) = slot == 1;
        S(p, 16) = slot - 32768;
        U(p, 98) = defaults[slot];
    }
}

int status(int i) {
    u8 *unit = UNIT(i);
    return U(unit, 14);
}

int incapacitated(int i) {
    return !!(status(i) & 0xc000);
}

void set_status(int i, int v) {
    u8 *unit = UNIT(i);
    S(unit, 14) = v;
}

int hp(int i) {
    u8 *unit = UNIT(i);
    return S(unit, 22);
}

void set_hp(int i, int v) {
    u8 *unit = UNIT(i);
    S(unit, 22) = v;
}

int mp(int i) {
    u8 *unit = UNIT(i);
    return S(unit, 26);
}

void set_mp(int i, int v) {
    u8 *unit = UNIT(i);
    S(unit, 26) = v;
}

int max_mp(int i) {
    u8 *unit = UNIT(i);
    return S(unit, 28);
}

int record_id(int i) {
    u8 *unit = UNIT(i);
    return S(unit, 16);
}

void set_xp(int i, int xp) {
    u8 *unit = UNIT(i);
    W(unit, 0) = xp;
}

int level(int i) {
    u8 *unit = UNIT(i);
    return unit[30];
}

void set_level(int i, int v) {
    u8 *unit = UNIT(i);
    unit[30] = v;
}

int eligible(int i) {
    if (present(i) && !incapacitated(i))
        return 1;
    return 0;
}

int marked(int i) {
    u8 *unit = UNIT(i);
    if (U(unit, 12) & 0x4000)
        return 1;
    return 0;
}

int learned(int i, int j) {
    u8 *p = party;
    j += 124 * i;
    p += j;
    return p[103];
}

void add_cash_reward(int amount) {
    W(work, 76) += (short)amount;
}

int cash_reward(void) {
    return W(work, 76);
}

void add_mag_reward(int amount) {
    W(work, 80) += (short)amount;
}

int mag_pending(void) {
    return W(work, 80);
}

void add_award(int i, int amount) {
    u8 *p = work;
    p += 4 * i;
    W(p, 104) += (short)amount;
}

int award(int i) {
    u8 *p = work;
    p += 4 * i;
    return W(p, 104);
}
