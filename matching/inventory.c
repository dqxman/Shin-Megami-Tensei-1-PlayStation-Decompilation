/* PS1, little-endian O32. Inventory in the resident program and equip checks in OV1. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define UNIT(i) (party + 124 * (i))
#define H(p, k) (*(short *)((p) + (k)))
#define U(p, k) (*(u16 *)((p) + (k)))
extern u8 *party;
extern const u8 gear[][12], other[][4], gem_map[];
extern const u16 prices[];
extern int alignment(int), flag(int);
extern const u8 triples[];
extern int rounded(int, int);
extern int disabled(int), full(int), full_mp(int), maximum_hp(int), formation(int);
extern void heal(int, int), fill_hp(int), restore_mp(int, int);
extern int equipped_count(short *, int), limit_bonus(int, int), back_row(int);
extern void zero(void *, int), fill(void *, int, int), human_stats(u8 *);

typedef struct { u8 id, count; } BagEntry;
typedef struct {
    u8 before_bag[0xc08];
    BagEntry bag[256];
} Inventory;

#define ITEMS (((Inventory *)party)->bag)

int strength(int i) {
    u8 *unit = UNIT(i);
    return (u16)(s8)unit[54];
}

int intelligence(int i) {
    u8 *unit = UNIT(i);
    return (u16)(s8)unit[55];
}

int magic(int i) {
    u8 *unit = UNIT(i);
    return (u16)(s8)unit[56];
}

int vitality(int i) {
    u8 *unit = UNIT(i);
    return (u16)(s8)unit[57];
}

int agility(int i) {
    u8 *unit = UNIT(i);
    return (u16)(s8)unit[58];
}

int luck(int i) {
    u8 *unit = UNIT(i);
    return (u16)(s8)unit[59];
}

int buy_value(int x) {
    int price = *(prices + x * 2) * 10;
    if (!flag(236))
        price *= 10;
    return price;
}

int sell_value(int x) {
    const u16 *p = prices;
    int price = *(p + ((x * 2) | 1)) * 10;
    if (!flag(236))
        price *= 10;
    return price;
}

void unpack_six(const u8 *p, u8 *dst) {
    int i;
    for (i = 0; i < 3; i++) {
        *dst++ = *p >> 4;
        *dst++ = *p++ & 15;
    }
}

void item_field(int id, int k, void *dst) {
    const u8 *p;
    int v;

    /* Field 5 unpacks three bytes into six. Other fields write one integer. */
    if (id < 96) {
        p = gear[id];
        switch (k) {
        case 0: v = p[0] & 240; break;
        case 1: v = p[0] & 15; break;
        case 2: v = p[1]; break;
        case 3: v = p[2]; break;
        case 4: v = p[3]; break;
        case 5: unpack_six(p + 4, dst); return;
        case 6: v = U(p, 8); break;
        case 7: v = p[11]; break;
        default: v = -1; break;
        }
    } else if (id < 176) {
        p = gear[id];
        switch (k) {
        case 0: v = p[0] & 240; break;
        case 1: v = p[0] & 15; break;
        case 8: v = p[1]; break;
        case 9: v = p[2]; break;
        case 7: v = p[3]; break;
        case 5: unpack_six(p + 4, dst); return;
        case 6: v = U(p, 8); break;
        default: v = -1; break;
        }
    } else {
        p = other[id - 176];
        switch (k) {
        case 10: v = p[0] & 240; break;
        case 1: v = p[0] & 15; break;
        case 11: v = (s8)p[1]; break;
        case 12: v = p[2]; break;
        case 5: unpack_six(p + 1, dst); return;
        case 13: v = p[3]; break;
        default: v = -1; break;
        }
    }
    *(int *)dst = v;
}

int category(int x) {
    if (x < 64)
        return 1;
    if (x < 80)
        return 2;
    if (x < 96)
        return 4;
    if (x < 120)
        return 8;
    if (x < 144)
        return 16;
    if (x < 160)
        return 32;
    if (x < 176)
        return 64;
    if (x < 228) {
        int v;
        item_field(x, 10, &v);
        return (v & 64 ? 512 : 0) | (v & 128 ? 1024 : 0);
    }
    if (x < 240)
        return 128;
    return 256;
}

int gem_item(int x) {
    return gem_map[x - 228];
}

int wearer_code(int i) {
    u8 *unit = UNIT(i);
    return H(unit, 18);
}

int present(int i) {
    u8 *unit = UNIT(i);
    return H(unit, 12) != 0;
}

