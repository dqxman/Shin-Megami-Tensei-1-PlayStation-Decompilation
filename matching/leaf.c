/* English v1.1. Names and field types are provisional. No SDK headers required. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

/* 0x80021CF8. Pack a row and a slot into a signed 16-bit result. */
int pack_slot(int first, int second) {
    u32 i = (u32)first + (u32)second;
    u32 packed = ((485u + (u32)((int)i >> 2)) << 6) | 16u | (i & 3u);
    return (short)packed;
}

/* 0x8002258C. Selector zero preserves the old field. */
int select_field(u32 value, u32 flags) {
    u32 result = value;
    int selector = (flags >> 4) & 15u;
    if (selector > 0)
        result = (result & 0xfe7fu) | (((selector - 1u) & 3u) << 7);
    return (short)result;
}

/* 0x80048B84. The caller at 0x80048A54 passes base 10. */
u32 integer_power(u32 base, int exponent) {
    u32 result = 1;
    int i;
    for (i = 0; i < exponent; i++)
        result *= base;
    return result;
}

/* 0x8004DD88. Caller passes six pairs of signed bytes. */
int limit_bonus(int current, int bonus) {
    int excess = current + bonus - 40;
    if (excess > 0)
        bonus -= excess;
    return bonus;
}

/* Offsets are in bytes relative to an as-yet unidentified object. */
u32 read_e10(const u8 *obj) {
    return *(const u32 *)(obj + 0xe10);
}

void set_e10(u8 *obj) {
    *(u32 *)(obj + 0xe10) = 1;
}

u32 read_170(const u8 *obj) {
    return *(const u32 *)(obj + 0x170);
}

void write_170(u8 *obj, u32 value) {
    *(u32 *)(obj + 0x170) = value;
}

void reset_508(u8 *obj, u32 value) {
    /* Keep the observed write order. */
    *(u32 *)(obj + 0x508) = value;
    *(u16 *)(obj + 0x50c) = 0;
}

void clear_184(u8 *obj) {
    *(u32 *)(obj + 0x184) = 0;
}

u32 read_184(const u8 *obj) {
    return *(const u32 *)(obj + 0x184);
}

static inline unsigned from_bcd(u8 b) {
    return 10u * (b >> 4) + (b & 15);
}

/* 0x800743BC. Convert packed decimal minutes, seconds and frames to LBA. */
int cd_position_to_sector(const u8 *position) {
    int elapsed = from_bcd(position[0]) * 60;
    int seconds = from_bcd(position[1]);
    int sectors = (elapsed + seconds) * 75;
    return sectors + (int)from_bcd(position[2]) - 150;
}
