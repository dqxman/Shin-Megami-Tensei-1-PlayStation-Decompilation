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

/* Defaults for the four human slots. The build also checks their stored bytes. */
extern void fill(void *, int, int);
typedef struct { s8 stat[6]; } Stats;
void reset_unit(u8 *p, int slot) {
    u16 base[4] = { 32768, 32768, 0, 65280 };
    u8 sex[4];
    fill(sex, 0, 4);
    sex[1] = 1;
    zero(p, 124);
    p[48] = p[49] = 5;
    p[50] = p[51] = 5;
    p[52] = p[53] = 5;
    p[30] = 1;
    *(Stats *)(p + 54) = *(Stats *)(p + 48);
    S(p, 32) = S(p, 34) = -1;
    S(p, 36) = S(p, 38) = -1;
    S(p, 40) = S(p, 42) = -1;
    S(p, 44) = -1;
    p[11] = slot;
    if (slot < 4) {
        S(p, 18) = sex[slot];
        U(p, 98) = base[slot];
        S(p, 16) = slot - 32768;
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

extern const u8 *spell_rows[];
extern int intelligence(int), magic(int), rounded(int, int), skill_flags(int);
extern int experience(int, int), money_reward(int), mag_reward(int);
extern void remember(int), treasure(int), mode(void), fall(int);

int formation(int position) {
    u8 *p = party;
    p += 2 * position;
    return S(p, 0xbf0);
}

int maximum_hp(int i) {
    u8 *unit = UNIT(i);
    return S(unit, 24);
}

int special_enemy(void) {
    return (short)record_id(16) > 255;
}

int known_count(int i) {
    /* Maximum learned spells for each of the four human slots. */
    u8 limits[] = {0, 20, 12, 11};
    int n;
    if (!i)
        return 0;
    n = rounded((u16)intelligence(i), 2);
    n = (n + 2 * (short)level(i) + (u16)magic(i)) / 8;
    if (n > limits[i])
        n = limits[i];
    return n;
}

void learn(int i) {
    const u8 *row = spell_rows[i];
    u8 *unit = UNIT(i);
    int n = known_count(i), j;
    for (j = 0; j < n; j++)
        (unit + j)[103] = *row++;
    (unit + j)[103] = 255;
}

int count_skills(int i, int mask) {
    int j = 0, total = 0;
    u8 spell;
    if (i >= 4) {
        for (; j < 3; j++) {
            spell = learned(i, j);
            if (spell == 255)
                continue;
            if (spell < 64 && (skill_flags(spell) & (u8)mask))
                total++;
        }
    } else {
        while ((spell = learned(i, j)) != 255) {
            if (skill_flags(spell) & (u8)mask)
                total++;
            j++;
        }
    }
    return total;
}

void defeat(int i) {
    int id, j;
    if (i < 0)
        i = 0;
    set_status(i, (status(i) & 0x8100) | 0x4000);
    id = (short)record_id(i);
    set_hp(i, 0);
    set_mp(i, 0);
    remember(id);
    if (i >= 16) {
        for (j = 0; j < 6; j++) {
            int slot = formation(j);
            if ((unsigned)slot < 4) {
                int gain = experience((short)level(slot), id);
                u8 *p = work;
                p += slot * 4;
                W(p, 104) += gain;
            }
        }
        W(work, 76) += money_reward(id);
        W(work, 80) += mag_reward(id);
        treasure(id);
        mode();
        if ((unsigned)id < 255) {
            u8 *entry = party + 4 * id;
            if (++S(entry, 0x133a) >= 1000)
                S(entry, 0x133a) = 999;
        }
    } else if (i >= 4) {
        fall(i);
    }
}

#define P(p, n) (*(u8 **)((p) + (n)))
extern void refresh(int);
extern int key(int, int), confirm(void);
extern void sound(int), texture(void *, int);
extern void sprite(int, int, int, int, int, int, unsigned, int, int, void *);
extern void panel(int, int, int, int, int, void *);
extern void caption(const void *, int, int, int, int, int, int);
extern void format_qty(void *, const void *, int), print_qty(void *, int, int, int, int);
extern const u8 alloc_caption[], qty_format[];

/* Handle one input frame, then refresh HP, MP and the allocation display. */
void allocate(u8 *task) {
    typedef struct { u8 pad[20]; short floor[6]; u8 *stat[6]; } StatsMenu;
    u8 *c = P(task, 52);
    short cursor = S(c, 18), i, sum;
    refresh(S(c, 16));
    if (key(0, 6)) {
        S(c, 18)++;
        sound(1);
        if (S(c, 18) >= 6)
            S(c, 18) = 0;
    } else if (key(0, 4)) {
        S(c, 18)--;
        sound(1);
        if (S(c, 18) < 0)
            S(c, 18) = 5;
    } else if (key(0, 5) || key(0, 13)) {
        if ((short)(S(c, 14) - 1) >= 0 && *(s8 *)((StatsMenu *)c)->stat[cursor] != 40) {
            sound(1);
            S(c, 14)--;
            (*((StatsMenu *)c)->stat[cursor])++;
            refresh(S(c, 16));
        }
    } else if (key(0, 7) || key(0, 14)) {
        if ((short)((s8)*((StatsMenu *)c)->stat[cursor] - 1) >= ((StatsMenu *)c)->floor[cursor]) {
            sound(1);
            (*((StatsMenu *)c)->stat[cursor])--;
            S(c, 14)++;
            refresh(S(c, 16));
        }
    }
    set_hp(S(c, 16), (short)maximum_hp(S(c, 16)));
    set_mp(S(c, 16), (short)max_mp(S(c, 16)));
    sum = 0;
    for (i = 0; i < 6; i++)
        sum += (s8)*((StatsMenu *)c)->stat[i];
    if (!S(c, 14) || sum >= 240) {
        S(c, 0x6c4) = 4;
        W(c, 4) = confirm();
    } else {
        u8 *draw = c + (380 + S(c, 56) * 20);
        u8 uv[16] __attribute__((aligned(4)));
        u16 t;
        short page;
        texture(uv, 90);
        t = U(uv, 8);
        page = (((480 + ((short)t >> 4)) * 64) | (t & 15));
        sprite(173, (short)(144 + 13 * S(c, 18)), S(uv, 0), S(uv, 2), uv[4], uv[5],
               0x80808080, (u16)page, 8, draw);
        draw[7] |= 2;
        panel(0, 1, 59, 0, 8, c + (0x6ac + 12 * S(c, 56)));
        caption(alloc_caption, 30, 130, 5, 0, 0, 8);
        format_qty(c + 8, qty_format, S(c, 14));
        print_qty(c + 8, 132, 131, 2, 8);
    }
}

extern u8 *message;

void remember(int id) {
    S(message, 20) = id;
}
