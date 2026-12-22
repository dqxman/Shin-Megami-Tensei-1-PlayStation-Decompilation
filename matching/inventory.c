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
    int price = prices[2 * x] * 10;
    if (!flag(236))
        price *= 10;
    return price;
}

int sell_value(int x) {
    int price = prices[2 * x + 1] * 10;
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
    const u8 *p = id < 176 ? gear[id] : other[id - 176];
    int v = -1;
    if (k == 5) {
        unpack_six(p + (id < 176 ? 4 : 1), dst);
        return;
    }
    if (id < 176) {
        if (k == 0)
            v = p[0] & 240;
        if (k == 1)
            v = p[0] & 15;
        if (k == 6)
            v = U(p, 8);
        if (id < 96) {
            if (k >= 2 && k <= 4)
                v = p[k - 1];
            if (k == 7)
                v = p[11];
        } else {
            if (k == 7)
                v = p[3];
            if (k == 8 || k == 9)
                v = p[k - 7];
        }
    } else {
        if (k == 1)
            v = p[0] & 15;
        if (k == 10)
            v = p[0] & 240;
        if (k == 11)
            v = (s8)p[1];
        if (k == 12 || k == 13)
            v = p[k - 10];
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
    u8 *unit = UNIT(i);
    if (j < 7)
        H(unit, 32 + 2 * j) = k;
}

int get_gear(int i, unsigned j) {
    u8 *unit = UNIT(i);
    return j < 7 ? H(unit, 32 + 2 * j) : 0;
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