void set_gear(int i, unsigned j, int k) {
    short *slots = (short *)(UNIT(i) + 32);
    switch (j) {
    case 0: slots[0] = k; break;
    case 1: slots[1] = k; break;
    case 2: slots[2] = k; break;
    case 3: slots[3] = k; break;
    case 4: slots[4] = k; break;
    case 5: slots[5] = k; break;
    case 6: slots[6] = k; break;
    }
}

int get_gear(int i, unsigned j) {
    short *slots = (short *)(UNIT(i) + 32);
    switch (j) {
    case 0: return slots[0];
    case 1: return slots[1];
    case 2: return slots[2];
    case 3: return slots[3];
    case 4: return slots[4];
    case 5: return slots[5];
    case 6: return slots[6];
    }
    return 0;
}

int attack(int i, int gun) {
    if (!gun) {
        u8 *unit = UNIT(i);
        return U(unit, 82);
    } else {
        u8 *unit = UNIT(i);
        return U(unit, 86);
    }
}

int accuracy(int i, int gun) {
    if (!gun) {
        u8 *unit = UNIT(i);
        return U(unit, 84);
    } else {
        u8 *unit = UNIT(i);
        return U(unit, 88);
    }
}

int magic_attack(int i) {
    u8 *unit = UNIT(i);
    return U(unit, 94);
}

int magic_effect(int i) {
    u8 *unit = UNIT(i);
    return U(unit, 96);
}

int evasion(int i) {
    u8 *unit = UNIT(i);
    return U(unit, 92);
}

int defense(int i) {
    u8 *unit = UNIT(i);
    return U(unit, 90);
}

int human_count(void) {
    int i;
    int n = 0;
    for (i = 0; i < 4; i++)
        if (present(i))
            n++;
    return n;
}

int sex_check(int i, int code) {
    switch (code) {
    case 192:
        return 1;
    case 128:
        if ((short)i == 0)
            return 1;
        break;
    case 64:
        if ((short)i == 1)
            return 1;
        break;
    }
    return 0;
}

int align_check(int i, int code) {
    switch (code) {
    case 7:
        return 1;
    case 1:
        if (i == 0)
            return 1;
        break;
    case 2:
        if (i == 1)
            return 1;
        break;
    case 4:
        if (i == 2)
            return 1;
        break;
    }
    return 0;
}

int can_wear(int i, int x) {
    int a, b, sex, band;
    item_field(x & 255, 0, &a);
    item_field(x & 255, 1, &b);
    sex = wearer_code(i);
    band = alignment(i);
    if (sex_check((short)sex, a) == 1 && align_check(band, b) == 1)
        return 1;
    return 0;
}

int first_bit(int x) {
    int i, index = 0;
    for (i = 0; i < 16; i++, index++)
        if ((u16)x & (0x8000 >> i))
            return index;
    return -1;
}

void add_six(const u8 *a, const u8 *b, u8 *out) {
    out[0] = a[0] + b[0];
    out[1] = a[1] + b[1];
    out[2] = a[2] + b[2];
    out[3] = a[3] + b[3];
    out[4] = a[4] + b[4];
    out[5] = a[5] + b[5];
}

int gem_result(int a, int b, int c) {
    int i;
    const u8 *p = triples;
    for (i = 0; i < 8; i++, p += 4) {
        if ((a == p[0] || a == p[1] || a == p[2]) &&
            (b == p[0] || b == p[1] || b == p[2]) &&
            (c == p[0] || c == p[1] || c == p[2]))
            return p[3];
    }
    return 255;
}

int bag_count(int item) {
    int i;
    BagEntry *bag = ITEMS;
    for (i = 0; i < 256; i++)
        if (bag[i].id == item)
            return bag[i].count;
    return 0;
}

int owned_count(int item) {
    int i;
    BagEntry *bag = ITEMS;
    for (i = 0; i < 256; i++)
        if (bag[i].id == item)
            return bag[i].count + equipped_count(0, item);
    return 0;
}

int change_count(int item, int delta) {
    int i, v = 0;
    BagEntry *bag = ITEMS;
    for (i = 0; i < 256; bag++, i++) {
        if (bag->id == item) {
            v = bag->count;
            v += delta;
            if (v < 0)
                v = 0;
            else if (v > 99)
                v = 99;
            bag->count = v;
        }
    }
    return v;
}

int any_regular(void) {
    int i;
    BagEntry *bag = ITEMS;
    for (i = 0; i < 256; i++)
        if (bag[i].count && bag[i].id < 240)
            return 1;
    return 0;
}

int gem_count(void) {
    int i, n = 0;
    BagEntry *bag = ITEMS;
    /* The original treats IDs 228 through 238 as gems, excluding 239. */
    for (i = 0; i < 256; i++)
        if (bag[i].count && (u8)(bag[i].id + 28) < 11)
            n++;
    return n;
}

