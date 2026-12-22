/* Resident party positioning and OV0 turn queue. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned int u32;
#define H(p, n) (*(u16 *)((p) + (n)))
#define S(p, n) (*(short *)((p) + (n)))
#define POS(i) S(party, 0xbf0 + 2 * (i))
extern u8 *party, *work;

typedef struct {
    u8 value[16];
} MoonPhases;

extern const MoonPhases moon;
extern const u8 affinities[];
extern int eligible(int);

int find_position(int slot) {
    int i;
    for (i = 0; i < 6; i++)
        if (POS(i) == slot)
            return i;
    return -1;
}

int back_row(int slot) {
    int p = find_position(slot);
    return p < 0 ? -1 : p >= 3;
}

int phase_value(void) {
    MoonPhases phases = moon;
    return phases.value[(H(party, 0x128e) >> 4) & 15];
}

int turn_slot(int index) {
    u8 *p = work;
    p += 4 * (short)index;
    return S(p, 12);
}

int last_turn(void) {
    short last = -1, i;
    for (i = 0; i < 15; i++) {
        if ((short)turn_slot(i) == -1)
            break;
        last++;
    }
    return last;
}

int count_live(int start, int count) {
    int i;
    int n = 0;
    for (i = start; i < start + count; i++)
        if (eligible(i))
            n++;
    return n;
}

int living_enemies(void) {
    return count_live(16, 8);
}

int affinity_nibble(int row, int col) {
    unsigned x = affinities[8 * row + col / 2];
    if (!(col & 1))
        x >>= 4;
    return x & 15;
}

int scale_effect(int value, int code) {
    if (code == 13)
        return value / 2;
    if (code >= 14)
        return value;
    if (code <= 8)
        return value * code / 8;
    return value * (100 + 50 * (code - 8)) / 100;
}
