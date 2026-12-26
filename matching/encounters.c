/* Resident encounter checks and OV0 group state. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned int u32;
#define H(p, n) (*(u16 *)((p) + (n)))
#define S(p, n) (*(short *)((p) + (n)))
#define W(p, n) (*(u32 *)((p) + (n)))
extern u8 *field; /* Accessed by absolute address. */
extern u8 *party, *records, *work, *map_info;
extern const u8 enemies[], rates[], divisor;
extern int random15(void), tile(u8 *, u8 *), level(int);

/* 8002D6C4. Orthogonal step and normalized facing required. The original
 * has no defined direction for a stationary point. */

int relative_turn(void) {
    short *pos = (short *)(field + 0x5b80);
    short dir, result; /* Requires a nonzero step and facing in 0..4095. */
    if (S(field, 0x5b8c) > pos[2]) dir = 0;
    else if (S(field, 0x5b88) < pos[0]) dir = 1;
    else if (pos[2] > S(field, 0x5b8c)) dir = 2;
    else if (pos[0] < S(field, 0x5b88)) dir = 3;
    switch ((short)(dir - (pos[3] >> 10) + 4)) {
    case 0: case 4: result = 1; break;
    case 1: case 5: result = 2; break;
    case 2: case 6: result = 3; break;
    case 3: case 7: result = 4; break;
    }
    return result;
}

int take_battle_request(void) {
    u32 flags = W(field, 8);
    int request = flags >> 5;
    request &= 1;
    if (request == 1)
        W(field, 8) = flags & ~32u;
    return request;
}

int tile_allows_check(void) {
    int allowed = 1;
    short k = tile(field + 0x5b90, field);
    if (k == 13 || k == 11)
        allowed = 0;
    return allowed;
}

int flag(unsigned n) {
    u8 *base = party;
    base += n >> 3;
    return (base[0xe08] >> (n & 7)) & 1;
}

int area_type(int x, int z) {
    u8 *info = map_info;
    int row = z / 4, col = x / 4;
    int pos = 2 * (row * 32 + col);
    return (*(u8 **)(info + 4))[pos + 1];
}

int area_parameter(int x, int z) {
    u8 *info = map_info;
    int row = z / 4, col = x / 4;
    int pos = 2 * (row * 32 + col);
    return *(u8 *)(pos + W(info, 4));
}

int area_rate(int x, int z) {
    return rates[area_type(x, z)];
}

int random_byte(void) {
    return random15() & 255;
}

int rounded_div(int value, int d) {
    if (!d)
        d = 1;
    return value / d + (value % d >= d / 2);
}

void set_meter(int n) {
    H(party, 0xe2a) = n;
}

void add_meter(int n) {
    int v = H(party, 0xe2a);
    v = (int)((u32)v + (u32)n);
    if (v > 2550)
        v = 2550;
    else if (v < 0)
        v = 0;
    H(party, 0xe2a) = v;
}

int get_meter(void) {
    return H(party, 0xe2a);
}

int level_byte(int id) {
    return records[26 * id + 6];
}

int contains_lower(int row, unsigned limit) {
    const u8 *enemy = enemies + row * 16;
    int i;
    for (i = 0; i < 16; i++)
        if ((unsigned)level_byte(*enemy++) < limit)
            return 1;
    return 0;
}

int party_effects(void) {
    return H(party, 0x128c);
}

int suppressed(int unused) {
    (void)unused;
    if ((party_effects() & 128) && contains_lower(0, (short)level(0)))
        return 1;
    return 0;
}

int meter_delta(int rate, int param) {
    int v = rounded_div(param + 3, 4) + 10;
    v += rate;
    return (short)(v / divisor);
}

int pick_enemy(int row) {
    return enemies[16 * row + (random_byte() & 15)];
}

int two_groups(void) {
    return S(work, 6) != 0;
}

extern int secondary(int), behind_check(void), size_code(int);
extern void dungeon_position(int *), field_position(int *);
extern void field_region(int, int, int *, int *);

void set_flag(unsigned n) {
    u8 *base = party;
    base += n >> 3;
    base[0xe08] |= 1 << (n & 7);
}

void clear_flag(unsigned n) {
    u8 *base = party;
    base += n >> 3;
    base[0xe08] &= ~(1 << (n & 7));
}

void dungeon_region(int x, int z, int *row, int *other) {
    int extra = 0, offset;
    u8 *cell;
    u32 cells = *(u32 *)(map_info + 0x20);
    if (flag(47)) {
        int k = area_type(x, z);
        if (k == 10 || k == 31)
            extra = 9;
    }
    x /= 4;
    z /= 4;
    offset = 2 * (z * 32 + x);
    cell = (u8 *)(offset + cells);
    *row = cell[1] + extra;
    *other = secondary(cell[0] & 15);
}