int filter_bag(int mask, BagEntry *out) {
    int i, n = 0;
    for (i = 0; i < 256; i++) {
        if (ITEMS[i].count && (category(ITEMS[i].id) & mask)) {
            if (out)
                *out++ = ITEMS[i];
            n++;
        }
    }
    return n;
}

int members(short *out, short first, short end) {
    short n = 0, i;
    for (i = first; i < end; i++)
        if (present(i)) {
            out[n] = i;
            n++;
        }
    return n;
}

int marked_items(int i, short *out) {
    short *slot;
    int found, j;
    fill(out, -1, 16);
    slot = out;
    found = 0;
    for (j = 0; j < 7; j++, slot++) {
        int x = get_gear(i, j), v;
        if (x == -1 || j == 6)
            continue;
        item_field(x, 6, &v);
        if (v & 256) {
            *slot = x;
            found = 1;
        }
    }
    return found;
}

int marked(int i) {
    int j;
    if (i >= 4)
        return 0;
    for (j = 0; j < 6; j++) {
        int x = get_gear(i, j), v;
        if (x < 0)
            continue;
        item_field(x, 6, &v);
        if (v & 0x700)
            return 1;
    }
    return 0;
}

void sum_bonuses(const short *eq, u8 *out) {
    u8 bonus[6];
    short slots[7];
    int j;
    zero(out, 6);
    slots[0] = eq[0];
    slots[1] = eq[1];
    slots[2] = eq[2];
    slots[3] = eq[3];
    slots[4] = eq[4];
    slots[5] = eq[5];
    slots[6] = eq[6];
    for (j = 0; j < 7; j++) {
        if (slots[j] >= 0) {
            item_field(slots[j], 5, bonus);
            add_six(out, bonus, out);
        }
    }
}

void cap_bonuses(u8 *p) {
    s8 *base = (s8 *)p + 48;
    s8 *bonus = (s8 *)p + 60;
    bonus[0] = limit_bonus(base[0], bonus[0]);
    bonus[1] = limit_bonus(base[1], bonus[1]);
    bonus[2] = limit_bonus(base[2], bonus[2]);
    bonus[3] = limit_bonus(base[3], bonus[3]);
    bonus[4] = limit_bonus(base[4], bonus[4]);
    bonus[5] = limit_bonus(base[5], bonus[5]);
}

void armor_totals(const short *eq, int *def, int *eva) {
    int armor[4], v, j;
    armor[0] = eq[2];
    armor[1] = eq[3];
    armor[2] = eq[4];
    armor[3] = eq[5];
    *def = *eva = 0;
    for (j = 0; j < 4; j++) {
        int item = armor[j];
        if (item >= 0) {
            item_field(item, 8, &v);
            *def += v;
            item_field(item, 9, &v);
            *eva += v;
        }
    }
}

void refresh(int i) {
    u8 *p = UNIT(i);
    sum_bonuses((const short *)(p + 32), p + 60);
    cap_bonuses(p);
    add_six(p + 60, p + 48, p + 54);
    human_stats(p);
}

void row_scale(int i, int row) {
    u8 *p = UNIT(i);
    if (row != 1)
        return;
    H(p, 84) = 7 * H(p, 84) / 8;
    H(p, 88) = 7 * H(p, 88) / 8;
    H(p, 90) = 9 * H(p, 90) / 8;
    H(p, 92) = 9 * H(p, 92) / 8;
}

void refresh_row(int i) {
    refresh(i);
    row_scale(i, back_row(i));
}

int equipped_count(short *out, int item) {
    short list[4], i, n = 0;
    for (i = 0; i < human_count(); i++) {
        int mask = category(item);
        int slot = 0;
        members(list, 0, 4);
        if (mask & 2) slot = 1;
        if (mask & 4) slot = 6;
        if (mask & 8) slot = 2;
        if (mask & 16) slot = 3;
        if (mask & 32) slot = 4;
        if (mask & 64) slot = 5;
        if (get_gear(list[i], slot) == item) {
            if (out)
                out[n] = list[i];
            n++;
        }
    }
    return n;
}

int sword_count(void) {
    u8 ids[] = {25, 29, 56, 42};
    unsigned i;
    int n = 0;
    for (i = 0; i < 4; i++)
        if (bag_count(ids[i]))
            n++;
    return n;
}

void magic_stone(int *ctx) {
    int i = ctx[1];
    if (!disabled(i) && !full(i))
        heal(i, (short)maximum_hp(i) / 4);
    else
        ctx[3] = 0;
}

