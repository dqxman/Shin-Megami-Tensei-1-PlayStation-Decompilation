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
    int dx = S(field, 0x5b80) - S(field, 0x5b88);
    int dz = S(field, 0x5b84) - S(field, 0x5b8c);
    int dir = dz < 0 ? 0 : dx > 0 ? 1 : dz > 0 ? 2 : 3;
    return 1 + ((dir + 4 - (S(field, 0x5b86) >> 10)) & 3);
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
    return (*(u8 **)(info + 4))[pos];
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