int step_delta(void) {
    int p[10], row, other, rate;
    dungeon_position(p);
    if (!flag(255)) {
        dungeon_region(p[2], p[3], &row, &other);
        if (suppressed(row))
            return 0;
        rate = area_rate(p[2], p[3]);
        if (rate)
            return (short)meter_delta(rate, area_parameter(p[2], p[3]) & 127);
    }
    set_meter(0);
    return 0;
}

void step_meter(void) {
    if (!flag(248))
        add_meter((short)step_delta());
}

int low_four_check(int base, int param) {
    int scale = rounded_div(param + 3, 4) + 10;
    scale *= random_byte() & 15;
    scale += base;
    return scale >= 255;
}

int gated_check(int base, int param) {
    int v, scale;
    if (!flag(255)) {
        scale = rounded_div(param + 3, 4) + 10;
        scale *= random_byte() & 15;
        scale += base;
        v = scale >= 255;
    } else {
        v = 0;
    }
    return v;
}

int alternate_check(void) {
    int p[10], row, other, rate;
    dungeon_position(p);
    dungeon_region(p[2], p[3], &row, &other);
    if (suppressed(row))
        return 0;
    rate = area_rate(p[2], p[3]);
    if (behind_check())
        rate = rate * 3 / 2;
    return gated_check(rate, area_parameter(p[2], p[3]) & 127);
}

int meter_check(int mode) {
    int p[10], row, other;
    short n;
    int limit;
    if (flag(255))
        return 0;
    if (mode == 1) {
        dungeon_position(p);
        dungeon_region(p[2], p[3], &row, &other);
    } else {
        field_position(p);
        field_region(p[2], p[3], &row, &other);
    }
    if (suppressed(row))
        return 0;
    n = get_meter();
    if (mode == 1) {
        if (behind_check())
            n = 3 * n / 2;
        limit = n;
        return (unsigned)(10 * random_byte()) < (unsigned)limit;
    }
    return low_four_check((short)(n / 10), 1);
}

int group_count(int id) {
    s8 offsets[] = {-3, -2, -1, 0, 0, 1, 2, 3};
    int n = size_code(id);
    if (n >= 8)
        n -= 7;
    else {
        n += offsets[random_byte() & 7];
        if (n < 1)
            n = 1;
        else if (n > 8)
            n = 8;
    }
    return n;
}

int slot_group(int slot) {
    if (slot < 16)
        return 0;
    if (slot >= 20 && two_groups())
        return 2;
    return 1;
}

extern void clear_memory(void *, int), slot_b(int, int);
extern void derive_stats(int, const s8 *, u16 *);
/* The initializer uses an absolute relocation for the same records pointer. */
extern u8 *enemy_records;
typedef struct { s8 stat[6]; } EnemyStats;

void set_command(int slot, int action) {
    u8 *p = party + 124 * slot;
    p[21] = action;
}

void init_enemy(int slot, int id) {
    int i;
    u8 *out = party + 124 * slot;
    u8 *src = enemy_records + 26 * id;
    clear_memory(out, 124);
    out[11] = slot;
    H(out, 16) = id;
    S(out, 12) = -32768;
    S(out, 18) = (s8)src[0];
    H(out, 24) = H(out, 22) = H(src, 2);
    H(out, 28) = H(out, 26) = H(src, 4);
    out[30] = src[6];
    H(out, 98) = src[13] << 8;
    set_command(slot, 10);
    slot_b(slot, 10);
    out[54] = src[7];
    out[55] = src[8];
    out[56] = src[9];
    out[57] = src[10];
    out[58] = src[11];
    out[59] = src[12];
    *(EnemyStats *)(out + 48) = *(EnemyStats *)(out + 54);
    H(out, 98) = src[13] << 8;
    for (i = 0; i < 3; i++)
        (out + i)[103] = (src + i)[18];
    derive_stats(out[30], (const s8 *)(out + 54), (u16 *)(out + 78));
}

void reset_round_fields(void) {
    typedef struct {
        u16 flags, mode, count;
        u8 pad[114];
        u16 stage[6][3];
    } Fields;
    int i, j;

    ((Fields *)work)->count = 0;
    ((Fields *)work)->flags &= 0xff7f;
    for (i = 0; i < 6; i++)
        for (j = 0; j < 3; j++)
            ((Fields *)work)->stage[i][j] = 0;
}

/* Update party-wide effects independently of an individual unit's status. */
void mask_party_effects(int mask) {
    H(party, 0x128c) &= mask;
}

void add_party_effects(int mask) {
    H(party, 0x128c) |= mask;
}

/* Field state saves this value and can use it as a table index. */
void set_party_field_1294(int value) {
    H(party, 0x1294) = value;
}

int party_field_1294(void) {
    return H(party, 0x1294);
}