void bead(int *ctx) {
    int i = ctx[1];
    if (!disabled(i) && !full(i))
        fill_hp(i);
    else
        ctx[3] = 0;
}

void thermos(int *ctx) {
    int k, n = 0;
    for (k = 0; k < 6; k++) {
        int i = formation(k);
        if (i >= 0 && !disabled(i) && !full_mp(i)) {
            restore_mp(i, 5);
            n++;
        }
    }
    if (!n)
        ctx[3] = 0;
}

void human_stats(u8 *p) {
    const s8 *s = (const s8 *)p + 54;
    int v, def, eva, divisor_or_aim, base_or_weapon, ammo;

    /* The HP divisor and base share locals with aim and weapon ID below. */
    v = rounded(s[0], 2) + s[3];
    if (p[11] == 1) {
        divisor_or_aim = 5;
        base_or_weapon = 12;
    } else {
        divisor_or_aim = 4;
        base_or_weapon = 14;
    }
    v = rounded(v, divisor_or_aim) * (p[30] + 1) + base_or_weapon;
    if (v > 999)
        v = 999;
    H(p, 24) = v;
    if (p[11] == 0) {
        H(p, 28) = 0;
    } else {
        v = rounded(s[2], 2) + s[1];
        v = rounded(v, 8);
        v = v * (p[30] + 4) + 4;
        if (v > 999)
            v = 999;
        H(p, 28) = v;
    }

    /* Rebuild combat stats from effective attributes and equipped items. */
    zero(p + 78, 20);
    divisor_or_aim = rounded(s[0], 4) + s[4] + rounded(s[5], 4);
    base_or_weapon = H(p, 32);
    if (base_or_weapon >= 0) {
        item_field(base_or_weapon, 2, &v);
        H(p, 82) = v + s[0];
        item_field(base_or_weapon, 3, &v);
        H(p, 84) = v + divisor_or_aim;
    }
    base_or_weapon = H(p, 34);
    if (base_or_weapon >= 0) {
        item_field(base_or_weapon, 2, &v);
        H(p, 86) = v;
        item_field(base_or_weapon, 3, &v);
        H(p, 88) = v + divisor_or_aim;
        ammo = H(p, 44);
        if (ammo >= 0) {
            item_field(ammo, 2, &v);
            H(p, 86) += v;
        } else if (base_or_weapon != 78 && base_or_weapon != 79) {
            H(p, 86) = H(p, 88) = 0;
        } else {
            H(p, 88) = 7 * H(p, 88) / 8;
        }
    }

    armor_totals((const short *)(p + 32), &def, &eva);
    H(p, 90) = def + rounded(s[3] + s[4], 2);
    H(p, 92) = s[4] + (eva + rounded(s[1], 4)) + rounded(s[5], 4);
    H(p, 94) = s[2] + rounded(s[1], 8);
    H(p, 96) = s[1] + rounded(s[2], 8);
}

int full_mp(int slot) {
    u8 *p = UNIT(slot);
    return H(p, 26) >= H(p, 28);
}

/* The valid stat selectors are 0 through 5. The final parameter models
   incoming a2, which survives an out-of-range selector unchanged. */
int effective_stat(int slot, int stat, int value) {
    switch (stat) {
    case 0: value = (u16)strength(slot); break;
    case 1: value = (u16)intelligence(slot); break;
    case 2: value = (u16)magic(slot); break;
    case 3: value = (u16)vitality(slot); break;
    case 4: value = (u16)agility(slot); break;
    case 5: value = (u16)luck(slot); break;
    }
    return value;
}

int clamp_stat(int value) {
    if (value < 0)
        value = 0;
    else if (value > 40)
        value = 40;
    return value;
}

/* As above, the invalid-selector path returns incoming a3. */
int change_base_stat(int slot, int stat, int delta, int value) {
    s8 *base = (s8 *)UNIT(slot) + 48;
    switch (stat) {
    case 0: value = base[0] = clamp_stat(base[0] + delta); break;
    case 1: value = base[1] = clamp_stat(base[1] + delta); break;
    case 2: value = base[2] = clamp_stat(base[2] + delta); break;
    case 3: value = base[3] = clamp_stat(base[3] + delta); break;
    case 4: value = base[4] = clamp_stat(base[4] + delta); break;
    case 5: value = base[5] = clamp_stat(base[5] + delta); break;
    }
    return value;
}

/* Force the delta in a2 to zero while leaving a3 alone. */
int normalize_base_stat(int slot, int stat, int unused, int value) {
    return change_base_stat(slot, stat, 0, value);
}
